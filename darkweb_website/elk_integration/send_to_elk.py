"""
Simple ELK sender that works without complex logging
"""
import requests
import json
from datetime import datetime

def send_to_elk(threat_data):
    """
    Send threat data to Logstash
    """
    url = "http://localhost:5044"
    
    try:
        # Add timestamp if missing
        if 'timestamp' not in threat_data:
            threat_data['timestamp'] = datetime.utcnow().isoformat()
        
        # Send to Logstash
        response = requests.post(
            url,
            json=threat_data,
            headers={'Content-Type': 'application/json'},
            timeout=5
        )
        
        if response.status_code == 200:
            print(f"✓ Sent to ELK: {threat_data.get('threat_type', 'unknown')}")
            return True
        else:
            print(f"✗ Logstash error: {response.status_code}")
            return False
            
    except requests.exceptions.ConnectionError:
        print(f"✗ Cannot connect to Logstash at {url}")
        return False
    except Exception as e:
        print(f"✗ Error: {e}")
        return False

def test_elk():
    """Test ELK connection"""
    print("Testing ELK connection...")
    
    test_data = {
        'threat_type': 'connection_test',
        'source': 'system',
        'description': 'Testing ELK connection',
        'timestamp': datetime.utcnow().isoformat()
    }
    
    if send_to_elk(test_data):
        print("✓ ELK connection successful!")
        return True
    else:
        print("✗ ELK connection failed")
        return False

if __name__ == "__main__":
    test_elk()
