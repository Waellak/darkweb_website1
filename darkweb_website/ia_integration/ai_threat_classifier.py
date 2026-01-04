"""
AI-powered threat classifier using NLP
"""
import torch
from transformers import AutoTokenizer, AutoModelForSequenceClassification
import numpy as np
from typing import Dict, List, Tuple
import logging

logger = logging.getLogger(__name__)

class ThreatClassifier:
    """AI model for classifying forum posts and threats"""
    
    def __init__(self, model_name="bert-base-uncased"):
        self.model_name = model_name
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        
        # Load pre-trained model and tokenizer
        self.tokenizer = AutoTokenizer.from_pretrained(model_name)
        self.model = AutoModelForSequenceClassification.from_pretrained(
            model_name,
            num_labels=5  # [normal, malware, ransomware, exploit, data_leak]
        ).to(self.device)
        
        # Threat categories
        self.categories = {
            0: "normal",
            1: "malware",
            2: "ransomware", 
            3: "exploit",
            4: "data_leak"
        }
        
        logger.info(f"AI Threat Classifier loaded on {self.device}")
    
    def classify_text(self, text: str) -> Dict:
        """Classify text into threat categories"""
        try:
            # Tokenize
            inputs = self.tokenizer(
                text,
                truncation=True,
                padding=True,
                max_length=512,
                return_tensors="pt"
            ).to(self.device)
            
            # Inference
            with torch.no_grad():
                outputs = self.model(**inputs)
                predictions = torch.nn.functional.softmax(outputs.logits, dim=-1)
                confidence, predicted_class = torch.max(predictions, dim=1)
            
            # Get results
            result = {
                "category": self.categories[predicted_class.item()],
                "confidence": confidence.item() * 100,
                "all_scores": {
                    cat: round(predictions[0][idx].item() * 100, 2)
                    for idx, cat in self.categories.items()
                },
                "text_snippet": text[:200]
            }
            
            logger.info(f"AI Classification: {result['category']} ({result['confidence']:.1f}%)")
            return result
            
        except Exception as e:
            logger.error(f"AI classification error: {e}")
            return {
                "category": "error",
                "confidence": 0,
                "all_scores": {},
                "error": str(e)
            }
    
    def batch_classify(self, texts: List[str]) -> List[Dict]:
        """Classify multiple texts efficiently"""
        results = []
        for text in texts:
            if len(text.strip()) > 10:  # Minimum text length
                results.append(self.classify_text(text))
        return results
    
    def fine_tune(self, training_data: List[Dict], epochs: int = 3):
        """Fine-tune model on custom dataset"""
        # Implementation for fine-tuning
        # You would need labeled data: {"text": "...", "label": 0}
        pass

# Global instance
_threat_classifier = None

def get_threat_classifier():
    """Get or create threat classifier"""
    global _threat_classifier
    if _threat_classifier is None:
        _threat_classifier = ThreatClassifier()
    return _threat_classifier
