/* USER CODE BEGIN Header */
/**
  ******************************************************************************
  * @file           : main.c
  * @brief          : Main program body
  ******************************************************************************
  * @attention
  *
  * Copyright (c) 2024 STMicroelectronics.
  * All rights reserved.
  *
  * This software is licensed under terms that can be found in the LICENSE file
  * in the root directory of this software component.
  * If no LICENSE file comes with this software, it is provided AS-IS.
  *
  ******************************************************************************
  */
/* USER CODE END Header */
/* Includes ------------------------------------------------------------------*/
#include "main.h"
#include "i2c.h"
#include "tim.h"
#include "usart.h"
#include "gpio.h"

/* Private includes ----------------------------------------------------------*/
/* USER CODE BEGIN Includes */
#include <stdio.h>
#include <string.h>
#include <math.h>

// Native FreeRTOS includes
#include "FreeRTOS.h"
#include "task.h"
#include "queue.h"
#include "semphr.h"
#include "timers.h"
#include "event_groups.h"

// ML includes
#include "rf_model.h"
#include "feature_buffer.h"

/* IMPORTANT: FreeRTOS Heap Configuration
 * ======================================
 * Current heap: 8000 bytes (8KB)
 * Memory usage breakdown:
 * - Queue (10 items): ~480 bytes
 * - Task stacks: ~2.7KB
 * - Other objects: ~200 bytes
 * Total: ~3.4KB (fits in 8KB heap)
 *
 * If you need larger queue/stacks, increase in FreeRTOSConfig.h:
 * #define configTOTAL_HEAP_SIZE    ((size_t)(15 * 1024))  // 15KB
 */
/* USER CODE END Includes */

/* Private typedef -----------------------------------------------------------*/
/* USER CODE BEGIN PTD */
typedef struct {
    int16_t Accel_X, Accel_Y, Accel_Z;
    float Temperature;
    int16_t Gyro_X, Gyro_Y, Gyro_Z;
} MPU6050_Data_t;

typedef struct {
    uint32_t timestamp;
    float ax, ay, az;
    float gx, gy, gz;
    char label[10];
} SensorMessage_t;

typedef enum {
    IDLE,
    RECORDING_CIRCLE,
    RECORDING_SQUARE,
    RECORDING_TRIANGLE
} SystemState_t;
/* USER CODE END PTD */

/* Private define ------------------------------------------------------------*/
/* USER CODE BEGIN PD */
#define MPU6050_ADDR           (0x68 << 1)
#define MPU_REG_PWR_MGMT_1     0x6B
#define MPU_REG_ACCEL_XOUT_H   0x3B
#define MPU_REG_GYRO_XOUT_H    0x43
#define SENSOR_SAMPLE_RATE_MS  10
#define BUTTON_DEBOUNCE_MS     50
#define QUEUE_SIZE             10  // Minimal - not used for collection mode

// Task stack sizes (in words, not bytes!)
#define STACK_SIZE_BUTTON      128
#define STACK_SIZE_SENSOR      384  // Needs extra for sprintf in collection mode
#define STACK_SIZE_LOGGER      128  // Reduced - barely used now
#define STACK_SIZE_MONITOR     128

// Task priorities
#define PRIORITY_BUTTON        3  // Highest
#define PRIORITY_SENSOR        2  // High
#define PRIORITY_LOGGER        2  // High (same as sensor)
#define PRIORITY_MONITOR       1  // Low

// Event bits
#define EVENT_MPU_READY       (1 << 0)
#define EVENT_CALIB_DONE      (1 << 1)
#define EVENT_START_RECORDING (1 << 2)
#define EVENT_STOP_RECORDING  (1 << 3)
/* USER CODE END PD */

/* Private macro -------------------------------------------------------------*/
/* USER CODE BEGIN PM */

/* USER CODE END PM */

/* Private variables ---------------------------------------------------------*/

/* USER CODE BEGIN PV */
// FreeRTOS Handles (Native API)
TaskHandle_t xTaskHandle_Button = NULL;
TaskHandle_t xTaskHandle_Sensor = NULL;
TaskHandle_t xTaskHandle_Logger = NULL;
TaskHandle_t xTaskHandle_Monitor = NULL;

