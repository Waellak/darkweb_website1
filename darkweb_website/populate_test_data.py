#!/usr/bin/env python3
"""
Populate MariaDB with test data
"""
from db_config import get_connection
import hashlib
from datetime import datetime, timedelta
import random

print("Populating MariaDB with test data...")

# Sample data
authors = ['DarkHacker', 'SecurityResearcher', 'AnonUser', 'ThreatActor', 'MalwareSeller']
threat_types = ['malware_sale', 'data_leak', 'exploit', 'ransomware', 'phishing']
malware_names = ['Locky', 'Emotet', 'WannaCry', 'TrickBot', 'Dridex']

conn = get_connection()
if not conn:
    print("❌ Cannot connect to database")
    exit(1)

cursor = conn.cursor()

# Add forum posts
print("Adding forum posts...")
for i in range(10):
    author = random.choice(authors)
    content = f"Post about {random.choice(threat_types)}. Sample content for testing. MD5: {hashlib.md5(str(i).encode()).hexdigest()}"
    post_hash = hashlib.sha256(f"{author}{content}{i}".encode()).hexdigest()
    post_date = datetime.now() - timedelta(days=random.randint(0, 30))
    
    cursor.execute("""
        INSERT IGNORE INTO forum_posts 
        (source_id, post_content, author, post_date, post_hash, post_url, threat_level, threat_score)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
    """, (
        1, 
        content, 
        author, 
        post_date, 
        post_hash, 
        f"http://forum.onion/post/{i}",
        random.choice(['info', 'low', 'medium', 'high']),
        random.randint(0, 100)
    ))

# Add malware logs
print("Adding malware logs...")
for i in range(5):
    malware = random.choice(malware_names)
    cursor.execute("""
        INSERT IGNORE INTO malware_logs 
        (source, malware_name, description, severity, iocs_json)
        VALUES (%s, %s, %s, %s, %s)
    """, (
        f"Source_{i}",
        malware,
        f"Detected {malware} in dark web forum",
        random.choice(['low', 'medium', 'high', 'critical']),
        '{"hashes": ["abc123", "def456"], "urls": ["http://malicious.onion"]}'
    ))

conn.commit()

# Show statistics
cursor.execute("SELECT COUNT(*) FROM forum_posts")
post_count = cursor.fetchone()[0]

cursor.execute("SELECT COUNT(*) FROM malware_logs")
malware_count = cursor.fetchone()[0]

cursor.execute("SELECT threat_level, COUNT(*) FROM forum_posts GROUP BY threat_level")
threat_stats = cursor.fetchall()

print(f"\n✅ Database populated successfully!")
print(f"   Forum posts: {post_count}")
print(f"   Malware logs: {malware_count}")
print(f"\nThreat level distribution:")
for level, count in threat_stats:
    print(f"   {level}: {count}")

cursor.close()
conn.close()
