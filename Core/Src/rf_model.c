/* 
 * ============================================================================
 * AUTO-GENERATED FILE
 * ============================================================================
 * File: rf_model.c
 * Description: Model implementation with scaler parameters
 * Generated: 2025-11-15 04:17:49
 * ============================================================================
 */

#include "rf_model.h"
#include <math.h>

/* ============================================================================
 * SCALER PARAMETERS
 * ============================================================================ */
const float RF_SCALER_MEAN[RF_NUM_FEATURES] = {
    -0.2528010084f,  // accel_x
    0.2340366387f,  // accel_y
    0.8607892437f,  // accel_z
    -3.7756042017f,  // gyro_x
    -17.3511239496f,  // gyro_y
    -15.8111021008f,  // gyro_z
    0.9726130841f,  // accel_magnitude
    42.7377264244f,  // gyro_magnitude
    -0.2528186317f,  // accel_x_ma
    0.2340770098f,  // accel_y_ma
    0.8613600252f,  // accel_z_ma
    -3.7944102045f,  // gyro_x_ma
    -17.4046623445f,  // gyro_y_ma
    -15.7994676443f,  // gyro_z_ma
    0.0001528571f,  // accel_x_diff
    -0.0000661345f,  // accel_y_diff
    -0.0005367227f,  // accel_z_diff
    0.5782390960f,  // accel_std
    22.3498214750f,  // gyro_std
    1.1254317647f,  // accel_range
    42.7628431092f  // gyro_range
};

const float RF_SCALER_STD[RF_NUM_FEATURES] = {
    0.1661164750f,  // accel_x
    0.2360274685f,  // accel_y
    0.1433351984f,  // accel_z
    18.6210238926f,  // gyro_x
    24.3388050218f,  // gyro_y
    26.6157159077f,  // gyro_z
    0.1323330535f,  // accel_magnitude
    19.6547875363f,  // gyro_magnitude
    0.1643890202f,  // accel_x_ma
    0.2328376611f,  // accel_y_ma
    0.1331281782f,  // accel_z_ma
    17.5928373229f,  // gyro_x_ma
    23.1195474624f,  // gyro_y_ma
    26.3069031768f,  // gyro_z_ma
    0.0307664760f,  // accel_x_diff
    0.0325932650f,  // accel_y_diff
    0.0699692651f,  // accel_z_diff
    0.1127364187f,  // accel_std
    12.5853592315f,  // gyro_std
    0.2283118256f,  // accel_range
    24.2126311980f  // gyro_range
};

/* ============================================================================
 * SIMPLIFIED PREDICTOR (RULE-BASED)
 * ============================================================================
 * NOTE: This is a PLACEHOLDER implementation using simple rules.
 *       For full Random Forest inference, you need to:
 *       1. Re-save pickle files in Kaggle using joblib
 *       2. Run the full converter script
 * 
 * These rules are based on typical gesture characteristics:
 *   - Circle: High gyro magnitude, medium accel variance
 *   - Square: Sharp accel changes, angular turns
 *   - Triangle: Mix of both patterns
 * ============================================================================ */

uint8_t RF_Predict_Simple(const float features[RF_NUM_FEATURES], float *confidence) {
    // This is a SIMPLIFIED rule-based classifier
    // Replace with actual RF trees for best accuracy
    
    // Extract key features (already normalized)
    float gyro_mag = features[7];      // gyro_magnitude
    float accel_mag = features[6];     // accel_magnitude
    float accel_std = features[17];    // accel_std
    float gyro_std = features[18];     // gyro_std
    float accel_x_diff = features[14]; // accel_x_diff
    float accel_y_diff = features[15]; // accel_y_diff
    
    // Simple decision logic (you can tune these thresholds)
    float circle_score = 0.0f;
    float square_score = 0.0f;
    float triangle_score = 0.0f;
    
    // Circle tends to have: smooth motion, high gyro
    if (gyro_mag > 0.5f && accel_std < 0.3f) {
        circle_score += 0.4f;
    }
    if (gyro_std > 0.5f) {
        circle_score += 0.3f;
    }
    
    // Square tends to have: sharp changes, angular motion
    if (fabsf(accel_x_diff) > 0.5f || fabsf(accel_y_diff) > 0.5f) {
        square_score += 0.4f;
    }
    if (accel_std > 0.4f) {
        square_score += 0.3f;
    }
    
    // Triangle: moderate on both
    triangle_score = 0.5f - fabsf(circle_score - square_score);
    
    // Normalize scores
    float total = circle_score + square_score + triangle_score + 0.001f;
    circle_score /= total;
    square_score /= total;
    triangle_score /= total;
    
    // Find winner
    uint8_t prediction = CLASS_CIRCLE;
    float max_score = circle_score;
    
    if (square_score > max_score) {
        prediction = CLASS_SQUARE;
        max_score = square_score;
    }
    if (triangle_score > max_score) {
        prediction = CLASS_TRIANGLE;
        max_score = triangle_score;
    }
    
    if (confidence != NULL) {
        *confidence = max_score;
    }
    
    return prediction;
}

/**
 * @brief Normalize features
 */
void RF_NormalizeFeatures(const float raw_features[RF_NUM_FEATURES], 
                          float normalized[RF_NUM_FEATURES]) {
    for (uint8_t i = 0; i < RF_NUM_FEATURES; i++) {
        normalized[i] = (raw_features[i] - RF_SCALER_MEAN[i]) / RF_SCALER_STD[i];
    }
}

/**
 * @brief Get class name
 */
const char* RF_GetClassName(uint8_t class_id) {
    switch(class_id) {
        case CLASS_CIRCLE:   return "circle";
        case CLASS_SQUARE:   return "square";
        case CLASS_TRIANGLE: return "triangle";
        default:             return "unknown";
    }
}
