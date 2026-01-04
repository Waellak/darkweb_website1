"""
AI-powered anomaly detection for threat actors and behaviors
"""
import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler
from datetime import datetime, timedelta
import json
import logging
from typing import Dict, List, Any

logger = logging.getLogger(__name__)

class AnomalyDetector:
    """Detect anomalous behaviors in dark web activities"""
    
    def __init__(self):
        self.models = {}
        self.scalers = {}
        self.behavior_features = [
            'post_frequency',
            'avg_post_length',
            'malware_mentions',
            'hash_count',
            'url_count',
            'keyword_density'
        ]
        
    def extract_actor_features(self, actor_data: Dict) -> np.ndarray:
        """Extract features from actor behavior"""
        features = []
        
        # Calculate features
        features.append(actor_data.get('post_count', 0))
        features.append(actor_data.get('avg_post_length', 0))
        features.append(actor_data.get('malware_mentions', 0))
        features.append(actor_data.get('hash_count', 0))
        features.append(actor_data.get('url_count', 0))
        features.append(actor_data.get('suspicious_keywords', 0))
        
        return np.array(features).reshape(1, -1)
    
    def detect_actor_anomaly(self, actor_data: Dict) -> Dict:
        """Detect if an actor's behavior is anomalous"""
        actor_id = actor_data.get('actor', 'unknown')
        
        if actor_id not in self.models:
            # Initialize new model for this actor
            self.models[actor_id] = IsolationForest(
                contamination=0.1,
                random_state=42
            )
            self.scalers[actor_id] = StandardScaler()
            
            # Train on initial data (simulated)
            X_train = np.random.randn(10, len(self.behavior_features))
            X_train_scaled = self.scalers[actor_id].fit_transform(X_train)
            self.models[actor_id].fit(X_train_scaled)
        
        # Extract features and predict
        features = self.extract_actor_features(actor_data)
        features_scaled = self.scalers[actor_id].transform(features)
        
        prediction = self.models[actor_id].predict(features_scaled)
        anomaly_score = self.models[actor_id].score_samples(features_scaled)
        
        is_anomalous = prediction[0] == -1
        confidence = abs(anomaly_score[0])
        
        result = {
            'actor': actor_id,
            'is_anomalous': bool(is_anomalous),
            'anomaly_score': float(anomaly_score[0]),
            'confidence': float(confidence),
            'features': dict(zip(self.behavior_features, features[0])),
            'timestamp': datetime.utcnow().isoformat()
        }
        
        if is_anomalous:
            logger.warning(f"Anomalous actor detected: {actor_id} (score: {anomaly_score[0]:.2f})")
        
        return result
    
    def detect_temporal_anomalies(self, time_series_data: List[Dict]) -> List[Dict]:
        """Detect anomalies in temporal patterns"""
        anomalies = []
        
        # Simple temporal anomaly: sudden spike in activity
        post_counts = [d.get('post_count', 0) for d in time_series_data]
        
        if len(post_counts) >= 3:
            mean = np.mean(post_counts[:-1])
            std = np.std(post_counts[:-1])
            latest = post_counts[-1]
            
            # Check if latest is 3 standard deviations above mean
            if std > 0 and (latest - mean) > 3 * std:
                anomaly = {
                    'type': 'activity_spike',
                    'severity': 'high',
                    'mean_activity': float(mean),
                    'current_activity': int(latest),
                    'deviation': float((latest - mean) / std),
                    'timestamp': datetime.utcnow().isoformat()
                }
                anomalies.append(anomaly)
                logger.warning(f"Activity spike detected: {latest} posts (mean: {mean:.1f})")
        
        return anomalies
