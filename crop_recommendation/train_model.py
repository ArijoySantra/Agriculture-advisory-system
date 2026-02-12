# train_model.py - Robust version with null/noise handling
import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import LabelEncoder, StandardScaler
import joblib
from sklearn.metrics import classification_report, accuracy_score
import warnings
import os
warnings.filterwarnings('ignore')

print("=== Crop Recommendation Model Training ===")
print(f"Current directory: {os.getcwd()}")

# YOUR ACTUAL FILE PATH
data_path = 'ml_model/Crop Dataset.csv'

print(f"\nLoading dataset from: {data_path}")

try:
    data = pd.read_csv(data_path)
    print(f"✓ Dataset loaded successfully!")
    print(f"  Shape: {data.shape[0]} rows, {data.shape[1]} columns")
except Exception as e:
    print(f"✗ Error loading: {e}")
    
    # Try alternative path
    try:
        data_path = 'Crop Dataset.csv'
        data = pd.read_csv(data_path)
        print(f"✓ Dataset loaded from root: {data_path}")
    except:
        print("✗ Could not load dataset. Please check the file path.")
        exit(1)

# ============ FIX 1: HANDLE NULL VALUES ============
print(f"\n🔍 Checking for null values...")
null_counts = data.isnull().sum()
if null_counts.sum() > 0:
    print(f"⚠️ Found {null_counts.sum()} null values:")
    for col in null_counts[null_counts > 0].index:
        print(f"   - {col}: {null_counts[col]} nulls")
    
    # Option 1: Drop rows with nulls (if few)
    data = data.dropna()
    print(f"✓ Dropped rows with null values. New shape: {data.shape}")
    
    # Option 2: Fill with median/mode (uncomment if preferred)
    # for col in data.columns:
    #     if data[col].dtype in ['int64', 'float64']:
    #         data[col].fillna(data[col].median(), inplace=True)
    #     else:
    #         data[col].fillna(data[col].mode()[0], inplace=True)
    # print(f"✓ Filled null values with median/mode")
else:
    print(f"✓ No null values found!")

# ============ FIX 2: CHECK FOR DUPLICATES ============
print(f"\n🔍 Checking for duplicate rows...")
duplicates = data.duplicated().sum()
if duplicates > 0:
    print(f"⚠️ Found {duplicates} duplicate rows")
    data = data.drop_duplicates()
    print(f"✓ Removed duplicates. New shape: {data.shape}")
else:
    print(f"✓ No duplicate rows found!")

# ============ FIX 3: VALIDATE COLUMN TYPES ============
print(f"\n🔍 Validating column types...")
numeric_cols = []
categorical_cols = []
for col in data.columns:
    if col.lower() == 'label':
        continue
    if data[col].dtype in ['int64', 'float64']:
        numeric_cols.append(col)
    else:
        categorical_cols.append(col)

if categorical_cols:
    print(f"⚠️ Found non-numeric feature columns: {categorical_cols}")
    # Convert to numeric, coerce errors to NaN
    for col in categorical_cols:
        data[col] = pd.to_numeric(data[col], errors='coerce')
    # Drop any rows that became NaN
    data = data.dropna()
    print(f"✓ Converted to numeric. New shape: {data.shape}")

print(f"✓ Numeric feature columns: {len(numeric_cols)}")

# ============ FIX 4: OUTLIER DETECTION ============
print(f"\n🔍 Checking for outliers...")
outlier_count = 0
for col in numeric_cols:
    Q1 = data[col].quantile(0.25)
    Q3 = data[col].quantile(0.75)
    IQR = Q3 - Q1
    lower_bound = Q1 - 3 * IQR  # 3 IQR is more tolerant
    upper_bound = Q3 + 3 * IQR
    outliers = data[(data[col] < lower_bound) | (data[col] > upper_bound)]
    if len(outliers) > 0:
        outlier_count += len(outliers)
        print(f"   - {col}: {len(outliers)} outliers")

if outlier_count > 0:
    print(f"⚠️ Total outliers: {outlier_count} rows")
    # Option: Cap outliers instead of removing
    for col in numeric_cols:
        Q1 = data[col].quantile(0.25)
        Q3 = data[col].quantile(0.75)
        IQR = Q3 - Q1
        lower_bound = Q1 - 3 * IQR
        upper_bound = Q3 + 3 * IQR
        data[col] = data[col].clip(lower_bound, upper_bound)
    print(f"✓ Capped outliers at 3 IQR bounds")
else:
    print(f"✓ No significant outliers found!")

# ============ FIX 5: FEATURE SCALING ============
print(f"\n🔍 Checking feature ranges...")
feature_stats = []
for col in numeric_cols:
    feature_stats.append({
        'feature': col,
        'min': data[col].min(),
        'max': data[col].max(),
        'mean': data[col].mean(),
        'std': data[col].std()
    })

print(f"✓ Feature statistics calculated")

# Find the label column
label_column = 'label'
if label_column not in data.columns:
    for col in data.columns:
        if col.lower() == 'label':
            label_column = col
            break

print(f"\n✓ Using '{label_column}' as label column")

