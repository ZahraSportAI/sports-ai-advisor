
# ==========================================
# 1. IMPORTS
# ==========================================

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

from sklearn.base import clone

from sklearn.model_selection import (
    train_test_split,
    KFold,
    cross_val_score
)

from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.feature_selection import SelectFromModel
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error
from pathlib import Path

IMAGE_DIR = Path("images")
IMAGE_DIR.mkdir(exist_ok=True)

# ==========================================
# 2. CREATE DATASET
# ==========================================

data = {
    "athlete": ["A", "B", "C", "D", "E",
                "F", "G", "H", "I", "J"],

    "age": [21, 22, 23, 24, 25,
            26, 27, 28, 29, 30],

    "weight": [60, 65, 70, 68, 75,
               80, 72, 77, 82, 85],

    "height": [165, 170, 175, 168, 180,
               185, 172, 178, 182, 188],

    "muscle_mass": [25, 28, 30, 27, 32,
                    35, 29, 33, 36, 38],

    "body_fat": [18, 16, 15, 19, 14,
                 13, 17, 15, 12, 14]
}

df = pd.DataFrame(data)


# ==========================================
# 3. DATA PREPARATION
# ==========================================

# Calculate BMI
df["bmi"] = df["weight"] / (df["height"] / 100) ** 2

print("\n===== SPORTS DATASET =====")
print(df)

print("\n===== DATASET INFORMATION =====")
df.info()

print("\n===== DESCRIPTIVE STATISTICS =====")
print(df.describe())


# ==========================================
# 4. DEFINE FEATURES AND TARGET
# ==========================================

X = df[
    ["age", "weight", "height", "muscle_mass", "bmi"]
]

y = df["body_fat"]


# ==========================================
# 5. TRAIN-TEST SPLIT
# ==========================================

X_train, X_test, y_train, y_test = train_test_split(
    X,
    y,
    test_size=0.2,
    random_state=42
)

print("\n===== DATA SPLIT =====")
print("X_train:", X_train.shape)
print("X_test:", X_test.shape)
print("y_train:", y_train.shape)
print("y_test:", y_test.shape)

# ==========================================
# 6. CROSS VALIDATION
# ==========================================

kf = KFold(
    n_splits=4,
    shuffle=True,
    random_state=42
)


# ==========================================
# 7. DEFINE MODELS
# ==========================================

# Model 1: Baseline - All Features

baseline_pipeline = Pipeline([
    ("imputer", SimpleImputer(strategy="median")),
    ("regressor", RandomForestRegressor(
        n_estimators=100,
        random_state=42
    ))
])


# Model 2: Automatic Feature Selection

selection_pipeline = Pipeline([
    ("imputer", SimpleImputer(strategy="median")),

    ("feature_selection", SelectFromModel(
        estimator=RandomForestRegressor(
            n_estimators=100,
            random_state=42
        ),
        threshold="mean"
    )),

    ("regressor", RandomForestRegressor(
        n_estimators=100,
        random_state=42
    ))
])


# Model 3: Two Selected Features

two_feature_pipeline = Pipeline([
    ("imputer", SimpleImputer(strategy="median")),
    ("regressor", RandomForestRegressor(
        n_estimators=100,
        random_state=42
    ))
])

X_train_two = X_train[["height", "muscle_mass"]]


# ==========================================
# 8. EVALUATE MODELS WITH CROSS VALIDATION
# ==========================================

baseline_scores = -cross_val_score(
    baseline_pipeline,
    X_train,
    y_train,
    cv=kf,
    scoring="neg_mean_absolute_error"
)

selection_scores = -cross_val_score(
    selection_pipeline,
    X_train,
    y_train,
    cv=kf,
    scoring="neg_mean_absolute_error"
)

two_feature_scores = -cross_val_score(
    two_feature_pipeline,
    X_train_two,
    y_train,
    cv=kf,
    scoring="neg_mean_absolute_error"
)


# ==========================================
# 9. PRINT RESULTS
# ==========================================

print("\n===== CROSS VALIDATION RESULTS =====")

print("\nBaseline Model:")
print("Fold MAE:", baseline_scores)
print("Mean MAE:", baseline_scores.mean())
print("Std MAE:", baseline_scores.std())

print("\nFeature Selection Model:")
print("Fold MAE:", selection_scores)
print("Mean MAE:", selection_scores.mean())
print("Std MAE:", selection_scores.std())

print("\nTwo Feature Model:")
print("Fold MAE:", two_feature_scores)
print("Mean MAE:", two_feature_scores.mean())
print("Std MAE:", two_feature_scores.std())


# ==========================================
# 10. FEATURE SELECTION STABILITY
# ==========================================

selected_features_per_fold = []

print("\n===== FEATURE SELECTION STABILITY =====")

for fold_number, (train_idx, _) in enumerate(
    kf.split(X_train), start=1
):

    X_fold_train = X_train.iloc[train_idx]
    y_fold_train = y_train.iloc[train_idx]

    fold_pipeline = clone(selection_pipeline)

    fold_pipeline.fit(X_fold_train, y_fold_train)

    selector = fold_pipeline.named_steps["feature_selection"]

    selected_features = X_fold_train.columns[
        selector.get_support()
    ].tolist()

    selected_features_per_fold.append(selected_features)

    print(f"\nFold {fold_number}:")
    print("Selected Features:", selected_features)


