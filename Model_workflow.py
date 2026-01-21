#!/usr/bin/env python
# coding: utf-8

# In[5]:


import joblib
import numpy as np
import hdbscan
import pandas as pd


# In[3]:


def engineer_features(df):
    df = df.copy()

    # EXACT same logic as training
    df["log_amt_vs_user_avg"] = np.log1p(df["amt"] / df["user_avg_amt"])
    df["log_amt_vs_merchant_avg"] = np.log1p(df["amt"] / df["merchant_avg_amt"])
    df["log_time_gap_min"] = np.log1p(df["time_gap_min"])
    df['trans_date_trans_time'] = pd.to_datetime(df['trans_date_trans_time'])
    df["trans_hour"] = df["trans_date_trans_time"].dt.hour
    df["trans_dayofweek"] = df["trans_date_trans_time"].dt.dayofweek
    df["is_weekend"] = df["trans_dayofweek"].isin([5, 6]).astype(int)

    return df


# In[ ]:


# Load artifacts
if_pipeline = joblib.load("if_pipeline.pkl")
config = joblib.load("config.pkl")

# Flag to track if pipeline has been fitted
_pipeline_fitted = False

def run_inference(df):
    global _pipeline_fitted
    
    # If CSV path is given, load it
    if isinstance(df, str):
        df = pd.read_csv(df)
    else:
        df = df.copy()
        
    # Feature engineering
    df = engineer_features(df)

    # Isolation Forest scores
    X_if = df[config["if_features"]]
    
    # Fit the pipeline once on first call (Isolation Forest needs to fit on the data)
    if not _pipeline_fitted:
        if_pipeline.fit(X_if)
        _pipeline_fitted = True
    
    # Transform the data using the pipeline
    X_if_scaled = if_pipeline.named_steps["scaler"].transform(X_if)
    if_scores_raw = -if_pipeline.named_steps["isolation_forest"].score_samples(X_if_scaled)

    if_scores = (if_scores_raw - if_scores_raw.min()) / (
        if_scores_raw.max() - if_scores_raw.min()
    )

    df["if_anomaly_score"] = if_scores

    # Candidate pool
    threshold = np.quantile(if_scores, config["if_quantile"])
    candidate_pool = df[df["if_anomaly_score"] >= threshold].copy()

    # HDBSCAN refinement
    X_hdb = candidate_pool[config["hdb_features"]]

    hdb = hdbscan.HDBSCAN(
        min_cluster_size=30,
        min_samples=10,
        metric="euclidean",
        cluster_selection_method="eom"
    )

    labels = hdb.fit_predict(X_hdb)
    candidate_pool["refined_cluster"] = labels

    # HDBSCAN scores
    hdb_scores = hdb.outlier_scores_
    hdb_scores = (hdb_scores - hdb_scores.min()) / (
        hdb_scores.max() - hdb_scores.min()
    )

    candidate_pool["hdb_anomaly_score"] = hdb_scores

    # Final risk
    candidate_pool["final_risk_score"] = (
        config["hdb_weight"] * candidate_pool["hdb_anomaly_score"] +
        config["if_weight"] * candidate_pool["if_anomaly_score"]
    )

    return candidate_pool

