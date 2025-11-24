import os
import joblib
import pandas as pd

FEATURE_FILE = "data_cleaning/processed/final_merged/final_features.csv"
ARTIFACT_DIR = "models/artifacts/"
OUTPUT_FILE = "data_cleaning/processed/predicted_yield.csv"

features_df = pd.read_csv(FEATURE_FILE)

results = {"District_Key": features_df["District_Key"]}

for file in os.listdir(ARTIFACT_DIR):
    if file.endswith("__best.pkl"):
        crop = file.split("__")[0]
        bundle = joblib.load(os.path.join(ARTIFACT_DIR, file))
        model, imputer, feat_cols = bundle["model"], bundle["imputer"], bundle["feature_cols"]

        X = imputer.transform(features_df[feat_cols])
        preds = model.predict(X)

        results[crop] = preds

out_df = pd.DataFrame(results)
out_df.to_csv(OUTPUT_FILE, index=False)
print(f"\n✅ Predictions saved to {OUTPUT_FILE}")
