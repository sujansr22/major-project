import os
import sys
import traceback
import base64
import io
import joblib
import numpy as np

from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import pandas as pd

BASE_DIR = os.path.dirname(__file__)
FRONTEND_DIR = os.path.join(os.path.dirname(BASE_DIR), "frontend")
ROOT_DIR = os.path.abspath(os.path.join(BASE_DIR, ".."))

MODEL_DIR = os.path.join(ROOT_DIR, "models", "artifacts")
DATASET_PRIMARY = os.path.join(ROOT_DIR, "data_cleaning", "processed", "final_dataset.csv")
DATASET_FALLBACK = os.path.join("/mnt/data", "final_dataset.csv")

sys.path.append(ROOT_DIR)

try:
    import data_manager
except Exception as e:
    data_manager = None
    print("[app.py] Warning: failed to import data_manager:", e)

app = Flask(__name__, static_folder=FRONTEND_DIR, static_url_path="/frontend")
CORS(app)

FEATURES_PRIMARY = os.path.join(ROOT_DIR, "data_cleaning", "processed", "final_features.csv")
FEATURES_FALLBACK = os.path.join("/mnt/data", "final_features.csv")

def _locate_features_file():
    if os.path.exists(FEATURES_PRIMARY):
        return FEATURES_PRIMARY
    if os.path.exists(FEATURES_FALLBACK):
        return FEATURES_FALLBACK
    return None


@app.route("/")
def root_index():
    """Serve index.html at root"""
    return send_from_directory(FRONTEND_DIR, "index.html")

@app.route("/frontend/<path:filename>")
def frontend_file(filename):
    """Serve static frontend files under /frontend/*"""
    return send_from_directory(FRONTEND_DIR, filename)


@app.route("/api/districts", methods=["GET"])
def api_districts():
    """
    Return districts as list of {"id": "<state_district>", "name": "<District (State)>"}
    Keeps the original key as `id` and provides a user-friendly `name`.
    """
    try:
        raw = []
        if data_manager is not None:
            raw = getattr(data_manager, "DISTRICTS", []) or []
        formatted = []
        for key in raw:
            try:
                parts = key.split('_')
                if len(parts) >= 2:
                    state = parts[0].replace('_', ' ')
                    district = " ".join(parts[1:]).replace('_', ' ')
                    display = f"{district} ({state})"
                else:
                    display = key.replace('_', ' ')
                formatted.append({"id": key, "name": display})
            except Exception:
                formatted.append({"id": key, "name": key})
        if not formatted:
            return jsonify([{"id":"Kurnool","name":"Kurnool"}])
        return jsonify(formatted)
    except Exception as e:
        return jsonify({"error": str(e), "trace": traceback.format_exc()}), 500

