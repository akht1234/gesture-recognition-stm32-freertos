/* USER CODE BEGIN Header */
/**
  ******************************************************************************
  * File Name          : freertos.c
  * Description        : FreeRTOS task initialization
  ******************************************************************************
  */
/* USER CODE END Header */

/* Includes ------------------------------------------------------------------*/
#include "FreeRTOS.h"
#include "task.h"
#include "main.h"
#include "cmsis_os.h"

/* Private includes ----------------------------------------------------------*/
/* USER CODE BEGIN Includes */

/* USER CODE END Includes */

/* Private typedef -----------------------------------------------------------*/
/* USER CODE BEGIN PTD */

/* USER CODE END PTD */

/* Private define ------------------------------------------------------------*/
/* USER CODE BEGIN PD */

/* USER CODE END PD */

/* Private macro -------------------------------------------------------------*/
/* USER CODE BEGIN PM */

/* USER CODE END PM */

/* Private variables ---------------------------------------------------------*/
/* USER CODE BEGIN Variables */

/* USER CODE END Variables */
/* Definitions for defaultTask */
osThreadId_t defaultTaskHandle;
const osThreadAttr_t defaultTask_attributes = {
  .name = "defaultTask",
  .stack_size = 128 * 4,
  .priority = (osPriority_t) osPriorityNormal,
};

/* Private function prototypes -----------------------------------------------*/
/* USER CODE BEGIN FunctionPrototypes */
// Declare task functions from main.c
extern void ButtonTask(void *argument);
extern void SensorTask(void *argument);
extern void LoggerTask(void *argument);
extern void MonitorTask(void *argument);
/* USER CODE END FunctionPrototypes */

void StartDefaultTask(void *argument);

void MX_FREERTOS_Init(void); /* (MISRA C 2004 rule 8.1) */

/**
  * @brief  FreeRTOS initialization
  * @param  None
  * @retval None
  */
void MX_FREERTOS_Init(void) {
  /* USER CODE BEGIN Init */

  /* USER CODE END Init */

  /* USER CODE BEGIN RTOS_MUTEX */
  /* add mutexes, ... */
  /* USER CODE END RTOS_MUTEX */

  /* USER CODE BEGIN RTOS_SEMAPHORES */
  /* add semaphores, ... */
  /* USER CODE END RTOS_SEMAPHORES */

  /* USER CODE BEGIN RTOS_TIMERS */
  /* start timers, add new ones, ... */
  /* USER CODE END RTOS_TIMERS */

  /* USER CODE BEGIN RTOS_QUEUES */
  /* add queues, ... */
  /* USER CODE END RTOS_QUEUES */

  /* Create the thread(s) */
  /* creation of defaultTask */
  // defaultTaskHandle = osThreadNew(StartDefaultTask, NULL, &defaultTask_attributes);

  /* USER CODE BEGIN RTOS_THREADS */
  /* Create all application tasks */

  // Task 1: Button Handler (Highest Priority - Real-time response)
  const osThreadAttr_t buttonTask_attributes = {
      .name = "ButtonTask",
      .priority = (osPriority_t) osPriorityHigh,
      .stack_size = 512 * 4
  };
  osThreadNew(ButtonTask, NULL, &buttonTask_attributes);

  // Task 2: Sensor Reader (Above Normal - Time-critical data acquisition)
  const osThreadAttr_t sensorTask_attributes = {
      .name = "SensorTask",
      .priority = (osPriority_t) osPriorityAboveNormal,
      .stack_size = 512 * 4
  };
  osThreadNew(SensorTask, NULL, &sensorTask_attributes);

  // Task 3: Data Logger (Normal - Background processing)
  const osThreadAttr_t loggerTask_attributes = {
      .name = "LoggerTask",
      .priority = (osPriority_t) osPriorityNormal,
      .stack_size = 512 * 4
  };
  osThreadNew(LoggerTask, NULL, &loggerTask_attributes);

  // Task 4: System Monitor (Lowest - Non-critical diagnostics)
  const osThreadAttr_t monitorTask_attributes = {
      .name = "MonitorTask",
      .priority = (osPriority_t) osPriorityBelowNormal,
      .stack_size = 512 * 4
  };
  osThreadNew(MonitorTask, NULL, &monitorTask_attributes);

  /* USER CODE END RTOS_THREADS */

  /* USER CODE BEGIN RTOS_EVENTS */
  /* add events, ... */
  /* USER CODE END RTOS_EVENTS */

}

/* USER CODE BEGIN Header_StartDefaultTask */
/**
  * @brief  Function implementing the defaultTask thread.
  * @param  argument: Not used
  * @retval None
  */
/* USER CODE END Header_StartDefaultTask */
void StartDefaultTask(void *argument)
{
  /* USER CODE BEGIN StartDefaultTask */
  /* Infinite loop */
  for(;;)
  {
    osDelay(1);
  }
  /* USER CODE END StartDefaultTask */
}

/* Private application code --------------------------------------------------*/
/* USER CODE BEGIN Application */

/* USER CODE END Application */
