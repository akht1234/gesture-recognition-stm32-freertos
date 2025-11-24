#!/usr/bin/env python3
"""
=============================================================================
STM32 GESTURE RECOGNITION - KAGGLE TRAINING NOTEBOOK
=============================================================================
Dataset: ~15,000 samples (circle, square, triangle)
Models: Random Forest + LSTM (both included!)
Author: Your Name
Date: 2025
=============================================================================
"""

# =============================================================================
# PART 1: SETUP & IMPORTS
# =============================================================================
print("=" * 80)
print("🚀 STM32 GESTURE RECOGNITION TRAINING")
print("=" * 80)
print("\n📦 Installing required packages...\n")

# Install packages (Kaggle usually has these, but just in case)
import sys
!{sys.executable} -m pip install -q scikit-learn seaborn joblib tensorflow

print("\n✅ Packages installed!\n")
print("📚 Importing libraries...")

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.model_selection import train_test_split, cross_val_score, GridSearchCV
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    classification_report, 
    confusion_matrix, 
    accuracy_score,
    precision_recall_fscore_support,
    roc_curve,
    auc
)
import joblib
import json
import warnings
warnings.filterwarnings('ignore')

# TensorFlow for LSTM
import tensorflow as tf
from tensorflow import keras
from tensorflow.keras import layers, models, callbacks
from tensorflow.keras.utils import to_categorical

print(f"✅ All libraries imported!")
print(f"   • NumPy: {np.__version__}")
print(f"   • Pandas: {pd.__version__}")
print(f"   • Scikit-learn: {sklearn.__version__}")
print(f"   • TensorFlow: {tf.__version__}")
print(f"   • GPU Available: {len(tf.config.list_physical_devices('GPU')) > 0}")

# Set random seeds for reproducibility
np.random.seed(42)
tf.random.set_seed(42)

# Plotting style
sns.set_style("whitegrid")
plt.rcParams['figure.figsize'] = (12, 6)
plt.rcParams['font.size'] = 11

# =============================================================================
# PART 2: LOAD AND EXPLORE DATA
# =============================================================================
print("\n" + "=" * 80)
print("📂 PART 2: LOADING DATA")
print("=" * 80)

# IMPORTANT: Change this to your actual file path!
CSV_FILE = '/kaggle/input/your-dataset/gesture_data.csv'

# If you have multiple files, list them here:
# CSV_FILES = [
#     '/kaggle/input/your-dataset/session1.csv',
#     '/kaggle/input/your-dataset/session2.csv',
# ]

try:
    df = pd.read_csv(CSV_FILE)
    print(f"\n✅ Data loaded successfully!")
except FileNotFoundError:
    print(f"\n❌ ERROR: File not found: {CSV_FILE}")
    print("\nPlease update CSV_FILE variable with your actual file path!")
    print("You can find it in Kaggle's 'Input' section on the right →")
    raise

# Display basic info
print(f"\n📊 Dataset Overview:")
print(f"   • Shape: {df.shape[0]:,} rows × {df.shape[1]} columns")
print(f"   • Memory: {df.memory_usage().sum() / 1024**2:.2f} MB")
print(f"   • Columns: {list(df.columns)}")

print("\n📋 First 5 rows:")
print(df.head())

print("\n📋 Last 5 rows:")
print(df.tail())

print("\n🔍 Data Types:")
print(df.dtypes)

print("\n❓ Missing Values:")
missing = df.isnull().sum()
if missing.sum() == 0:
    print("   ✅ No missing values!")
else:
    print(missing[missing > 0])

print("\n📊 Statistical Summary:")
print(df.describe().round(3))

# =============================================================================
# PART 3: EXPLORATORY DATA ANALYSIS (EDA)
# =============================================================================
print("\n" + "=" * 80)
print("📈 PART 3: EXPLORATORY DATA ANALYSIS")
print("=" * 80)

# Class distribution
print("\n🎯 Class Distribution:")
class_counts = df['label'].value_counts()
print(class_counts)
print(f"\n   Total samples: {len(df):,}")
print(f"   Balance ratio: {class_counts.min() / class_counts.max():.2%}")

# Check if data is balanced
balance_ratio = class_counts.min() / class_counts.max()
if balance_ratio > 0.8:
    print("   ✅ Dataset is well balanced!")
elif balance_ratio > 0.5:
    print("   ⚠️  Dataset is slightly imbalanced")
else:
    print("   ❌ Dataset is highly imbalanced - consider resampling!")

