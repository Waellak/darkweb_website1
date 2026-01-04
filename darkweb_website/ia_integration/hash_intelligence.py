"""
AI-powered hash analysis and clustering
"""
import hashlib
import numpy as np
from sklearn.cluster import DBSCAN
from typing import Dict, List, Set
import requests
import logging

logger = logging.getLogger(__name__)

class HashIntelligence:
    """AI system for malware hash analysis and clustering"""
    
    def __init__(self):
        self.virustotal_api_key = None  # Set your API key
        self.hash_clusters = {}
        
    def calculate_hash_features(self, hash_string: str) -> List[float]:
        """Calculate numerical features from hash"""
        features = []
        
        # Convert hex to numerical features
        hash_bytes = bytes.fromhex(hash_string)
        
        # Feature 1: Byte distribution
        byte_dist = [hash_bytes.count(b) / len(hash_bytes) for b in range(256)]
        features.extend(byte_dist[:10])  # First 10 bytes
        
        # Feature 2: Entropy
        entropy = self.calculate_entropy(hash_bytes)
        features.append(entropy)
        
        # Feature 3: Pattern features
        features.extend(self.extract_pattern_features(hash_string))
        
        return features
    
    def calculate_entropy(self, data: bytes) -> float:
        """Calculate Shannon entropy"""
        if not data:
            return 0
        
        entropy = 0
        for x in range(256):
            p_x = data.count(bytes([x])) / len(data)
            if p_x > 0:
                entropy += -p_x * np.log2(p_x)
        
        return entropy
    
    def extract_pattern_features(self, hash_str: str) -> List[float]:
        """Extract pattern features from hash"""
        features = []
        
        # Count repeated characters
        repeats = sum(1 for i in range(len(hash_str)-1) if hash_str[i] == hash_str[i+1])
        features.append(repeats / len(hash_str))
        
        # Count hexadecimal digit patterns
        hex_digits = set('0123456789abcdef')
        digit_count = sum(1 for c in hash_str.lower() if c in hex_digits)
        features.append(digit_count / len(hash_str))
        
        # Sequential pattern detection
        sequences = 0
        for i in range(len(hash_str)-2):
            if ord(hash_str[i+1]) == ord(hash_str[i]) + 1 and \
               ord(hash_str[i+2]) == ord(hash_str[i]) + 2:
                sequences += 1
        
        features.append(sequences / len(hash_str))
        
        return features
    
    def cluster_similar_hashes(self, hashes: List[str]) -> Dict:
        """Cluster similar hashes together"""
        if len(hashes) < 2:
            return {}
        
        # Extract features
        features = [self.calculate_hash_features(h) for h in hashes]
        X = np.array(features)
        
        # Apply DBSCAN clustering
        clustering = DBSCAN(eps=0.5, min_samples=2).fit(X)
        
        # Group hashes by cluster
        clusters = {}
        for i, label in enumerate(clustering.labels_):
            if label not in clusters:
                clusters[label] = []
            clusters[label].append(hashes[i])
        
        logger.info(f"Hash clustering: Found {len(clusters)} clusters")
        
        # Analyze clusters
        cluster_analysis = {}
        for label, hash_list in clusters.items():
            if label != -1:  # Skip noise
                cluster_analysis[f"cluster_{label}"] = {
                    "size": len(hash_list),
                    "hashes": hash_list[:5],  # First 5 hashes
                    "representative": self.find_cluster_representative(hash_list)
                }
        
        return cluster_analysis
    
    def find_cluster_representative(self, hashes: List[str]) -> str:
        """Find the most representative hash in cluster"""
        if not hashes:
            return ""
        
        # Simple approach: return the first hash
        return hashes[0]
    
    def check_virustotal(self, hash_string: str) -> Dict:
        """Check hash against VirusTotal (requires API key)"""
        if not self.virustotal_api_key:
            return {"error": "VirusTotal API key not configured"}
        
        try:
            url = f"https://www.virustotal.com/api/v3/files/{hash_string}"
            headers = {
                "x-apikey": self.virustotal_api_key
            }
            
            response = requests.get(url, headers=headers, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                attributes = data.get("data", {}).get("attributes", {})
                
                return {
                    "hash": hash_string,
                    "last_analysis_stats": attributes.get("last_analysis_stats", {}),
                    "reputation": attributes.get("reputation", 0),
                    "meaningful_name": attributes.get("meaningful_name", ""),
                    "type_tag": attributes.get("type_tag", ""),
                    "times_submitted": attributes.get("times_submitted", 0)
                }
            else:
                return {"error": f"VirusTotal API error: {response.status_code}"}
                
        except Exception as e:
            logger.error(f"VirusTotal check failed: {e}")
            return {"error": str(e)}
