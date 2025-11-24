/* 
 * ============================================================================
 * File: feature_buffer.h
 * Description: Feature engineering for gesture recognition (21 features)
 * Generated: 2025-11-15 04:17:49
 * ============================================================================
 */

#ifndef FEATURE_BUFFER_H
#define FEATURE_BUFFER_H

#include <stdint.h>
#include "rf_model.h"

/* ============================================================================
 * CONFIGURATION
 * ============================================================================ */
#define BUFFER_SIZE         50      // Number of samples to store
#define WINDOW_SIZE         5       // Moving average window

/* ============================================================================
 * DATA STRUCTURES
 * ============================================================================ */
typedef struct {
    float accel_x[BUFFER_SIZE];
    float accel_y[BUFFER_SIZE];
    float accel_z[BUFFER_SIZE];
    float gyro_x[BUFFER_SIZE];
    float gyro_y[BUFFER_SIZE];
    float gyro_z[BUFFER_SIZE];
    uint8_t head;
    uint8_t count;
} FeatureBuffer_t;

/* ============================================================================
 * FUNCTIONS
 * ============================================================================ */
void FeatureBuffer_Init(FeatureBuffer_t *buffer);
void FeatureBuffer_AddSample(FeatureBuffer_t *buffer,
                             float ax, float ay, float az,
                             float gx, float gy, float gz);
uint8_t FeatureBuffer_IsFull(FeatureBuffer_t *buffer);
int8_t FeatureBuffer_ComputeFeatures(FeatureBuffer_t *buffer, 
                                     float features[RF_NUM_FEATURES]);

#endif /* FEATURE_BUFFER_H */
