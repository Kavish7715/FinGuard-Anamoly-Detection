# FinGuard - Anomaly Detection System

This project implements a robust anomaly detection system using Isolation Forest and HDBSCAN to identify fraudulent financial transactions.

## Features
- **Dual-Model Architecture**: Combines Isolation Forest for initial screening and HDBSCAN for cluster-based refinement.
- **Interactive Dashboard**: A premium web interface to upload data and visualize results.
- **Real-time Analysis**: Processes transactions and provides risk scores instantly.
- **Visual Insights**: Charts and graphs to understand risk distribution and temporal patterns.

## Setup

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

2. Run the application:
   ```bash
   python run_app.py
   ```

3. Open your browser at `http://127.0.0.1:8000`.

## Usage
1. Upload a CSV file containing transaction data.
2. Click "Analyze Transactions".
3. View the high-risk anomalies and download the report.
