# CyberShield Analytics

A multi-page Streamlit dashboard for analysing synthetic Karnataka cyber-incident data.

## Project Structure

```
Cyber_incident_report/
├── app.py                          ← Streamlit entrypoint
├── data_loader.py                  ← CSV loading & cleaning module
├── report_verifier.py              ← Report quality-check engine
├── requirements.txt
├── data/
│   └── cyber_incident_synthetic_karnataka_500.csv
├── pages/
│   ├── overview.py                 ← Overview Dashboard
│   ├── area_analysis.py            ← Area Analysis
│   ├── predictive_analytics.py     ← Predictive Analytics
│   ├── report_verification.py      ← Report Verification
│   └── prevention_resolution.py    ← Prevention & Resolution
└── .streamlit/
    └── config.toml                 ← Dark-blue theme
```

## Setup & Run

### 1. Install Python
Download from https://www.python.org/downloads/ (Python 3.10, 3.11, or 3.12 recommended).  
During install, tick **"Add Python to PATH"**.

### 2. Install dependencies

Open a terminal in this folder and run:

```bash
pip install -r requirements.txt
```

### 3. Launch the app

```bash
streamlit run app.py
```

The dashboard opens automatically at **http://localhost:8501**

---

## Pages

| Page | Description |
|---|---|
| 🏠 Overview | KPI cards · attack-type donut · district bar · trend chart |
| 📍 Area Analysis | District selector · interactive bar · heatmap · drill-down |
| 📈 Predictive Analytics | NCRB data · linear regression · 2027 forecast |
| 🔍 Report Verification | Upload CSV · 5 automated checks · annotated download |
| 🛡️ Prevention & Resolution | Safety tips & corrective actions for 5 attack types |

## Data

The CSV (`data/cyber_incident_synthetic_karnataka_500.csv`) is **synthetic** practice data.
It is never modified by the application — all processing is in-memory only.
