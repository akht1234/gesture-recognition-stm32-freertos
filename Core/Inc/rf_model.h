/* 
 * ============================================================================
 * AUTO-GENERATED FILE - DO NOT EDIT MANUALLY
 * ============================================================================
 * File: rf_model.h
 * Description: Random Forest model for STM32 gesture recognition
 * Generated: 2025-11-15 04:17:49
 * 
 * Model Information:
 *   - Algorithm: Random Forest Classifier
 *   - Trees: 150
 *   - Features: 21
 *   - Classes: 3 ['circle', 'square', 'triangle']
 *   - Test Accuracy: 89.92%
 * 
 * NOTE: This is a SIMPLIFIED version generated from JSON metadata.
 *       To get full tree structures, you need to export them from Kaggle.
 * ============================================================================
 */

#ifndef RF_MODEL_H
#define RF_MODEL_H

#include <stdint.h>

/* ============================================================================
 * MODEL CONFIGURATION
 * ============================================================================ */
#define RF_NUM_FEATURES     21
#define RF_NUM_CLASSES      3

/* Class labels */
#define CLASS_CIRCLE        0
#define CLASS_SQUARE        1
#define CLASS_TRIANGLE      2

/* ============================================================================
 * FEATURE SCALER PARAMETERS
 * ============================================================================ */
extern const float RF_SCALER_MEAN[RF_NUM_FEATURES];
extern const float RF_SCALER_STD[RF_NUM_FEATURES];

/* ============================================================================
 * INFERENCE FUNCTIONS
 * ============================================================================ */

/**
 * @brief Predict gesture from feature vector (PLACEHOLDER)
 * 
 * NOTE: This is a simplified version. For full Random Forest inference,
 *       you need to export tree structures from Kaggle.
 * 
 * @param features: Normalized feature vector [RF_NUM_FEATURES]
 * @param confidence: Output confidence score (0.0 to 1.0)
 * @return Predicted class (0=circle, 1=square, 2=triangle)
 */
uint8_t RF_Predict_Simple(const float features[RF_NUM_FEATURES], float *confidence);

/**
 * @brief Get class name from prediction
 * @param class_id: Class ID (0, 1, or 2)
 * @return String name of class
 */
const char* RF_GetClassName(uint8_t class_id);

/**
 * @brief Normalize raw features using scaler
 * @param raw_features: Input features (unnormalized)
 * @param normalized: Output features (normalized)
 */
void RF_NormalizeFeatures(const float raw_features[RF_NUM_FEATURES], 
                          float normalized[RF_NUM_FEATURES]);

#endif /* RF_MODEL_H */
