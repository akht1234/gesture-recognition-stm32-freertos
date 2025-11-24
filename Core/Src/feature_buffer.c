/* 
 * ============================================================================
 * File: feature_buffer.c
 * Description: Feature engineering implementation
 * ============================================================================
 */

#include "feature_buffer.h"
#include <math.h>
#include <string.h>

void FeatureBuffer_Init(FeatureBuffer_t *buffer) {
    memset(buffer, 0, sizeof(FeatureBuffer_t));
}

void FeatureBuffer_AddSample(FeatureBuffer_t *buffer,
                             float ax, float ay, float az,
                             float gx, float gy, float gz) {
    buffer->accel_x[buffer->head] = ax;
    buffer->accel_y[buffer->head] = ay;
    buffer->accel_z[buffer->head] = az;
    buffer->gyro_x[buffer->head] = gx;
    buffer->gyro_y[buffer->head] = gy;
    buffer->gyro_z[buffer->head] = gz;
    
    buffer->head = (buffer->head + 1) % BUFFER_SIZE;
    if (buffer->count < BUFFER_SIZE) buffer->count++;
}

uint8_t FeatureBuffer_IsFull(FeatureBuffer_t *buffer) {
    return buffer->count >= BUFFER_SIZE;
}

int8_t FeatureBuffer_ComputeFeatures(FeatureBuffer_t *buffer, 
                                     float features[RF_NUM_FEATURES]) {
    if (!FeatureBuffer_IsFull(buffer)) return -1;
    
    uint8_t newest = (buffer->head + BUFFER_SIZE - 1) % BUFFER_SIZE;
    uint8_t prev = (newest + BUFFER_SIZE - 1) % BUFFER_SIZE;
    
    float ax = buffer->accel_x[newest];
    float ay = buffer->accel_y[newest];
    float az = buffer->accel_z[newest];
    float gx = buffer->gyro_x[newest];
    float gy = buffer->gyro_y[newest];
    float gz = buffer->gyro_z[newest];
    
    uint8_t idx = 0;
    
    // 0-5: Raw values
    features[idx++] = ax;
    features[idx++] = ay;
    features[idx++] = az;
    features[idx++] = gx;
    features[idx++] = gy;
    features[idx++] = gz;
    
    // 6-7: Magnitudes
    features[idx++] = sqrtf(ax*ax + ay*ay + az*az);
    features[idx++] = sqrtf(gx*gx + gy*gy + gz*gz);
    
    // 8-13: Moving averages (last 5 samples)
    float sum_ax = 0, sum_ay = 0, sum_az = 0;
    float sum_gx = 0, sum_gy = 0, sum_gz = 0;
    for (uint8_t i = 0; i < WINDOW_SIZE; i++) {
        uint8_t pos = (newest + BUFFER_SIZE - i) % BUFFER_SIZE;
        sum_ax += buffer->accel_x[pos];
        sum_ay += buffer->accel_y[pos];
        sum_az += buffer->accel_z[pos];
        sum_gx += buffer->gyro_x[pos];
        sum_gy += buffer->gyro_y[pos];
        sum_gz += buffer->gyro_z[pos];
    }
    features[idx++] = sum_ax / WINDOW_SIZE;
    features[idx++] = sum_ay / WINDOW_SIZE;
    features[idx++] = sum_az / WINDOW_SIZE;
    features[idx++] = sum_gx / WINDOW_SIZE;
    features[idx++] = sum_gy / WINDOW_SIZE;
    features[idx++] = sum_gz / WINDOW_SIZE;
    
    // 14-16: Derivatives
    features[idx++] = ax - buffer->accel_x[prev];
    features[idx++] = ay - buffer->accel_y[prev];
    features[idx++] = az - buffer->accel_z[prev];
    
    // 17-18: Standard deviation
    float accel_mean = (ax + ay + az) / 3.0f;
    float gyro_mean = (gx + gy + gz) / 3.0f;
    float accel_var = (ax-accel_mean)*(ax-accel_mean) + 
                      (ay-accel_mean)*(ay-accel_mean) + 
                      (az-accel_mean)*(az-accel_mean);
    float gyro_var = (gx-gyro_mean)*(gx-gyro_mean) + 
                     (gy-gyro_mean)*(gy-gyro_mean) + 
                     (gz-gyro_mean)*(gz-gyro_mean);
    features[idx++] = sqrtf(accel_var / 3.0f);
    features[idx++] = sqrtf(gyro_var / 3.0f);
    
    // 19-20: Range
    float accel_min = fminf(fminf(ax, ay), az);
    float accel_max = fmaxf(fmaxf(ax, ay), az);
    float gyro_min = fminf(fminf(gx, gy), gz);
    float gyro_max = fmaxf(fmaxf(gx, gy), gz);
    features[idx++] = accel_max - accel_min;
    features[idx++] = gyro_max - gyro_min;
    
    return 0;
}
