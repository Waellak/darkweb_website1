"""
Root-level ai_threat_classifier to fix import errors
"""
def get_threat_classifier():
    """Return a dummy classifier"""
    class DummyClassifier:
        def classify_text(self, text):
            text_lower = text.lower()
            if "malware" in text_lower or "ransomware" in text_lower:
                return {
                    "category": "malware",
                    "confidence": 85.0,
                    "all_scores": {
                        "normal": 10.0,
                        "malware": 85.0,
                        "ransomware": 3.0,
                        "exploit": 1.0,
                        "data_leak": 1.0
                    },
                    "text_snippet": text[:200]
                }
            else:
                return {
                    "category": "normal",
                    "confidence": 90.0,
                    "all_scores": {
                        "normal": 90.0,
                        "malware": 5.0,
                        "ransomware": 3.0,
                        "exploit": 1.0,
                        "data_leak": 1.0
                    },
                    "text_snippet": text[:200]
                }
    return DummyClassifier()

if __name__ == "__main__":
    # Test
    classifier = get_threat_classifier()
    print("Test 1 (normal):", classifier.classify_text("Hello world"))
    print("Test 2 (malware):", classifier.classify_text("Selling malware"))