# Visualization 1: Class Distribution
fig, axes = plt.subplots(1, 2, figsize=(15, 5))

# Bar plot
class_counts.plot(kind='bar', ax=axes[0], color=['#FF6B6B', '#4ECDC4', '#45B7D1'])
axes[0].set_title('Gesture Class Distribution', fontsize=14, fontweight='bold')
axes[0].set_xlabel('Gesture Type')
axes[0].set_ylabel('Number of Samples')
axes[0].set_xticklabels(axes[0].get_xticklabels(), rotation=0)
axes[0].grid(axis='y', alpha=0.3)
for i, v in enumerate(class_counts):
    axes[0].text(i, v + 100, f'{v:,}', ha='center', fontweight='bold', fontsize=12)

# Pie chart
colors = ['#FF6B6B', '#4ECDC4', '#45B7D1']
axes[1].pie(class_counts, labels=class_counts.index, autopct='%1.1f%%',
           colors=colors, startangle=90, textprops={'fontsize': 12, 'fontweight': 'bold'})
axes[1].set_title('Class Proportion', fontsize=14, fontweight='bold')

plt.tight_layout()
plt.savefig('01_class_distribution.png', dpi=150, bbox_inches='tight')
plt.show()
print("\n💾 Saved: 01_class_distribution.png")

# Visualization 2: Feature Distributions by Class
print("\n📊 Analyzing feature distributions by gesture type...")

fig, axes = plt.subplots(2, 3, figsize=(18, 10))
features = ['accel_x', 'accel_y', 'accel_z', 'gyro_x', 'gyro_y', 'gyro_z']
colors = {'circle': '#FF6B6B', 'square': '#4ECDC4', 'triangle': '#45B7D1'}