SemaphoreHandle_t xMutex_UART = NULL;
SemaphoreHandle_t xMutex_I2C = NULL;
QueueHandle_t xQueue_Sensor = NULL;
TimerHandle_t xTimer_Heartbeat = NULL;
EventGroupHandle_t xEventGroup_System = NULL;

// Global Variables
MPU6050_Data_t mpuData;
float gyroX_offset = 0, gyroY_offset = 0, gyroZ_offset = 0;
volatile SystemState_t systemState = IDLE;
uint32_t sampleCounter = 0;

// Inference
FeatureBuffer_t inferenceBuffer;
volatile uint8_t inferenceMode = 0;
/* USER CODE END PV */

/* Private function prototypes -----------------------------------------------*/
void SystemClock_Config(void);
/* USER CODE BEGIN PFP */
// Hardware functions
void MPU6050_Init(void);
void MPU6050_Read_All(void);
void Calibrate_Gyro(void);
void MPU6050_Write(uint8_t reg, uint8_t data);
void MPU6050_Read(uint8_t reg, uint8_t *buffer, uint8_t length);
void UART_Print(const char *msg);

// Task functions
void vTaskButton(void *pvParameters);
void vTaskSensor(void *pvParameters);
void vTaskLogger(void *pvParameters);
void vTaskMonitor(void *pvParameters);

// Timer callback
void vTimerHeartbeat(TimerHandle_t xTimer);

// Heap check helper
void PrintHeapStats(void);
/* USER CODE END PFP */

/* Private user code ---------------------------------------------------------*/
/* USER CODE BEGIN 0 */

// ============================================================================
// HELPER FUNCTIONS
// ============================================================================
void PrintHeapStats(void) {
    char msg[128];
    size_t freeHeap = xPortGetFreeHeapSize();
    size_t minEverFree = xPortGetMinimumEverFreeHeapSize();

    sprintf(msg, "Heap: %u bytes free, %u bytes min\r\n",
            (unsigned int)freeHeap, (unsigned int)minEverFree);

    // Print without mutex (called before RTOS starts)
    HAL_UART_Transmit(&huart2, (uint8_t*)msg, strlen(msg), 1000);
}

void UART_Print(const char *msg) {
    if (xMutex_UART != NULL) {
        xSemaphoreTake(xMutex_UART, portMAX_DELAY);
        HAL_UART_Transmit(&huart2, (uint8_t*)msg, strlen(msg), 100);
        xSemaphoreGive(xMutex_UART);
    } else {
        HAL_UART_Transmit(&huart2, (uint8_t*)msg, strlen(msg), 100);
    }
}

void MPU6050_Write(uint8_t reg, uint8_t data) {
    if (xMutex_I2C != NULL) {
        xSemaphoreTake(xMutex_I2C, portMAX_DELAY);
    }
    HAL_I2C_Mem_Write(&hi2c1, MPU6050_ADDR, reg, 1, &data, 1, 100);
    if (xMutex_I2C != NULL) {
        xSemaphoreGive(xMutex_I2C);
    }
}

void MPU6050_Read(uint8_t reg, uint8_t *buffer, uint8_t length) {
    if (xMutex_I2C != NULL) {
        xSemaphoreTake(xMutex_I2C, portMAX_DELAY);
    }
    HAL_I2C_Mem_Read(&hi2c1, MPU6050_ADDR, reg, 1, buffer, length, 100);
    if (xMutex_I2C != NULL) {
        xSemaphoreGive(xMutex_I2C);
    }
}

