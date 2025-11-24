#include "mpu6050.h"

void MPU_Init(I2C_HandleTypeDef *hi2c)
{
    uint8_t check, data;

    // Read WHO_AM_I register (0x75)
    HAL_I2C_Mem_Read(hi2c, MPU_ADDRESS, 0x75, 1, &check, 1, 1000);

    if (check == 104) // 0x68 expected
    {
        data = 0;
        HAL_I2C_Mem_Write(hi2c, MPU_ADDRESS, MPU_REG_PWR_MGMT_1, 1, &data, 1, 1000);

        data = 0x07;
        HAL_I2C_Mem_Write(hi2c, MPU_ADDRESS, MPU_REG_SMPLRT_DIV, 1, &data, 1, 1000);

        data = 0x00;
        HAL_I2C_Mem_Write(hi2c, MPU_ADDRESS, MPU_REG_ACCEL_CONFIG, 1, &data, 1, 1000);

        data = 0x00;
        HAL_I2C_Mem_Write(hi2c, MPU_ADDRESS, MPU_REG_GYRO_CONFIG, 1, &data, 1, 1000);
    }
}

uint8_t MPU_Whoami(I2C_HandleTypeDef *hi2c)
{
    uint8_t check;
    HAL_I2C_Mem_Read(hi2c, MPU_ADDRESS, 0x75, 1, &check, 1, 1000);
    return check;
}

void MPU_Read_Accel(I2C_HandleTypeDef *hi2c, float *arr)
{
    uint8_t Rec_Data[6];
    int16_t RawData[3];

    HAL_I2C_Mem_Read(hi2c, MPU_ADDRESS, MPU_REG_ACCEL_XOUT_H, 1, Rec_Data, 6, 1000);

    RawData[0] = (int16_t)(Rec_Data[0] << 8 | Rec_Data[1]);
    RawData[1] = (int16_t)(Rec_Data[2] << 8 | Rec_Data[3]);
    RawData[2] = (int16_t)(Rec_Data[4] << 8 | Rec_Data[5]);

    arr[0] = (float)RawData[0] / 16384.0;
    arr[1] = (float)RawData[1] / 16384.0;
    arr[2] = (float)RawData[2] / 16384.0;
}

void MPU_Read_Gyro(I2C_HandleTypeDef *hi2c, float *arr)
{
    uint8_t Rec_Data[6];
    int16_t RawData[3];

    HAL_I2C_Mem_Read(hi2c, MPU_ADDRESS, MPU_REG_GYRO_XOUT_H, 1, Rec_Data, 6, 1000);

    RawData[0] = (int16_t)(Rec_Data[0] << 8 | Rec_Data[1]);
    RawData[1] = (int16_t)(Rec_Data[2] << 8 | Rec_Data[3]);
    RawData[2] = (int16_t)(Rec_Data[4] << 8 | Rec_Data[5]);

    arr[0] = (float)RawData[0] / 131.0;
    arr[1] = (float)RawData[1] / 131.0;
    arr[2] = (float)RawData[2] / 131.0;
}
