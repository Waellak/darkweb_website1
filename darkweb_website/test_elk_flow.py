import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), "elk_integration"))

from send_to_elk import send_to_elk
from datetime import datetime
import random
import time

# Example list of threat types and actors
threat_types = ["malware_sale", "ransomware", "data_leak", "exploit_kit"]
actors = ["RedGroup", "DarkHounds", "ShadowTeam", "ZeroDay"]

# Simulate crawler detecting threats
def simulate_threat_detection(n=5):
    for i in range(n):
        threat = {
            "source": f"forum_{random.randint(1,3)}",
            "actor": random.choice(actors),
            "threat_type": random.choice(threat_types),
            "confidence_score": round(random.uniform(50, 95), 2),
            "description": f"Simulated threat #{i+1} detected in forum.",
            "timestamp": datetime.utcnow().isoformat(),
            "language": "en"
        }
        send_to_elk(threat)
        time.sleep(1)  # simulate delay between posts

if __name__ == "__main__":
    simulate_threat_detection(10)