void MPU6050_Init(void) {
    uint8_t who_am_i = 0;
    HAL_StatusTypeDef status;

    if (xMutex_I2C != NULL) {
        xSemaphoreTake(xMutex_I2C, portMAX_DELAY);
    }
    status = HAL_I2C_Mem_Read(&hi2c1, MPU6050_ADDR, 0x75, 1, &who_am_i, 1, 100);
    if (xMutex_I2C != NULL) {
        xSemaphoreGive(xMutex_I2C);
    }

    if (status == HAL_OK && who_am_i == 0x68) {
        MPU6050_Write(MPU_REG_PWR_MGMT_1, 0x00);
        MPU6050_Write(0x1B, 0x00);
        MPU6050_Write(0x1C, 0x00);
        UART_Print("MPU6050 OK\r\n");
        if (xEventGroup_System != NULL) {
            xEventGroupSetBits(xEventGroup_System, EVENT_MPU_READY);
        }
    } else {
        char msg[64];
        sprintf(msg, "MPU6050 FAIL (0x%02X)\r\n", who_am_i);
        UART_Print(msg);
    }
}

void MPU6050_Read_All(void) {
    uint8_t Rec_Data[14];
    MPU6050_Read(MPU_REG_ACCEL_XOUT_H, Rec_Data, 14);

    mpuData.Accel_X = (int16_t)(Rec_Data[0] << 8 | Rec_Data[1]);
    mpuData.Accel_Y = (int16_t)(Rec_Data[2] << 8 | Rec_Data[3]);
    mpuData.Accel_Z = (int16_t)(Rec_Data[4] << 8 | Rec_Data[5]);
    mpuData.Temperature = (int16_t)(Rec_Data[6] << 8 | Rec_Data[7]) / 340.0f + 36.53f;
    mpuData.Gyro_X = (int16_t)(Rec_Data[8] << 8 | Rec_Data[9]);
    mpuData.Gyro_Y = (int16_t)(Rec_Data[10] << 8 | Rec_Data[11]);
    mpuData.Gyro_Z = (int16_t)(Rec_Data[12] << 8 | Rec_Data[13]);
}

void Calibrate_Gyro(void) {
    uint8_t buf[6];
    int32_t sumX = 0, sumY = 0, sumZ = 0;
    const int samples = 200;

    UART_Print("Calibrating gyro...\r\n");

    for (int i = 0; i < samples; i++) {
        xSemaphoreTake(xMutex_I2C, portMAX_DELAY);
        HAL_I2C_Mem_Read(&hi2c1, MPU6050_ADDR, MPU_REG_GYRO_XOUT_H, 1, buf, 6, 100);
        xSemaphoreGive(xMutex_I2C);

        sumX += (int16_t)(buf[0] << 8 | buf[1]);
        sumY += (int16_t)(buf[2] << 8 | buf[3]);
        sumZ += (int16_t)(buf[4] << 8 | buf[5]);

        vTaskDelay(pdMS_TO_TICKS(5));
    }

    gyroX_offset = sumX / (float)samples;
    gyroY_offset = sumY / (float)samples;
    gyroZ_offset = sumZ / (float)samples;

    char msg[64];
    sprintf(msg, "Calib done (%.1f, %.1f, %.1f)\r\n",
            gyroX_offset, gyroY_offset, gyroZ_offset);
    UART_Print(msg);

    xEventGroupSetBits(xEventGroup_System, EVENT_CALIB_DONE);
}

// ============================================================================
// TIMER CALLBACK
// ============================================================================
void vTimerHeartbeat(TimerHandle_t xTimer) {
    static uint8_t led_state = 0;
    led_state = !led_state;
    HAL_GPIO_WritePin(GPIOA, GPIO_PIN_5, led_state ? GPIO_PIN_SET : GPIO_PIN_RESET);
}