# ==========================================
# 11. CALCULATE FEATURE STABILITY
# ==========================================

n_splits = kf.get_n_splits()

print("\n===== FEATURE STABILITY SUMMARY =====")

for feature in X_train.columns:

    count = sum(
        feature in selected_features
        for selected_features in selected_features_per_fold
    )

    stability_percentage = (count / n_splits) * 100

    print(
        f"{feature}: {count}/{n_splits} "
        f"({stability_percentage:.1f}%)"
    )


    # ==========================================
    # 12. FEATURE IMPORTANCE
    # ==========================================

    # Train baseline model on the complete training set
baseline_pipeline.fit(X_train, y_train)

# Extract the trained Random Forest model
rf_model = baseline_pipeline.named_steps["regressor"]

# Get feature importance values
importance_values = rf_model.feature_importances_

# Create a DataFrame for feature importance
importance_df = pd.DataFrame({
    "Feature": X_train.columns,
    "Importance": importance_values
})

# Sort features by importance
importance_df = importance_df.sort_values(
    by="Importance",
    ascending=False
)

print("\n===== FEATURE IMPORTANCE =====")
print(importance_df.to_string(index=False))

# ==========================================
# 13. FEATURE IMPORTANCE PLOT
# ==========================================

plt.figure(figsize=(8, 5))

plt.barh(
    importance_df["Feature"],
    importance_df["Importance"]
)

plt.xlabel("Importance")
plt.ylabel("Features")
plt.title("Random Forest Feature Importance")

plt.gca().invert_yaxis()

plt.tight_layout()
plt.tight_layout()
plt.savefig(
    IMAGE_DIR / "feature_importance.png",
    dpi=300,
    bbox_inches="tight"
)
plt.show()

# ==========================================
# 14. FINAL MODEL TRAINING
# ==========================================

# Select the two features for training and testing
X_train_two = X_train[["height", "muscle_mass"]]
X_test_two = X_test[["height", "muscle_mass"]]

# Train the selected model on the complete training set
two_feature_pipeline.fit(X_train_two, y_train)


# ==========================================
# 15. FINAL TEST PREDICTION
# ==========================================

# Predict body fat for unseen test samples
y_pred = two_feature_pipeline.predict(X_test_two)

# Calculate absolute errors
absolute_errors = np.abs(y_test.values - y_pred)


# ==========================================
# 16. FINAL TEST RESULTS
# ==========================================

results_df = pd.DataFrame({
    "Athlete": df.loc[X_test.index, "athlete"].values,
    "Actual Body Fat": y_test.values,
    "Predicted Body Fat": y_pred,
    "Absolute Error": absolute_errors
})

print("\n===== FINAL TEST RESULTS =====")
print(results_df.to_string(index=False))

# Calculate final MAE
final_mae = mean_absolute_error(y_test, y_pred)

print("\nFinal Test MAE:", final_mae)

# ==========================================
# 17. RESIDUAL ANALYSIS
# ==========================================

# Calculate residuals
residuals = y_test.values - y_pred

# Add residuals to results DataFrame
results_df["Residual"] = residuals

print("\n===== RESIDUAL ANALYSIS =====")
print(results_df.to_string(index=False))

# Calculate residual statistics
mean_residual = np.mean(residuals)
max_absolute_error = np.max(np.abs(residuals))
min_absolute_error = np.min(np.abs(residuals))

print("\nMean Residual:", mean_residual)
print("Maximum Absolute Error:", max_absolute_error)
print("Minimum Absolute Error:", min_absolute_error)


# ==========================================
# 18. RESIDUAL PLOT
# ==========================================

plt.figure(figsize=(8, 5))

plt.scatter(
    y_pred,
    residuals,
    s=80
)

plt.axhline(
    y=0,
    linestyle="--"
)

plt.xlabel("Predicted Body Fat")
plt.ylabel("Residual")
plt.title("Residual Analysis")

plt.tight_layout()
plt.tight_layout()
plt.savefig(
    IMAGE_DIR / "residual_analysis.png",
    dpi=300,
    bbox_inches="tight"
)
plt.show()

# ==========================================
# 19. ACTUAL VS PREDICTED PLOT
# ==========================================

plt.figure(figsize=(8, 5))

plt.scatter(
    y_test,
    y_pred,
    s=100,
    label="Predictions"
)

# Ideal prediction line
min_value = min(y_test.min(), y_pred.min())
max_value = max(y_test.max(), y_pred.max())

plt.plot(
    [min_value, max_value],
    [min_value, max_value],
    linestyle="--",
    label="Ideal Prediction"
)

plt.xlabel("Actual Body Fat")
plt.ylabel("Predicted Body Fat")
plt.title("Actual vs Predicted Body Fat")

plt.legend()
plt.tight_layout()
plt.tight_layout()
plt.savefig(
    IMAGE_DIR / "actual_vs_predicted.png",
    dpi=300,
    bbox_inches="tight"
)
plt.show()