@app.route("/api/crops", methods=["GET"])
def api_crops():
    """Return available crops (from model artifacts if present)."""
    try:
        model_dir = os.path.join(ROOT_DIR, "models", "artifacts")
        if os.path.isdir(model_dir):
            crops = [f.replace("__best.pkl", "") for f in os.listdir(model_dir) if f.endswith("__best.pkl")]
            return jsonify(crops)
        return jsonify(["rice", "wheat", "maize"])
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/api/ndvi", methods=["POST"])
def api_ndvi_local():
    """
    Local NDVI demo endpoint using final_features.csv.
    Expects JSON: { "district": "<state_district>", "start":"YYYY-MM-DD", "end":"YYYY-MM-DD" (optional) }
    Returns: { "timeseries": [...], "csv_base64": "..." }
    """
    try:
        payload = request.get_json(force=True)
        district = payload.get("district")
        start = payload.get("start")
        end = payload.get("end")

        if not district:
            return jsonify({"error": "district is required"}), 400

        features_file = _locate_features_file()
        if features_file is None:
            return jsonify({"error": "features CSV not found on server (checked primary and fallback)"}), 500

        df = pd.read_csv(features_file)

        df_filtered = df[df["District_Key"].astype(str) == str(district)]

        if df_filtered.empty:
            df_filtered = df[df["District_Key"].astype(str).str.contains(str(district), case=False, na=False)]

        if df_filtered.empty:
            return jsonify({"error": f"No NDVI records found for district '{district}' in {os.path.basename(features_file)}"}), 404

        date_col = None
        for candidate in ["date", "Date", "acq_date", "IMAGE_DATE", "image_date"]:
            if candidate in df_filtered.columns:
                date_col = candidate
                break

        if date_col and (start or end):
            df_filtered[date_col] = pd.to_datetime(df_filtered[date_col], errors="coerce")
            if start:
                df_filtered = df_filtered[df_filtered[date_col] >= pd.to_datetime(start)]
            if end:
                df_filtered = df_filtered[df_filtered[date_col] <= pd.to_datetime(end)]

        timeseries = []
        ndvi_cols = [c for c in ["NDVI_mean", "NDVI_min", "NDVI_max", "NDVI_std", "NDVI"] if c in df_filtered.columns]

        for _, row in df_filtered.iterrows():
            rec = {
                "District_Key": str(row.get("District_Key", "")),
                "date": str(row.get(date_col, "")) if date_col else None
            }
            for c in ndvi_cols:
                v = row.get(c)
                rec[c] = None if pd.isna(v) else float(v)
            for c in ["TEMP_mean", "Rainfall_mean"]:
                if c in row.index:
                    v = row.get(c)
                    rec[c] = None if pd.isna(v) else float(v)
            timeseries.append(rec)

        csv_buf = io.StringIO()
        df_filtered.to_csv(csv_buf, index=False)
        csv_bytes = csv_buf.getvalue().encode("utf-8")
        csv_b64 = base64.b64encode(csv_bytes).decode("utf-8")

        return jsonify({"timeseries": timeseries, "csv_base64": csv_b64}), 200

    except Exception as e:
        return jsonify({"error": str(e), "trace": traceback.format_exc()}), 500

@app.route("/api/debug_districts", methods=["GET"])
def api_debug_districts():
    """Debug route: returns count and sample of data_manager.DISTRICTS"""
    try:
        import data_manager
        d = getattr(data_manager, "DISTRICTS", None)
        if d is None:
            return jsonify({"error": "data_manager.DISTRICTS not found"}), 500
        return jsonify({"count": len(d), "sample": d[:50]})
    except Exception as e:
        return jsonify({"error": str(e), "trace": traceback.format_exc()}), 500

_dataset_df = None
def load_dataset():
    global _dataset_df
    if _dataset_df is None:
        p = DATASET_PRIMARY if os.path.exists(DATASET_PRIMARY) else (DATASET_FALLBACK if os.path.exists(DATASET_FALLBACK) else None)
        if p is None:
            _dataset_df = pd.DataFrame()
        else:
            _dataset_df = pd.read_csv(p)
            print(f"[app.py] Loaded dataset for predictions: {p} (shape={_dataset_df.shape})")
    return _dataset_df

_model_cache = {}
def load_model_bundle(crop_name):
    """Load model bundle from MODEL_DIR named <crop_name>__best.pkl"""
    if crop_name in _model_cache:
        return _model_cache[crop_name]
    model_path = os.path.join(MODEL_DIR, f"{crop_name}__best.pkl")
    if not os.path.exists(model_path):
        return None
    try:
        bundle = joblib.load(model_path)
        _model_cache[crop_name] = bundle
        return bundle
    except Exception as e:
        print("[app.py] Error loading model bundle:", e)
        return None