// ============================================================================
// TASK 1: BUTTON HANDLER
// ============================================================================
void vTaskButton(void *pvParameters) {
    uint8_t prev_b0 = 1, prev_b1 = 1, prev_b4 = 1;
    char msg[64];

    // Wait for calibration
    xEventGroupWaitBits(xEventGroup_System, EVENT_CALIB_DONE, pdFALSE, pdTRUE, portMAX_DELAY);
    UART_Print("Button task ready\r\n");

    while(1) {
        uint8_t b0 = HAL_GPIO_ReadPin(GPIOA, GPIO_PIN_0);
        uint8_t b1 = HAL_GPIO_ReadPin(GPIOA, GPIO_PIN_1);
        uint8_t b4 = HAL_GPIO_ReadPin(GPIOA, GPIO_PIN_4);

        // PA4: Toggle mode
        if (b4 == GPIO_PIN_RESET && prev_b4 == GPIO_PIN_SET) {
            inferenceMode = !inferenceMode;

            if (inferenceMode) {
                UART_Print("\r\n=== INFERENCE MODE ===\r\n");
                FeatureBuffer_Init(&inferenceBuffer);
            } else {
                UART_Print("\r\n=== COLLECTION MODE ===\r\n");
            }
        }

        // Collection mode buttons
        if (!inferenceMode) {
            if (b0 == GPIO_PIN_RESET && prev_b0 == GPIO_PIN_SET) {
                systemState = RECORDING_CIRCLE;
                xEventGroupSetBits(xEventGroup_System, EVENT_START_RECORDING);
                UART_Print("START: circle\r\n");
            }
            else if (b1 == GPIO_PIN_RESET && prev_b1 == GPIO_PIN_SET) {
                systemState = RECORDING_SQUARE;
                xEventGroupSetBits(xEventGroup_System, EVENT_START_RECORDING);
                UART_Print("START: square\r\n");
            }

            // Stop when all buttons released
            if (b0 == GPIO_PIN_SET && b1 == GPIO_PIN_SET && b4 == GPIO_PIN_SET) {
                if (systemState != IDLE) {
                    systemState = IDLE;
                    xEventGroupSetBits(xEventGroup_System, EVENT_STOP_RECORDING);
                    sprintf(msg, "STOP: %lu samples\r\n", sampleCounter);
                    UART_Print(msg);
                    sampleCounter = 0;
                }
            }
        }

        prev_b0 = b0;
        prev_b1 = b1;
        prev_b4 = b4;

        vTaskDelay(pdMS_TO_TICKS(BUTTON_DEBOUNCE_MS));
    }
}