# Check class distribution
class_dist = data[label_column].value_counts()
print(f"\n🔍 Class distribution:")
print(f"   Total classes: {len(class_dist)}")
print(f"   Min samples per class: {class_dist.min()}")
print(f"   Max samples per class: {class_dist.max()}")

# Filter out rare classes (optional - uncomment if needed)
# min_samples = 10
# rare_classes = class_dist[class_dist < min_samples].index
# if len(rare_classes) > 0:
#     print(f"⚠️ Removing {len(rare_classes)} rare classes with < {min_samples} samples")
#     data = data[~data[label_column].isin(rare_classes)]
#     print(f"✓ New shape after removing rare classes: {data.shape}")

# Separate features and target
X = data.drop(label_column, axis=1)
y = data[label_column]

# Ensure all features are numeric
X = X.apply(pd.to_numeric, errors='coerce')
X = X.fillna(X.median())  # Fill any remaining NaNs with median

# OPTIONAL: Scale features (helps with convergence)
scaler = StandardScaler()
X_scaled = scaler.fit_transform(X)
X_scaled = pd.DataFrame(X_scaled, columns=X.columns)

print(f"\n✓ Features: {X_scaled.shape[1]} columns")
print(f"  Feature names: {list(X.columns)}")

# Encode labels
le = LabelEncoder()
y_encoded = le.fit_transform(y)
crop_labels = list(le.classes_)

print(f"\n✓ Label encoding completed:")
print(f"  - Total unique crops: {len(crop_labels)}")

# Split dataset with stratification
X_train, X_test, y_train, y_test = train_test_split(
    X_scaled, y_encoded, test_size=0.2, random_state=42, stratify=y_encoded
)

print(f"\n✓ Data split:")
print(f"  - Training samples: {X_train.shape[0]}")
print(f"  - Testing samples: {X_test.shape[0]}")

# ============ FIX 6: ROBUST MODEL TRAINING ============
print("\n✓ Training Random Forest model...")

# Calculate class weights for imbalanced data
from sklearn.utils.class_weight import compute_class_weight
class_weights = compute_class_weight('balanced', classes=np.unique(y_encoded), y=y_encoded)
class_weight_dict = dict(zip(np.unique(y_encoded), class_weights))

model = RandomForestClassifier(
    n_estimators=200,
    max_depth=20,
    min_samples_split=5,
    min_samples_leaf=2,
    max_features='sqrt',
    random_state=42,
    n_jobs=-1,
    class_weight=class_weight_dict  # Handle imbalanced data
)

# Cross-validation
print("✓ Performing 5-fold cross-validation...")
try:
    cv_scores = cross_val_score(model, X_train, y_train, cv=5)
    print(f"✓ CV Accuracy scores: {[f'{s:.4f}' for s in cv_scores]}")
    print(f"✓ Mean CV accuracy: {cv_scores.mean():.4f}")
    print(f"✓ Std CV accuracy: {cv_scores.std():.4f}")
except Exception as e:
    print(f"⚠️ CV failed: {e}")
    cv_scores = [0,0,0,0,0]

# Train final model
model.fit(X_train, y_train)

# Make predictions
y_pred = model.predict(X_test)
accuracy = accuracy_score(y_test, y_pred)
print(f"\n✓ Final Test Accuracy: {accuracy:.4f}")

# Detailed classification report
print(f"\n✓ Classification Report:")
print(classification_report(y_test, y_pred, target_names=le.classes_))

# Feature importance
feature_importance = pd.DataFrame({
    'feature': X.columns,
    'importance': model.feature_importances_
}).sort_values('importance', ascending=False)

print(f"\n✓ Feature Importance (All):")
for i, row in feature_importance.iterrows():
    print(f"  {row['feature']:15s}: {row['importance']:.4f}")

# Save files
print("\n✓ Saving model files...")

# Save to root folder
joblib.dump(model, "crop_model.pkl")
joblib.dump(le, "label_encoder.pkl")
joblib.dump(crop_labels, "crop_labels.pkl")
joblib.dump(list(X.columns), "feature_names.pkl")
joblib.dump(scaler, "scaler.pkl")  # Save scaler for preprocessing

print("✓ Saved to project root:")
print("  - crop_model.pkl")
print("  - label_encoder.pkl")
print("  - crop_labels.pkl")
print("  - feature_names.pkl")
print("  - scaler.pkl")

# Also save to ml_model folder
os.makedirs("ml_model", exist_ok=True)
joblib.dump(model, "ml_model/cropmodel.pkl")
joblib.dump(scaler, "ml_model/scaler.pkl")
print("\n✓ Also saved to ml_model/")

print(f"\n✅ Training completed successfully!")
print(f"✅ Model can predict {len(crop_labels)} different crops")

# Create a robust test
print("\n=== Quick Test ===")
try:
    test_input = [[90, 42, 43, 20, 82, 6.5, 200]]
    test_df = pd.DataFrame(test_input, columns=X.columns)
    test_scaled = scaler.transform(test_df)
    prediction = model.predict(test_scaled)[0]
    crop_name = le.inverse_transform([prediction])[0]
    print(f"✓ Test prediction successful: {crop_name}")
except Exception as e:
    print(f"✗ Test failed: {e}")

print("\n✅ Model is now robust to null values and noise!")