@app.route("/api/predict", methods=["POST"])
def api_predict():
    """
    Expects JSON:
    {
      "crop": "<crop_name>",             # required — model filename base or dataset column name
      "season": "<season>",              # optional (e.g., Kharif/Rabi/Summer)
      "area_ha": 10.5,                   # required numeric (hectares)
      "features": { "NDVI_mean": 0.45, ... }  # optional feature overrides
    }
    Response:
    {
      "per_ha": 2500.0,
      "total_yield": 25000.0,
      "units": "Kg",
      "chart": { "labels": [...], "values":[...] },
      "report": "Short textual summary"
    }
    """
    try:
        payload = request.get_json(force=True)
        crop = payload.get("crop")
        season = payload.get("season", None)
        area = payload.get("area_ha", None)
        features = payload.get("features", {}) or {}

        if not crop:
            return jsonify({"error":"`crop` is required"}), 400
        if area is None:
            return jsonify({"error":"`area_ha` is required (numeric)"}), 400
        try:
            area = float(area)
        except Exception:
            return jsonify({"error":"`area_ha` must be numeric"}), 400

        bundle = load_model_bundle(crop)
        dataset = load_dataset()

        per_ha_pred = None
        method = None

        if bundle is not None:
            model = bundle.get("model") or bundle.get("estimator") or None
            imputer = bundle.get("imputer", None)
            feature_cols = bundle.get("feature_cols", None)

            if model is None or feature_cols is None:
                bundle = None
            else:
                X_row = []
                for col in feature_cols:
                    if col in features and features[col] is not None:
                        X_row.append(features[col])
                    else:
                        if col in dataset.columns:
                            mean_val = dataset[col].dropna().mean()
                            X_row.append(float(mean_val) if not pd.isna(mean_val) else 0.0)
                        else:
                            X_row.append(0.0)
                X_arr = np.array(X_row).reshape(1, -1)
                try:
                    if imputer is not None and hasattr(imputer, "transform"):
                        X_arr = imputer.transform(X_arr)
                    pred_raw = model.predict(X_arr)[0]
                    per_ha_pred = float(pred_raw)
                    method = "model"
                except Exception as e:
                    print("[app.py] model predict failed:", e)
                    per_ha_pred = None
                    method = None

        if per_ha_pred is None:
            fallback_val = None
            if not dataset.empty:
                if crop in dataset.columns:
                    fallback_val = dataset[crop].dropna().mean()
                else:
                    matches = [c for c in dataset.columns if crop.lower() in c.lower()]
                    if matches:
                        fallback_val = dataset[matches[0]].dropna().mean()
            if fallback_val is None or pd.isna(fallback_val):
                per_ha_pred = 0.0
                method = "fallback_zero"
            else:
                per_ha_pred = float(fallback_val)
                method = "historical_mean"

        total_yield = per_ha_pred * area

        hist_mean = None
        if not dataset.empty:
            if crop in dataset.columns:
                hist_mean = float(dataset[crop].dropna().mean())
            else:
                matches = [c for c in dataset.columns if crop.lower() in c.lower()]
                if matches:
                    hist_mean = float(dataset[matches[0]].dropna().mean())

        chart_labels = []
        chart_values = []
        if hist_mean is not None:
            chart_labels = ["Historical mean (per ha)", "Predicted (per ha)"]
            chart_values = [hist_mean, per_ha_pred]
        else:
            chart_labels = ["Predicted (per ha)"]
            chart_values = [per_ha_pred]

        report_lines = []
        report_lines.append(f"Crop: {crop}")
        if season:
            report_lines.append(f"Season: {season}")
        report_lines.append(f"Area (ha): {area:.3f}")
        report_lines.append(f"Predicted yield (per ha): {per_ha_pred:.2f} Kg/ha")
        report_lines.append(f"Total predicted yield: {total_yield:.2f} Kg")
        report_lines.append(f"Method: {method}")
        report_lines.append("")
        if method == "model":
            report_lines.append("Model used: stored model from artifacts.")
        elif method == "historical_mean":
            report_lines.append("Model not found; using historical mean from dataset.")
        else:
            report_lines.append("No model or historical data available; prediction is zero.")

        report = "\n".join(report_lines)

        return jsonify({
            "per_ha": round(per_ha_pred, 4),
            "total_yield": round(total_yield, 4),
            "units": "Kg",
            "chart": {"labels": chart_labels, "values": chart_values},
            "report": report
        }), 200

    except Exception as e:
        return jsonify({"error": str(e), "trace": traceback.format_exc()}), 500

if __name__ == "__main__":
    print("[app.py] Starting server")
    print("[app.py] FRONTEND_DIR:", FRONTEND_DIR)
    print("[app.py] FEATURES_PRIMARY:", FEATURES_PRIMARY)
    print("[app.py] FEATURES_FALLBACK:", FEATURES_FALLBACK)
    app.run(debug=True, port=5000)