// ============================================================================
// TASK 2: SENSOR READER
// ============================================================================
void vTaskSensor(void *pvParameters) {
    uint32_t timestamp = 0;

    // Inference variables
    float features[RF_NUM_FEATURES];
    float normalized[RF_NUM_FEATURES];
    float confidence;
    uint8_t prediction;
    TickType_t lastInferenceTime = 0;
    char inferenceMsg[128];

    // Voting buffer
    #define VOTE_BUFFER_SIZE 5
    uint8_t voteBuffer[VOTE_BUFFER_SIZE] = {0};
    uint8_t voteIndex = 0;
    uint8_t voteFilled = 0;
    uint8_t lastReportedPrediction = 255;

    // Wait for MPU ready
    xEventGroupWaitBits(xEventGroup_System, EVENT_MPU_READY, pdFALSE, pdTRUE, portMAX_DELAY);
    UART_Print("Sensor task ready\r\n");

    // NOW calibrate (after scheduler is running)
    Calibrate_Gyro();
    UART_Print("Ready! PA4=Toggle mode\r\n\r\n");

    while(1) {
        // Read sensor
        MPU6050_Read_All();

        float ax = mpuData.Accel_X / 16384.0f;
        float ay = mpuData.Accel_Y / 16384.0f;
        float az = mpuData.Accel_Z / 16384.0f;
        float gx = (mpuData.Gyro_X - gyroX_offset) / 131.0f;
        float gy = (mpuData.Gyro_Y - gyroY_offset) / 131.0f;
        float gz = (mpuData.Gyro_Z - gyroZ_offset) / 131.0f;

        // ====================================================================
        // COLLECTION MODE - Direct UART output (no queue!)
        // ====================================================================
        if (!inferenceMode && systemState != IDLE) {
            char buffer[128];
            const char* label;

            switch(systemState) {
                case RECORDING_CIRCLE:   label = "circle";   break;
                case RECORDING_SQUARE:   label = "square";   break;
                case RECORDING_TRIANGLE: label = "triangle"; break;
                default:                 label = "none";     break;
            }

            // Print directly without queue
            snprintf(buffer, sizeof(buffer),
                     "%lu,%.3f,%.3f,%.3f,%.3f,%.3f,%.3f,%s\r\n",
                     timestamp,
                     ax, ay, az,
                     gx, gy, gz,
                     label);

            xSemaphoreTake(xMutex_UART, pdMS_TO_TICKS(100));
            HAL_UART_Transmit(&huart2, (uint8_t*)buffer, strlen(buffer), 50);
            xSemaphoreGive(xMutex_UART);

            timestamp += SENSOR_SAMPLE_RATE_MS;
            sampleCounter++;

        } else if (!inferenceMode && systemState == IDLE) {
            timestamp = 0;
        }

        // ====================================================================
        // INFERENCE MODE WITH MOTION DETECTION
        // ====================================================================
        if (inferenceMode) {
            FeatureBuffer_AddSample(&inferenceBuffer, ax, ay, az, gx, gy, gz);

            TickType_t currentTime = xTaskGetTickCount();
            if (FeatureBuffer_IsFull(&inferenceBuffer) &&
                ((currentTime - lastInferenceTime) >= pdMS_TO_TICKS(200))) {

                // ============================================================
                // MOTION DETECTION: Check if sensor is actually moving
                // ============================================================
                float gyro_magnitude = sqrtf(gx*gx + gy*gy + gz*gz);
                float accel_variance = fabsf(ax - 0.0f) + fabsf(ay - 1.0f) + fabsf(az - 0.0f);

                // Stationary thresholds
                const float GYRO_STATIONARY_THRESHOLD = 3.0f;    // degrees/sec
                const float ACCEL_STATIONARY_THRESHOLD = 0.2f;   // g

                if (gyro_magnitude < GYRO_STATIONARY_THRESHOLD &&
                    accel_variance < ACCEL_STATIONARY_THRESHOLD) {
                    // Sensor is stationary - report once every 3 seconds
                    static TickType_t lastStationaryReport = 0;
                    if ((currentTime - lastStationaryReport) > pdMS_TO_TICKS(3000)) {
                        UART_Print("\r\n[IDLE] Sensor stationary\r\n");
                        lastStationaryReport = currentTime;

                        // Reset voting
                        voteIndex = 0;
                        voteFilled = 0;
                        lastReportedPrediction = 255;
                    }
                } else {
                    // ========================================================
                    // SENSOR IS MOVING - Do inference
                    // ========================================================
                    if (FeatureBuffer_ComputeFeatures(&inferenceBuffer, features) == 0) {
                        RF_NormalizeFeatures(features, normalized);
                        prediction = RF_Predict_Simple(normalized, &confidence);

                        if (confidence > 0.35f) {
                            // Add to vote buffer
                            voteBuffer[voteIndex] = prediction;
                            voteIndex = (voteIndex + 1) % VOTE_BUFFER_SIZE;
                            if (!voteFilled && voteIndex == 0) {
                                voteFilled = 1;
                            }

                            // Compute consensus
                            if (voteFilled) {
                                uint8_t votes[3] = {0};
                                for (uint8_t i = 0; i < VOTE_BUFFER_SIZE; i++) {
                                    if (voteBuffer[i] < 3) {
                                        votes[voteBuffer[i]]++;
                                    }
                                }

                                uint8_t maxVotes = 0;
                                uint8_t winner = 0;
                                for (uint8_t i = 0; i < 3; i++) {
                                    if (votes[i] > maxVotes) {
                                        maxVotes = votes[i];
                                        winner = i;
                                    }
                                }

                                float consensus = (maxVotes * 100.0f) / VOTE_BUFFER_SIZE;

                                // Report if consensus is strong enough
                                if (consensus >= 60.0f) {
                                    // Only suppress if EXACT same prediction reported within last 2 seconds
                                    static TickType_t lastReportTime = 0;
                                    TickType_t now = xTaskGetTickCount();

                                    if (winner != lastReportedPrediction ||
                                        (now - lastReportTime) > pdMS_TO_TICKS(2000)) {

                                        sprintf(inferenceMsg,
                                               "\r\n>>> %s (%d/%d = %.0f%%)\r\n",
                                               RF_GetClassName(winner),
                                               maxVotes,
                                               VOTE_BUFFER_SIZE,
                                               consensus);
                                        UART_Print(inferenceMsg);

                                        lastReportedPrediction = winner;
                                        lastReportTime = now;
                                    }
                                }
                            }
                        }
                    }
                }

                lastInferenceTime = currentTime;
            }
        } else {
            // Reset voting when not in inference mode
            voteIndex = 0;
            voteFilled = 0;
            lastReportedPrediction = 255;
        }

        vTaskDelay(pdMS_TO_TICKS(SENSOR_SAMPLE_RATE_MS));
    }
}

