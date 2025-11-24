# MP-dev
# 🌾 District & Field-Specific Monocot Crop Yield Prediction Web App  
### Using Sentinel-2 Satellite Data (Direct-from-Cloud)

## 🛰️ Overview

This web application predicts the **yield of monocot crops** such as **rice, wheat, maize, barley, and onion** using **Sentinel-2 satellite data** directly streamed via the **Google Earth Engine (GEE)** API.  
It allows users to either select a **district** or draw/upload a **custom field polygon**, automatically fetching **real-time vegetation indices and weather features** to generate yield predictions using a trained **XGBoost model**.

---

## 🚀 Key Features

### 🧭 Input Modes
- **District-based Prediction**: Select any district from supported states of India.  
- **Field-based Prediction**: Upload or draw a custom polygon on the map for localized yield estimation.

### 🛰️ Data Integration
- **Sentinel-2 Satellite Indices**: NDVI, EVI, SAVI, and other vegetation indicators fetched dynamically via Google Earth Engine.  
- **Climate Data Sources**: NASA POWER or ERA5 weather datasets (temperature, rainfall, humidity).  
- **Cloud Processing**: Data is processed directly from the cloud — no manual downloads required.

### 🤖 Machine Learning
- **Pre-trained XGBoost Model**: Built using historical satellite and weather data.  
- **Yield Prediction Output**: Estimated yield in tons per hectare (t/ha).  
- **Explainable AI (optional)**: SHAP visualizations showing factor contributions to predictions.

### 📊 Visualization
- **Interactive NDVI Time-Series Chart**: Seasonal vegetation trend visualization.  
- **Crop Distribution and Seasonal Summary**: Highlights growth phases and variation.  
- **Map View**: Displays selected district or drawn polygon overlay.

### 💡 Reports
- **Downloadable Reports**:  
  - **PDF Report** with prediction summary, NDVI graph, and environmental metrics.  
  - **CSV Export** of processed features and predicted results.

### ⚙️ Architecture
- **Frontend**: React + Tailwind CSS  
- **Backend**: Flask (Python)  
- **APIs**: Google Earth Engine, NASA POWER  
- **Model**: XGBoost (trained offline, integrated via Flask API)

---

## 🧩 Tech Stack

| Component | Technology |
|------------|-------------|
| Frontend | React.js, Tailwind CSS, Chart.js, Axios |
| Backend | Flask, Google Earth Engine API, XGBoost |
| Data | Sentinel-2, NASA POWER / ERA5 |
| Deployment | Streamlit Cloud / Render / AWS EC2 |
| Version Control | Git & GitHub |

---

## ⚙️ How It Works

1. **User Input:**  
   Select a district or upload a field polygon.

2. **Data Fetching:**  
   The app fetches Sentinel-2 and climate data for the selected area and season.

3. **Feature Extraction:**  
   Computes vegetation indices and aggregates features over time.

4. **Prediction:**  
   The trained XGBoost model predicts the yield for the chosen crop and location.

5. **Visualization & Reports:**  
   Displays NDVI graph, yield result, and allows report downloads.

---



