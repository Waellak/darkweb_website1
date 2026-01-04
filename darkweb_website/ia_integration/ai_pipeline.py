"""
Real-time AI processing pipeline
"""
import asyncio
import json
from datetime import datetime
import logging
from typing import Dict, Any

from ai_threat_classifier import get_threat_classifier
from anomaly_detector import AnomalyDetector
from predictive_threats import ThreatPredictor

logger = logging.getLogger(__name__)

class AIProcessingPipeline:
    """Real-time AI processing for incoming threats"""
    
    def __init__(self):
        self.classifier = get_threat_classifier()
        self.anomaly_detector = AnomalyDetector()
        self.predictor = ThreatPredictor()
        self.processed_count = 0
        
    async def process_incoming_post(self, post_data: Dict) -> Dict:
        """Process incoming forum post with AI"""
        logger.info(f"AI processing post from {post_data.get('author', 'unknown')}")
        
        # Extract text
        text = post_data.get('content', '')
        
        # Parallel AI processing
        tasks = [
            self.classifier.classify_text(text),
            self._extract_actor_features(post_data),
            self._check_temporal_patterns(post_data)
        ]
        
        results = await asyncio.gather(*tasks)
        
        # Combine results
        ai_analysis = {
            'post_id': post_data.get('post_id'),
            'author': post_data.get('author'),
            'ai_classification': results[0],
            'actor_analysis': results[1],
            'temporal_analysis': results[2],
            'processing_timestamp': datetime.utcnow().isoformat(),
            'ai_pipeline_version': '1.0'
        }
        
        # Calculate overall AI threat score
        ai_analysis['ai_threat_score'] = self._calculate_ai_score(ai_analysis)
        
        self.processed_count += 1
        
        # Send to ELK
        self._send_to_elk(ai_analysis)
        
        return ai_analysis
    
    async def _extract_actor_features(self, post_data: Dict) -> Dict:
        """Extract and analyze actor features"""
        actor_data = {
            'actor': post_data.get('author', 'unknown'),
            'post_count': 1,  # Would query database for actual count
            'avg_post_length': len(post_data.get('content', '')),
            'timestamp': post_data.get('date', datetime.utcnow().isoformat())
        }
        
        anomaly_result = self.anomaly_detector.detect_actor_anomaly(actor_data)
        return anomaly_result
    
    async def _check_temporal_patterns(self, post_data: Dict) -> Dict:
        """Check for temporal anomalies"""
        # In a real system, this would analyze posting patterns
        return {
            'temporal_analysis': 'normal',
            'hour_of_day': datetime.now().hour,
            'day_of_week': datetime.now().weekday()
        }
    
    def _calculate_ai_score(self, ai_analysis: Dict) -> float:
        """Calculate overall AI threat score"""
        score = 0
        
        # Add classification confidence
        if 'ai_classification' in ai_analysis:
            score += ai_analysis['ai_classification']['confidence'] * 0.6
        
        # Add anomaly score
        if 'actor_analysis' in ai_analysis:
            anomaly = ai_analysis['actor_analysis']
            if anomaly.get('is_anomalous', False):
                score += 30
        
        return min(score, 100)
    
    def _send_to_elk(self, ai_analysis: Dict):
        """Send AI analysis to ELK"""
        try:
            # Use existing send_to_elk function
            from elk_integration.send_to_elk import send_to_elk
            
            elk_data = {
                'threat_type': 'ai_analysis',
                'source': 'ai_pipeline',
                'ai_analysis': ai_analysis,
                'timestamp': datetime.utcnow().isoformat()
            }
            
            send_to_elk(elk_data)
            logger.debug(f"Sent AI analysis to ELK for post {ai_analysis.get('post_id')}")
            
        except Exception as e:
            logger.error(f"Failed to send AI analysis to ELK: {e}")