// ============================================================================
// TASK 3: DATA LOGGER (Minimal - not used in collection mode)
// ============================================================================
void vTaskLogger(void *pvParameters) {
    SensorMessage_t sensorMsg;
    char buffer[128];

    UART_Print("Logger task ready\r\n");

    while(1) {
        // Block indefinitely waiting for data (rarely used now)
        if (xQueueReceive(xQueue_Sensor, &sensorMsg, portMAX_DELAY) == pdPASS) {
            snprintf(buffer, sizeof(buffer),
                     "%lu,%.3f,%.3f,%.3f,%.3f,%.3f,%.3f,%s\r\n",
                     sensorMsg.timestamp,
                     sensorMsg.ax, sensorMsg.ay, sensorMsg.az,
                     sensorMsg.gx, sensorMsg.gy, sensorMsg.gz,
                     sensorMsg.label);

            xSemaphoreTake(xMutex_UART, portMAX_DELAY);
            HAL_UART_Transmit(&huart2, (uint8_t*)buffer, strlen(buffer), 100);
            xSemaphoreGive(xMutex_UART);
        }
    }
}

// ============================================================================
// TASK 4: SYSTEM MONITOR
// ============================================================================
void vTaskMonitor(void *pvParameters) {
    char msg[128];
    uint32_t lastCounter = 0;

    UART_Print("Monitor task ready\r\n");

    while(1) {
        vTaskDelay(pdMS_TO_TICKS(5000));

        if (inferenceMode) {
            uint8_t bufferFill = inferenceBuffer.count;
            snprintf(msg, sizeof(msg),
                     "[INF] Buffer: %d/%d\r\n",
                     bufferFill, BUFFER_SIZE);
            UART_Print(msg);
        } else if (systemState != IDLE) {
            uint32_t samplesPerSec = (sampleCounter - lastCounter) / 5;
            lastCounter = sampleCounter;

            snprintf(msg, sizeof(msg),
                     "[COL] Rate=%luHz | Total=%lu\r\n",
                     samplesPerSec, sampleCounter);
            UART_Print(msg);
        }
    }
}

/* USER CODE END 0 */

/**
  * @brief  The application entry point.
  * @retval int
  */
