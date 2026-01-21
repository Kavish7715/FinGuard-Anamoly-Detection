from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import pandas as pd
import io
from Model_workflow import run_inference
import json

from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

app = FastAPI()

# Allow CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/")
async def read_index():
    return FileResponse('static/index.html')

@app.post("/predict")
async def predict(file: UploadFile = File(...)):
    if not file.filename.endswith('.csv'):
        raise HTTPException(status_code=400, detail="Only CSV files are supported")
    
    try:
        contents = await file.read()
        df = pd.read_csv(io.BytesIO(contents))
        
        # Normalize column names
        column_mapping = {
            'amount': 'amt',
            'transaction_amount': 'amt',
            'timestamp': 'trans_date_trans_time',
            'date': 'trans_date_trans_time',
            'datetime': 'trans_date_trans_time',
            'time_diff': 'time_gap_min',
            'time_gap': 'time_gap_min'
        }
        df = df.rename(columns=column_mapping)
        
        # Validate required columns (minimal set)
        required_columns = {'amt', 'trans_date_trans_time', 'cc_num', 'merchant'}
        missing_columns = required_columns - set(df.columns)
        
        if missing_columns:
            raise HTTPException(
                status_code=400, 
                detail=f"Missing required columns: {', '.join(missing_columns)}. Please ensure your CSV contains: Transaction Amount, Date/Time, Card Number, and Merchant."
            )
            
        # Calculate derived features if missing
        if 'user_avg_amt' not in df.columns:
            df['user_avg_amt'] = df.groupby('cc_num')['amt'].transform('mean')
            
        if 'merchant_avg_amt' not in df.columns:
            df['merchant_avg_amt'] = df.groupby('merchant')['amt'].transform('mean')
            
        if 'user_trans_count' not in df.columns:
            # Count transactions per user (cumulative count)
            df['user_trans_count'] = df.groupby('cc_num').cumcount() + 1
            
        # Calculate time_gap_min
        try:
            df['trans_date_trans_time'] = pd.to_datetime(df['trans_date_trans_time'])
            df = df.sort_values(['cc_num', 'trans_date_trans_time'])
            
            # Calculate time difference in minutes for each user
            df['time_gap_min'] = df.groupby('cc_num')['trans_date_trans_time'].diff().dt.total_seconds() / 60
            df['time_gap_min'] = df['time_gap_min'].fillna(0)
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"Error calculating time gap: {str(e)}")
        
        # Run inference
        results = run_inference(df)
        
        # Calculate risk distribution for ALL transactions
        all_risk_scores = results['final_risk_score'].values
        bins = [0, 0.2, 0.4, 0.6, 0.8, 1.0]
        risk_distribution = []
        
        for i in range(len(bins) - 1):
            count = ((all_risk_scores >= bins[i]) & (all_risk_scores < bins[i + 1])).sum()
            risk_distribution.append({
                'range': f'{bins[i]}-{bins[i+1]}',
                'count': int(count)
            })
        
        # Get top 80 highest risk transactions for the table
        top_results = results.sort_values(by="final_risk_score", ascending=False).head(80).copy()
        
        # Replace NaN and infinity values with None for JSON serialization
        top_results = top_results.replace([float('inf'), float('-inf')], None)
        top_results = top_results.fillna('')
        
        # Convert timestamps to string
        if 'trans_date_trans_time' in top_results.columns:
            top_results['trans_date_trans_time'] = top_results['trans_date_trans_time'].astype(str)
        
        # Reset index and add as ID column
        top_results = top_results.reset_index(drop=False)
        top_results = top_results.rename(columns={'index': 'id'})
        
        # Convert to dict with proper type conversion
        transactions_list = []
        for _, row in top_results.iterrows():
            record = {}
            for col in top_results.columns:
                value = row[col]
                # Convert numpy types to Python native types
                if hasattr(value, 'item'):
                    value = value.item()
                record[col] = value
            transactions_list.append(record)
        
        # Calculate overall statistics
        high_risk_count = int((all_risk_scores > 0.7).sum())
        avg_risk_score = float(all_risk_scores.mean())
        total_analyzed = int(len(all_risk_scores))
            
        return {
            'transactions': transactions_list,
            'riskDistribution': risk_distribution,
            'stats': {
                'highRiskCount': high_risk_count,
                'avgRiskScore': avg_risk_score,
                'totalAnalyzed': total_analyzed
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
