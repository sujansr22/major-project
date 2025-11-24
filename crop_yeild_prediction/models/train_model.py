import os
import joblib
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.model_selection import train_test_split, RandomizedSearchCV
from sklearn.impute import SimpleImputer
from sklearn.ensemble import RandomForestRegressor
from xgboost import XGBRegressor
from sklearn.metrics import r2_score, mean_squared_error
from datetime import datetime

DATA_FILE = "data_cleaning/processed/final_dataset.csv"
ARTIFACT_DIR = "models/artifacts/"
METRICS_DIR = "models/metrics/"
PLOTS_DIR = "models/plots/"

os.makedirs(ARTIFACT_DIR, exist_ok=True)
os.makedirs(METRICS_DIR, exist_ok=True)
os.makedirs(PLOTS_DIR, exist_ok=True)

df = pd.read_csv(DATA_FILE)

target_cols = [c for c in df.columns if "YIELD" in c]
feature_cols = [c for c in df.columns if c not in target_cols + ["District_Key"]]

metrics_records = []

def evaluate_model(model, X_test, y_test):
    y_pred = model.predict(X_test)
    r2 = r2_score(y_test, y_pred)
    rmse = np.sqrt(mean_squared_error(y_test, y_pred))
    return r2, rmse

for target in target_cols:
    print(f"\n🚀 Training models for: {target}")
    X = df[feature_cols]
    y = df[target]

    imputer = SimpleImputer(strategy="mean")
    X_imputed = imputer.fit_transform(X)

    X_train, X_test, y_train, y_test = train_test_split(
        X_imputed, y, test_size=0.2, random_state=42
    )

    rf = RandomForestRegressor(random_state=42)
    rf.fit(X_train, y_train)
    rf_r2, rf_rmse = evaluate_model(rf, X_test, y_test)

    xgb = XGBRegressor(random_state=42, n_estimators=200, max_depth=6, learning_rate=0.1)
    xgb.fit(X_train, y_train)
    xgb_r2, xgb_rmse = evaluate_model(xgb, X_test, y_test)

    if xgb_r2 > rf_r2:
        best_model, best_name, best_r2, best_rmse = xgb, "XGBoost", xgb_r2, xgb_rmse
    else:
        best_model, best_name, best_r2, best_rmse = rf, "RandomForest", rf_r2, rf_rmse

    bundle = {"model": best_model, "imputer": imputer, "feature_cols": feature_cols}
    safe_target = target.replace(" ", "_").replace("(", "").replace(")", "")
    joblib.dump(bundle, f"{ARTIFACT_DIR}/{safe_target}__best.pkl")

    metrics_records.append([target, best_name, best_r2, best_rmse])

    importances = best_model.feature_importances_
    sorted_idx = np.argsort(importances)[::-1][:10]
    plt.figure(figsize=(8, 5))
    plt.barh(np.array(feature_cols)[sorted_idx], importances[sorted_idx])
    plt.title(f"Feature Importance - {target} ({best_name})")
    plt.gca().invert_yaxis()
    plt.tight_layout()
    plt.savefig(f"{PLOTS_DIR}/{safe_target}_importance.png")
    plt.close()

metrics_df = pd.DataFrame(metrics_records, columns=["Crop", "Best_Model", "R2", "RMSE"])
metrics_file = f"{METRICS_DIR}/metrics_summary_{datetime.now().strftime('%Y%m%d_%H%M')}.csv"
metrics_df.to_csv(metrics_file, index=False)
print(f"\n✅ Training complete. Metrics saved to {metrics_file}")