int main(void)
{
  /* USER CODE BEGIN 1 */

  /* USER CODE END 1 */

  /* MCU Configuration--------------------------------------------------------*/

  /* Reset of all peripherals, Initializes the Flash interface and the Systick. */
  HAL_Init();

  /* USER CODE BEGIN Init */

  /* USER CODE END Init */

  /* Configure the system clock */
  SystemClock_Config();

  /* USER CODE BEGIN SysInit */

  /* USER CODE END SysInit */

  /* Initialize all configured peripherals */
  MX_GPIO_Init();
  MX_TIM6_Init();
  MX_USART2_UART_Init();
  MX_I2C1_Init();
  /* USER CODE BEGIN 2 */
  const char banner[] = "\r\n================================\r\n"
                        "STM32 Gesture Recognition v3.1\r\n"
                        "With Motion Detection\r\n"
                        "================================\r\n";
  HAL_UART_Transmit(&huart2, (uint8_t*)banner, strlen(banner), 1000);

  // Check initial heap
  PrintHeapStats();

  // Create synchronization objects BEFORE hardware init
  xMutex_UART = xSemaphoreCreateMutex();
  if (xMutex_UART == NULL) {
      HAL_UART_Transmit(&huart2, (uint8_t*)"UART Mutex creation failed!\r\n", 29, 1000);
      Error_Handler();
  }

  xMutex_I2C = xSemaphoreCreateMutex();
  if (xMutex_I2C == NULL) {
      HAL_UART_Transmit(&huart2, (uint8_t*)"I2C Mutex creation failed!\r\n", 28, 1000);
      Error_Handler();
  }

  xQueue_Sensor = xQueueCreate(QUEUE_SIZE, sizeof(SensorMessage_t));
  if (xQueue_Sensor == NULL) {
      HAL_UART_Transmit(&huart2, (uint8_t*)"Queue creation failed! (Out of heap?)\r\n", 39, 1000);
      Error_Handler();
  }

  xEventGroup_System = xEventGroupCreate();
  if (xEventGroup_System == NULL) {
      HAL_UART_Transmit(&huart2, (uint8_t*)"EventGroup creation failed!\r\n", 29, 1000);
      Error_Handler();
  }

  HAL_UART_Transmit(&huart2, (uint8_t*)"RTOS objects created OK\r\n", 25, 1000);

  // Initialize hardware (but NOT calibrate yet)
  MPU6050_Init();
  FeatureBuffer_Init(&inferenceBuffer);
  inferenceMode = 0;

  // Create timer
  xTimer_Heartbeat = xTimerCreate("Heartbeat",
                                   pdMS_TO_TICKS(1000),
                                   pdTRUE,
                                   NULL,
                                   vTimerHeartbeat);
  if (xTimer_Heartbeat != NULL) {
      xTimerStart(xTimer_Heartbeat, 0);
  }

  // Create tasks
  BaseType_t result;

  result = xTaskCreate(vTaskButton, "Button", STACK_SIZE_BUTTON, NULL,
                       PRIORITY_BUTTON, &xTaskHandle_Button);
  if (result != pdPASS) {
      UART_Print("Button task creation failed!\r\n");
  }

  result = xTaskCreate(vTaskSensor, "Sensor", STACK_SIZE_SENSOR, NULL,
                       PRIORITY_SENSOR, &xTaskHandle_Sensor);
  if (result != pdPASS) {
      UART_Print("Sensor task creation failed!\r\n");
  }

  result = xTaskCreate(vTaskLogger, "Logger", STACK_SIZE_LOGGER, NULL,
                       PRIORITY_LOGGER, &xTaskHandle_Logger);
  if (result != pdPASS) {
      UART_Print("Logger task creation failed!\r\n");
  }

  result = xTaskCreate(vTaskMonitor, "Monitor", STACK_SIZE_MONITOR, NULL,
                       PRIORITY_MONITOR, &xTaskHandle_Monitor);
  if (result != pdPASS) {
      UART_Print("Monitor task creation failed!\r\n");
  }

  HAL_UART_Transmit(&huart2, (uint8_t*)"Starting scheduler...\r\n", 23, 1000);

  // Start the scheduler! (Calibration will happen in sensor task)
  vTaskStartScheduler();

  /* USER CODE END 2 */

  /* USER CODE END 2 */

  /* Infinite loop */
  /* USER CODE BEGIN WHILE */
  /* Should never reach here */
  while (1)
  {
    /* USER CODE END WHILE */
      HAL_UART_Transmit(&huart2, (uint8_t*)"Scheduler failed!\r\n", 19, 1000);
      HAL_Delay(1000);
    /* USER CODE BEGIN 3 */
  }
  /* USER CODE END 3 */
}

/**
  * @brief System Clock Configuration
  * @retval None
  */