for idx, feature in enumerate(features):
    ax = axes[idx // 3, idx % 3]
    for label in df['label'].unique():
        data = df[df['label'] == label][feature]
        ax.hist(data, bins=50, alpha=0.6, label=label, color=colors[label])
    ax.set_title(f'{feature} Distribution', fontsize=12, fontweight='bold')
    ax.set_xlabel(feature)
    ax.set_ylabel('Frequency')
    ax.legend()
    ax.grid(alpha=0.3)

plt.tight_layout()
plt.savefig('02_feature_distributions.png', dpi=150, bbox_inches='tight')
plt.show()
print("💾 Saved: 02_feature_distributions.png")

# Visualization 3: Correlation Matrix
print("\n🔗 Computing feature correlations...")
numeric_cols = ['accel_x', 'accel_y', 'accel_z', 'gyro_x', 'gyro_y', 'gyro_z']
correlation = df[numeric_cols].corr()

plt.figure(figsize=(10, 8))
sns.heatmap(correlation, annot=True, cmap='RdYlBu_r', center=0, 
            fmt='.2f', square=True, linewidths=1, cbar_kws={'label': 'Correlation'})
plt.title('Feature Correlation Matrix', fontsize=16, fontweight='bold', pad=20)
plt.tight_layout()
plt.savefig('03_correlation_matrix.png', dpi=150, bbox_inches='tight')
plt.show()
print("💾 Saved: 03_correlation_matrix.png")

# Visualization 4: Time Series Examples
print("\n📈 Plotting sample gestures...")
fig, axes = plt.subplots(3, 2, figsize=(16, 12))

for i, gesture in enumerate(['circle', 'square', 'triangle']):
    # Get first 100 samples of this gesture
    gesture_data = df[df['label'] == gesture].head(100)
    
    # Accelerometer plot
    ax1 = axes[i, 0]
    ax1.plot(gesture_data['timestamp_ms'], gesture_data['accel_x'], label='X', linewidth=2)
    ax1.plot(gesture_data['timestamp_ms'], gesture_data['accel_y'], label='Y', linewidth=2)
    ax1.plot(gesture_data['timestamp_ms'], gesture_data['accel_z'], label='Z', linewidth=2)
    ax1.set_title(f'{gesture.capitalize()} - Accelerometer', fontsize=12, fontweight='bold')
    ax1.set_xlabel('Time (ms)')
    ax1.set_ylabel('Acceleration (g)')
    ax1.legend()
    ax1.grid(alpha=0.3)
    
    # Gyroscope plot
    ax2 = axes[i, 1]
    ax2.plot(gesture_data['timestamp_ms'], gesture_data['gyro_x'], label='X', linewidth=2)
    ax2.plot(gesture_data['timestamp_ms'], gesture_data['gyro_y'], label='Y', linewidth=2)
    ax2.plot(gesture_data['timestamp_ms'], gesture_data['gyro_z'], label='Z', linewidth=2)
    ax2.set_title(f'{gesture.capitalize()} - Gyroscope', fontsize=12, fontweight='bold')
    ax2.set_xlabel('Time (ms)')
    ax2.set_ylabel('Angular Velocity (°/s)')
    ax2.legend()
    ax2.grid(alpha=0.3)

plt.tight_layout()
plt.savefig('04_sample_gestures.png', dpi=150, bbox_inches='tight')
plt.show()
print("💾 Saved: 04_sample_gestures.png")

# =============================================================================
# PART 4: FEATURE ENGINEERING
# =============================================================================
print("\n" + "=" * 80)
print("⚙️  PART 4: FEATURE ENGINEERING")
print("=" * 80)

df_features = df.copy()

print("\n🔧 Creating engineered features...")

# 1. Magnitude features
print("   • Magnitude features...")
df_features['accel_magnitude'] = np.sqrt(
    df_features['accel_x']**2 + 
    df_features['accel_y']**2 + 
    df_features['accel_z']**2
)
df_features['gyro_magnitude'] = np.sqrt(
    df_features['gyro_x']**2 + 
    df_features['gyro_y']**2 + 
    df_features['gyro_z']**2
)

# 2. Moving average (smoothing)
print("   • Moving average features...")
window = 5
for col in ['accel_x', 'accel_y', 'accel_z', 'gyro_x', 'gyro_y', 'gyro_z']:
    df_features[f'{col}_ma'] = df_features.groupby('label')[col].transform(
        lambda x: x.rolling(window=window, min_periods=1).mean()
    )

# 3. Rate of change (derivative)
print("   • Rate of change features...")
for col in ['accel_x', 'accel_y', 'accel_z']:
    df_features[f'{col}_diff'] = df_features.groupby('label')[col].transform(
        lambda x: x.diff().fillna(0)
    )

# 4. Standard deviation (variability)
print("   • Standard deviation features...")
df_features['accel_std'] = df_features[['accel_x', 'accel_y', 'accel_z']].std(axis=1)
df_features['gyro_std'] = df_features[['gyro_x', 'gyro_y', 'gyro_z']].std(axis=1)

# 5. Min/Max features
print("   • Min/Max features...")
df_features['accel_range'] = (
    df_features[['accel_x', 'accel_y', 'accel_z']].max(axis=1) - 
    df_features[['accel_x', 'accel_y', 'accel_z']].min(axis=1)
)
df_features['gyro_range'] = (
    df_features[['gyro_x', 'gyro_y', 'gyro_z']].max(axis=1) - 
    df_features[['gyro_x', 'gyro_y', 'gyro_z']].min(axis=1)
)

print(f"\n✅ Feature engineering complete!")
print(f"   • Original features: {len(df.columns)}")
print(f"   • New features: {len(df_features.columns) - len(df.columns)}")
print(f"   • Total features: {len(df_features.columns)}")

# =============================================================================
# PART 5: PREPARE DATA FOR TRAINING
# =============================================================================
print("\n" + "=" * 80)
print("🎯 PART 5: PREPARING DATA FOR TRAINING")
print("=" * 80)

# Define feature columns
feature_columns = [
    # Raw features
    'accel_x', 'accel_y', 'accel_z',
    'gyro_x', 'gyro_y', 'gyro_z',
    # Magnitude
    'accel_magnitude', 'gyro_magnitude',
    # Moving average
    'accel_x_ma', 'accel_y_ma', 'accel_z_ma',
    'gyro_x_ma', 'gyro_y_ma', 'gyro_z_ma',
    # Derivatives
    'accel_x_diff', 'accel_y_diff', 'accel_z_diff',
    # Statistics
    'accel_std', 'gyro_std',
    'accel_range', 'gyro_range'
]

print(f"\n📊 Selected {len(feature_columns)} features for training:")
for i, feat in enumerate(feature_columns, 1):
    print(f"   {i:2d}. {feat}")

# Extract features and labels
X = df_features[feature_columns].values
y = df_features['label'].values

print(f"\n✅ Data extracted:")
print(f"   • Feature matrix (X): {X.shape}")
print(f"   • Label vector (y): {y.shape}")

# Encode labels
label_encoder = LabelEncoder()
y_encoded = label_encoder.fit_transform(y)

print(f"\n🏷️  Label encoding:")
for i, label in enumerate(label_encoder.classes_):
    count = np.sum(y_encoded == i)
    print(f"   {i} → {label:10s} ({count:,} samples)")

# Train-test split
X_train, X_test, y_train, y_test = train_test_split(
    X, y_encoded, 
    test_size=0.2, 
    random_state=42, 
    stratify=y_encoded
)

print(f"\n✂️  Train-Test Split (80/20):")
print(f"   • Training: {X_train.shape[0]:,} samples ({X_train.shape[0]/len(X)*100:.1f}%)")
print(f"   • Testing:  {X_test.shape[0]:,} samples ({X_test.shape[0]/len(X)*100:.1f}%)")

# Feature scaling
scaler = StandardScaler()
X_train_scaled = scaler.fit_transform(X_train)
X_test_scaled = scaler.transform(X_test)

print(f"\n📏 Feature Scaling:")
print(f"   • Method: StandardScaler (zero mean, unit variance)")
print(f"   • Example - Before: [{X_train[0, 0]:.3f}, {X_train[0, 1]:.3f}, {X_train[0, 2]:.3f}, ...]")
print(f"   • Example - After:  [{X_train_scaled[0, 0]:.3f}, {X_train_scaled[0, 1]:.3f}, {X_train_scaled[0, 2]:.3f}, ...]")

# =============================================================================
# PART 6: TRAIN RANDOM FOREST MODEL
# =============================================================================
print("\n" + "=" * 80)
print("🌲 PART 6: TRAINING RANDOM FOREST CLASSIFIER")
print("=" * 80)

print("\n🔧 Hyperparameter Tuning with GridSearch...")
print("   (This may take 2-5 minutes...)")

# Define parameter grid
param_grid = {
    'n_estimators': [50, 100, 150],
    'max_depth': [10, 15, 20],
    'min_samples_split': [2, 5],
    'min_samples_leaf': [1, 2]
}

# Grid search
rf_base = RandomForestClassifier(random_state=42, n_jobs=-1)
grid_search = GridSearchCV(
    rf_base, 
    param_grid, 
    cv=3,  # 3-fold cross-validation
    scoring='accuracy',
    n_jobs=-1,
    verbose=1
)

grid_search.fit(X_train_scaled, y_train)

print(f"\n✅ Best parameters found:")
for param, value in grid_search.best_params_.items():
    print(f"   • {param}: {value}")
print(f"\n   Best CV Score: {grid_search.best_score_:.4f} ({grid_search.best_score_*100:.2f}%)")

# Train final model with best parameters
print("\n🚀 Training final Random Forest model...")
rf_model = grid_search.best_estimator_

# Evaluate
y_train_pred_rf = rf_model.predict(X_train_scaled)
y_test_pred_rf = rf_model.predict(X_test_scaled)

train_acc_rf = accuracy_score(y_train, y_train_pred_rf)
test_acc_rf = accuracy_score(y_test, y_test_pred_rf)

print(f"\n📊 Random Forest Results:")
print(f"   🎯 Training Accuracy: {train_acc_rf:.4f} ({train_acc_rf*100:.2f}%)")
print(f"   🎯 Test Accuracy:     {test_acc_rf:.4f} ({test_acc_rf*100:.2f}%)")

# Cross-validation
cv_scores_rf = cross_val_score(rf_model, X_train_scaled, y_train, cv=5, scoring='accuracy', n_jobs=-1)
print(f"\n   📊 5-Fold Cross-Validation:")
for i, score in enumerate(cv_scores_rf, 1):
    print(f"      Fold {i}: {score:.4f} ({score*100:.2f}%)")
print(f"      Mean: {cv_scores_rf.mean():.4f} ± {cv_scores_rf.std():.4f}")

# Classification report
print(f"\n📋 Detailed Classification Report (Test Set):")
print("=" * 70)
print(classification_report(y_test, y_test_pred_rf, 
                          target_names=label_encoder.classes_,
                          digits=4))

# Confusion Matrix
cm_rf = confusion_matrix(y_test, y_test_pred_rf)
plt.figure(figsize=(10, 8))
sns.heatmap(cm_rf, annot=True, fmt='d', cmap='Blues', 
            xticklabels=label_encoder.classes_,
            yticklabels=label_encoder.classes_,
            cbar_kws={'label': 'Count'},
            annot_kws={'fontsize': 14, 'fontweight': 'bold'})
plt.title('Random Forest - Confusion Matrix (Test Set)', fontsize=16, fontweight='bold')
plt.ylabel('True Label', fontsize=12)
plt.xlabel('Predicted Label', fontsize=12)
plt.tight_layout()
plt.savefig('05_rf_confusion_matrix.png', dpi=150, bbox_inches='tight')
plt.show()
print("\n💾 Saved: 05_rf_confusion_matrix.png")

# Feature Importance
feature_importance = pd.DataFrame({
    'feature': feature_columns,
    'importance': rf_model.feature_importances_
}).sort_values('importance', ascending=False)

print(f"\n📈 Top 10 Most Important Features:")
print(feature_importance.head(10).to_string(index=False))

plt.figure(figsize=(12, 8))
top_features = feature_importance.head(15)
plt.barh(range(len(top_features)), top_features['importance'], color='#4ECDC4')
plt.yticks(range(len(top_features)), top_features['feature'])
plt.xlabel('Importance', fontsize=12)
plt.title('Random Forest - Feature Importance (Top 15)', fontsize=16, fontweight='bold')
plt.gca().invert_yaxis()
plt.grid(axis='x', alpha=0.3)
plt.tight_layout()
plt.savefig('06_rf_feature_importance.png', dpi=150, bbox_inches='tight')
plt.show()
print("💾 Saved: 06_rf_feature_importance.png")

# =============================================================================
# PART 7: TRAIN LSTM MODEL
# =============================================================================
print("\n" + "=" * 80)
print("🧠 PART 7: TRAINING LSTM NEURAL NETWORK")
print("=" * 80)

print("\n⚙️  Preparing sequences for LSTM...")

# LSTM requires sequences (time windows)
SEQUENCE_LENGTH = 50  # Use 50 consecutive samples
STEP_SIZE = 25        # Overlap windows by 50%

def create_sequences(X, y, sequence_length, step_size):
    sequences = []
    labels = []
    
    # Group by gesture sessions (assuming consecutive samples are from same gesture)
    current_label = y[0]
    current_sequence = []
    
    for i in range(len(X)):
        if y[i] == current_label:
            current_sequence.append(X[i])
        else:
            # Process complete sequence
            if len(current_sequence) >= sequence_length:
                for j in range(0, len(current_sequence) - sequence_length + 1, step_size):
                    seq = current_sequence[j:j + sequence_length]
                    sequences.append(seq)
                    labels.append(current_label)
            
            # Start new sequence
            current_label = y[i]
            current_sequence = [X[i]]
    
    # Handle last sequence
    if len(current_sequence) >= sequence_length:
        for j in range(0, len(current_sequence) - sequence_length + 1, step_size):
            seq = current_sequence[j:j + sequence_length]
            sequences.append(seq)
            labels.append(current_label)
    
    return np.array(sequences), np.array(labels)

# Create sequences from scaled training data
X_train_seq, y_train_seq = create_sequences(X_train_scaled, y_train, SEQUENCE_LENGTH, STEP_SIZE)
X_test_seq, y_test_seq = create_sequences(X_test_scaled, y_test, SEQUENCE_LENGTH, STEP_SIZE)

print(f"\n✅ Sequences created:")
print(f"   • Training sequences: {X_train_seq.shape} (samples × time_steps × features)")
print(f"   • Test sequences: {X_test_seq.shape}")
print(f"   • Each sequence: {SEQUENCE_LENGTH} time steps")

# Convert labels to categorical
y_train_cat = to_categorical(y_train_seq, num_classes=3)
y_test_cat = to_categorical(y_test_seq, num_classes=3)

# Build LSTM model
print("\n🏗️  Building LSTM architecture...")

lstm_model = models.Sequential([
    layers.LSTM(64, return_sequences=True, input_shape=(SEQUENCE_LENGTH, len(feature_columns))),
    layers.Dropout(0.3),
    layers.LSTM(32),
    layers.Dropout(0.3),
    layers.Dense(32, activation='relu'),
    layers.Dropout(0.2),
    layers.Dense(3, activation='softmax')
])

lstm_model.compile(
    optimizer=keras.optimizers.Adam(learning_rate=0.001),
    loss='categorical_crossentropy',
    metrics=['accuracy']
)

print(lstm_model.summary())

# Callbacks
early_stop = callbacks.EarlyStopping(
    monitor='val_loss',
    patience=10,
    restore_best_weights=True,
    verbose=1
)

reduce_lr = callbacks.ReduceLROnPlateau(
    monitor='val_loss',
    factor=0.5,
    patience=5,
    min_lr=0.00001,
    verbose=1
)

# Train
print("\n🚀 Training LSTM model...")
print("   (This may take 5-15 minutes depending on GPU...)")

history = lstm_model.fit(
    X_train_seq, y_train_cat,
    validation_data=(X_test_seq, y_test_cat),
    epochs=50,
    batch_size=64,
    callbacks=[early_stop, reduce_lr],
    verbose=1
)

# Evaluate
y_test_pred_lstm = np.argmax(lstm_model.predict(X_test_seq), axis=1)
test_acc_lstm = accuracy_score(y_test_seq, y_test_pred_lstm)

print(f"\n📊 LSTM Results:")
print(f"   🎯 Test Accuracy: {test_acc_lstm:.4f} ({test_acc_lstm*100:.2f}%)")

# Classification report
print(f"\n📋 Detailed Classification Report (Test Set):")
print("=" * 70)
print(classification_report(y_test_seq, y_test_pred_lstm, 
                          target_names=label_encoder.classes_,
                          digits=4))

# Confusion Matrix
cm_lstm = confusion_matrix(y_test_seq, y_test_pred_lstm)
plt.figure(figsize=(10, 8))
sns.heatmap(cm_lstm, annot=True, fmt='d', cmap='Greens', 
            xticklabels=label_encoder.classes_,
            yticklabels=label_encoder.classes_,
            cbar_kws={'label': 'Count'},
            annot_kws={'fontsize': 14, 'fontweight': 'bold'})
plt.title('LSTM - Confusion Matrix (Test Set)', fontsize=16, fontweight='bold')
plt.ylabel('True Label', fontsize=12)
plt.xlabel('Predicted Label', fontsize=12)
plt.tight_layout()
plt.savefig('07_lstm_confusion_matrix.png', dpi=150, bbox_inches='tight')
plt.show()
print("💾 Saved: 07_lstm_confusion_matrix.png")

# Training history
fig, axes = plt.subplots(1, 2, figsize=(15, 5))

# Accuracy
axes[0].plot(history.history['accuracy'], label='Training', linewidth=2)
axes[0].plot(history.history['val_accuracy'], label='Validation', linewidth=2)
axes[0].set_title('LSTM Model Accuracy', fontsize=14, fontweight='bold')
axes[0].set_xlabel('Epoch')
axes[0].set_ylabel('Accuracy')
axes[0].legend()
axes[0].grid(alpha=0.3)

# Loss
axes[1].plot(history.history['loss'], label='Training', linewidth=2)
axes[1].plot(history.history['val_loss'], label='Validation', linewidth=2)
axes[1].set_title('LSTM Model Loss', fontsize=14, fontweight='bold')
axes[1].set_xlabel('Epoch')
axes[1].set_ylabel('Loss')
axes[1].legend()
axes[1].grid(alpha=0.3)

plt.tight_layout()
plt.savefig('08_lstm_training_history.png', dpi=150, bbox_inches='tight')
plt.show()
print("💾 Saved: 08_lstm_training_history.png")

# =============================================================================
# PART 8: MODEL COMPARISON
# =============================================================================
print("\n" + "=" * 80)
print("⚖️  PART 8: MODEL COMPARISON")
print("=" * 80)

# Compare accuracies
comparison = pd.DataFrame({
    'Model': ['Random Forest', 'LSTM'],
    'Test Accuracy': [test_acc_rf, test_acc_lstm],
    'Training Time': ['~30 seconds', '~5-15 minutes']
})

print("\n📊 Model Comparison:")
print(comparison.to_string(index=False))

# Visualization
fig, axes = plt.subplots(1, 2, figsize=(15, 6))

# Accuracy comparison
models = ['Random Forest', 'LSTM']
accuracies = [test_acc_rf * 100, test_acc_lstm * 100]
colors = ['#4ECDC4', '#45B7D1']

axes[0].bar(models, accuracies, color=colors, width=0.6)
axes[0].set_ylim([90, 100])
axes[0].set_ylabel('Accuracy (%)', fontsize=12)
axes[0].set_title('Model Performance Comparison', fontsize=14, fontweight='bold')
axes[0].grid(axis='y', alpha=0.3)
for i, v in enumerate(accuracies):
    axes[0].text(i, v + 0.5, f'{v:.2f}%', ha='center', fontweight='bold', fontsize=12)

# Confusion matrices side by side
cm_combined = np.hstack([cm_rf, cm_lstm])
im = axes[1].im