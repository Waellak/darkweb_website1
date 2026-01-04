"""
Predictive analytics for threat forecasting
"""
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from sklearn.ensemble import RandomForestRegressor
from prophet import Prophet
import logging
from typing import Dict, List, Tuple

logger = logging.getLogger(__name__)

class ThreatPredictor:
    """Predict future threats using time series analysis"""
    
    def __init__(self):
        self.models = {}
        self.history_days = 30
        
    def prepare_time_series(self, threat_data: List[Dict]) -> pd.DataFrame:
        """Prepare time series data for prediction"""
        df = pd.DataFrame(threat_data)
        
        if 'timestamp' not in df.columns:
            return pd.DataFrame()
        
        # Convert timestamp
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        df.set_index('timestamp', inplace=True)
        
        # Resample by hour
        hourly_counts = df.resample('H').size()
        
        # Create features
        time_series = pd.DataFrame({
            'ds': hourly_counts.index,
            'y': hourly_counts.values
        })
        
        return time_series
    
    def predict_threat_volume(self, historical_data: List[Dict], 
                            forecast_hours: int = 24) -> Dict:
        """Predict threat volume for next hours"""
        time_series = self.prepare_time_series(historical_data)
        
        if len(time_series) < 24:  # Need at least 24 hours of data
            return {"error": "Insufficient historical data"}
        
        # Use Facebook Prophet for time series forecasting
        model = Prophet(
            daily_seasonality=True,
            weekly_seasonality=True,
            yearly_seasonality=False
        )
        
        model.fit(time_series)
        
        # Create future dataframe
        future = model.make_future_dataframe(periods=forecast_hours, freq='H')
        forecast = model.predict(future)
        
        # Extract predictions
        predictions = forecast[['ds', 'yhat', 'yhat_lower', 'yhat_upper']].tail(forecast_hours)
        
        # Convert to list of dicts
        result = []
        for _, row in predictions.iterrows():
            result.append({
                'timestamp': row['ds'].isoformat(),
                'predicted_threats': round(row['yhat'], 1),
                'confidence_lower': round(row['yhat_lower'], 1),
                'confidence_upper': round(row['yhat_upper'], 1)
            })
        
        # Calculate risk level
        avg_prediction = predictions['yhat'].mean()
        risk_level = self.calculate_risk_level(avg_prediction)
        
        return {
            'predictions': result,
            'risk_level': risk_level,
            'avg_predicted_threats': round(avg_prediction, 1),
            'forecast_hours': forecast_hours
        }
    
    def calculate_risk_level(self, avg_threats: float) -> str:
        """Calculate risk level based on predicted threat volume"""
        if avg_threats > 20:
            return "critical"
        elif avg_threats > 10:
            return "high"
        elif avg_threats > 5:
            return "medium"
        elif avg_threats > 2:
            return "low"
        else:
            return "normal"
    
    def predict_threat_types(self, historical_data: List[Dict]) -> Dict:
        """Predict which threat types are most likely to appear"""
        df = pd.DataFrame(historical_data)
        
        if 'threat_type' not in df.columns:
            return {}
        
        # Count threat types
        threat_counts = df['threat_type'].value_counts()
        
        # Calculate probabilities (simple frequency-based)
        total = threat_counts.sum()
        probabilities = {threat: count/total for threat, count in threat_counts.items()}
        
        # Predict next likely threats (top 3)
        top_threats = threat_counts.head(3).index.tolist()
        
        return {
            'probabilities': {k: round(v*100, 2) for k, v in probabilities.items()},
            'predicted_next_threats': top_threats,
            'confidence': round(max(probabilities.values())*100, 2) if probabilities else 0
        }