void SystemClock_Config(void)
{
  RCC_OscInitTypeDef RCC_OscInitStruct = {0};
  RCC_ClkInitTypeDef RCC_ClkInitStruct = {0};

  /** Configure the main internal regulator output voltage
  */
  __HAL_RCC_PWR_CLK_ENABLE();
  __HAL_PWR_VOLTAGESCALING_CONFIG(PWR_REGULATOR_VOLTAGE_SCALE3);

  /** Initializes the RCC Oscillators according to the specified parameters
  * in the RCC_OscInitTypeDef structure.
  */
  RCC_OscInitStruct.OscillatorType = RCC_OSCILLATORTYPE_HSI;
  RCC_OscInitStruct.HSIState = RCC_HSI_ON;
  RCC_OscInitStruct.HSICalibrationValue = RCC_HSICALIBRATION_DEFAULT;
  RCC_OscInitStruct.PLL.PLLState = RCC_PLL_ON;
  RCC_OscInitStruct.PLL.PLLSource = RCC_PLLSOURCE_HSI;
  RCC_OscInitStruct.PLL.PLLM = 16;
  RCC_OscInitStruct.PLL.PLLN = 336;
  RCC_OscInitStruct.PLL.PLLP = RCC_PLLP_DIV4;
  RCC_OscInitStruct.PLL.PLLQ = 2;
  if (HAL_RCC_OscConfig(&RCC_OscInitStruct) != HAL_OK)
  {
    Error_Handler();
  }

  /** Initializes the CPU, AHB and APB buses clocks
  */
  RCC_ClkInitStruct.ClockType = RCC_CLOCKTYPE_HCLK|RCC_CLOCKTYPE_SYSCLK
                              |RCC_CLOCKTYPE_PCLK1|RCC_CLOCKTYPE_PCLK2;
  RCC_ClkInitStruct.SYSCLKSource = RCC_SYSCLKSOURCE_PLLCLK;
  RCC_ClkInitStruct.AHBCLKDivider = RCC_SYSCLK_DIV1;
  RCC_ClkInitStruct.APB1CLKDivider = RCC_HCLK_DIV2;
  RCC_ClkInitStruct.APB2CLKDivider = RCC_HCLK_DIV1;

  if (HAL_RCC_ClockConfig(&RCC_ClkInitStruct, FLASH_LATENCY_2) != HAL_OK)
  {
    Error_Handler();
  }
}

/* USER CODE BEGIN 4 */
void HAL_TIM_PeriodElapsedCallback(TIM_HandleTypeDef *htim)
{
  if (htim->Instance == TIM6) {
    HAL_IncTick();
  }
}

// FreeRTOS Stack Overflow Hook
void vApplicationStackOverflowHook(TaskHandle_t xTask, char *pcTaskName)
{
    // Stack overflow detected!
    char msg[64];
    sprintf(msg, "\r\n[ERROR] Stack overflow in task: %s\r\n", pcTaskName);
    HAL_UART_Transmit(&huart2, (uint8_t*)msg, strlen(msg), 1000);

    // Blink LED rapidly
    while(1) {
        HAL_GPIO_TogglePin(GPIOA, GPIO_PIN_5);
        for(volatile int i=0; i<100000; i++);
    }
}

// FreeRTOS Malloc Failed Hook
void vApplicationMallocFailedHook(void)
{
    HAL_UART_Transmit(&huart2, (uint8_t*)"\r\n[ERROR] Heap allocation failed!\r\n", 35, 1000);
    Error_Handler();
}
/* USER CODE END 4 */

/**
  * @brief  This function is executed in case of error occurrence.
  * @retval None
  */
void Error_Handler(void)
{
  /* USER CODE BEGIN Error_Handler_Debug */
  /* User can add his own implementation to report the HAL error return state */
  __disable_irq();
  while (1)
  {
    HAL_GPIO_TogglePin(GPIOA, GPIO_PIN_5);
    HAL_Delay(200);
  }
  /* USER CODE END Error_Handler_Debug */
}

#ifdef  USE_FULL_ASSERT
/**
  * @brief  Reports the name of the source file and the source line number
  *         where the assert_param error has occurred.
  * @param  file: pointer to the source file name
  * @param  line: assert_param error line source number
  * @retval None
  */
void assert_failed(uint8_t *file, uint32_t line)
{
  /* USER CODE BEGIN 6 */
  /* User can add his own implementation to report the file name and line number,
     ex: printf("Wrong parameters value: file %s on line %d\r\n", file, line) */
  /* USER CODE END 6 */
}
#endif /* USE_FULL_ASSERT */
