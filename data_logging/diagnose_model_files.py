#!/usr/bin/env python3
"""
================================================================================
DIAGNOSTIC SCRIPT: Check Model Files
================================================================================
This script checks if your .pkl files are valid and readable
================================================================================
"""

import os
import pickle
import json

print("=" * 80)
print("🔍 DIAGNOSING MODEL FILES")
print("=" * 80)

files_to_check = [
    'gesture_rf_model.pkl',
    'gesture_scaler.pkl', 
    'label_encoder.pkl',
    'feature_columns.json',
    'model_metadata.json'
]

print("\n📂 Checking file existence and sizes...")
for filename in files_to_check:
    if os.path.exists(filename):
        size = os.path.getsize(filename)
        print(f"✅ {filename:30s} - {size:,} bytes")
    else:
        print(f"❌ {filename:30s} - NOT FOUND")

print("\n" + "=" * 80)
print("🔬 Attempting to load each file...")
print("=" * 80)

# Check JSON files first (easier to debug)
print("\n1️⃣ Loading feature_columns.json...")
try:
    with open('feature_columns.json', 'r') as f:
        feature_columns = json.load(f)
    print(f"✅ SUCCESS - {len(feature_columns)} features found")
    print(f"   First 5: {feature_columns[:5]}")
except Exception as e:
    print(f"❌ ERROR: {e}")

print("\n2️⃣ Loading model_metadata.json...")
try:
    with open('model_metadata.json', 'r') as f:
        metadata = json.load(f)
    print(f"✅ SUCCESS - Metadata loaded")
    for key, value in metadata.items():
        print(f"   • {key}: {value}")
except Exception as e:
    print(f"❌ ERROR: {e}")

# Check pickle files
print("\n3️⃣ Loading label_encoder.pkl...")
try:
    with open('label_encoder.pkl', 'rb') as f:
        # Read first few bytes to check file
        first_bytes = f.read(10)
        print(f"   First 10 bytes: {first_bytes}")
        f.seek(0)  # Reset
        label_encoder = pickle.load(f)
    print(f"✅ SUCCESS - Classes: {label_encoder.classes_}")
except Exception as e:
    print(f"❌ ERROR: {type(e).__name__}: {e}")

print("\n4️⃣ Loading gesture_scaler.pkl...")
try:
    with open('gesture_scaler.pkl', 'rb') as f:
        first_bytes = f.read(10)
        print(f"   First 10 bytes: {first_bytes}")
        f.seek(0)
        scaler = pickle.load(f)
    print(f"✅ SUCCESS - Scaler loaded")
    print(f"   Mean shape: {scaler.mean_.shape}")
    print(f"   Scale shape: {scaler.scale_.shape}")
except Exception as e:
    print(f"❌ ERROR: {type(e).__name__}: {e}")

print("\n5️⃣ Loading gesture_rf_model.pkl...")
try:
    with open('gesture_rf_model.pkl', 'rb') as f:
        first_bytes = f.read(10)
        print(f"   First 10 bytes: {first_bytes}")
        f.seek(0)
        rf_model = pickle.load(f)
    print(f"✅ SUCCESS - Model loaded")
    print(f"   Number of trees: {len(rf_model.estimators_)}")
    print(f"   Number of features: {rf_model.n_features_in_}")
except Exception as e:
    print(f"❌ ERROR: {type(e).__name__}: {e}")
    print("\n⚠️  This file appears to be corrupted!")
    print("   Possible causes:")
    print("   1. File wasn't saved properly in training notebook")
    print("   2. File transfer corrupted it")
    print("   3. File is still open in another program")

print("\n" + "=" * 80)
print("💡 RECOMMENDATIONS")
print("=" * 80)

print("""
If gesture_rf_model.pkl is corrupted, you need to re-save it.

SOLUTION 1: Re-save model in your Kaggle notebook
--------------------------------------------------
Add this code at the end of your training notebook:

```python
import joblib

# Save model using joblib (more reliable)
joblib.dump(rf_model, 'gesture_rf_model.pkl', compress=3)
joblib.dump(scaler, 'gesture_scaler.pkl', compress=3)
joblib.dump(label_encoder, 'label_encoder.pkl', compress=3)

print("Models saved successfully!")
```

Then download the files again.

SOLUTION 2: Use alternative format (JSON)
------------------------------------------
If pickle keeps failing, I can create a script that saves
the model as JSON instead, which is more portable.

Would you like me to create that script?
""")

print("=" * 80)