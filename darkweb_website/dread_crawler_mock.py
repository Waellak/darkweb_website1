"""
Mock-only crawler - No Tor connection attempts
"""
import logging
from datetime import datetime
import random

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Mock threat data
THREAT_DATA = [
    {
        "author": "DarkVendor",
        "content": "Ransomware-as-a-Service platform available. Features: AES-256 encryption, C2 panel, decryptor builder. Price: 1 BTC",
        "keywords": ["ransomware", "malware", "encryption", "c2"],
        "hash": "a1b2c3d4e5f6789012345678901234567890123456789012345678901234567"
    },
    {
        "author": "DataLeaker",
        "content": "Fresh database dump: 500k user credentials from major social network. Includes emails and hashed passwords.",
        "keywords": ["data", "leak", "credentials", "database"],
        "hash": "b2c3d4e5f67890123456789012345678901234567890123456789012345678"
    },
    {
        "author": "0DayHunter",
        "content": "Windows 11 Local Privilege Escalation 0day. Requires user interaction. Selling for 5 BTC.",
        "keywords": ["0day", "exploit", "windows", "privilege"],
        "hash": "c3d4e5f678901234567890123456789012345678901234567890123456789"
    },
    {
        "author": "CardingKing",
        "content": "Credit card dumps with PIN. US/UK/EU cards available. Bulk discounts. Escrow accepted.",
        "keywords": ["carding", "credit", "fraud", "dumps"],
        "hash": "d4e5f6789012345678901234567890123456789012345678901234567890"
    },
    {
        "author": "BotMaster",
        "content": "DDoS botnet for rent. 50k+ bots, 500 Gbps capacity. Hourly/Daily rates. Test attacks available.",
        "keywords": ["botnet", "ddos", "attack", "rent"],
        "hash": "e5f67890123456789012345678901234567890123456789012345678901"
    }
]

def test_tor_connection():
    """Mock Tor test - always returns False to avoid connection attempts"""
    logger.info("[MOCK] Tor connection test (always False to prevent attempts)")
    return False  # Always false to use mock data

def insert_forum_post(source_id, post_content, author, post_date, forum_url=None):
    """Mock database insert"""
    try:
        # Try real database first
        from db_config import get_connection
        import hashlib
        
        conn = get_connection()
        if conn:
            cursor = conn.cursor()
            
            # Generate hash
            post_hash = hashlib.sha256(f"{author}{post_content}".encode()).hexdigest()
            
            # Check duplicate
            cursor.execute("SELECT id FROM forum_posts WHERE post_hash=%s", (post_hash,))
            if not cursor.fetchone():
                # Insert
                cursor.execute("""
                    INSERT INTO forum_posts 
                    (source_id, post_content, author, post_date, post_hash, post_url, threat_level, threat_score)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                """, (
                    source_id, post_content, author, post_date, post_hash, forum_url,
                    "high" if any(kw in post_content.lower() for kw in ['malware', 'ransomware', '0day']) else "medium",
                    random.randint(60, 90)
                ))
                conn.commit()
                logger.info(f"Inserted to DB: {author}")
            
            cursor.close()
            conn.close()
            return True
            
    except Exception as e:
        logger.warning(f"DB insert failed (using mock): {e}")
    
    # Mock successful insert
    logger.info(f"[MOCK] Inserted post by {author}")
    return True

def crawl_dread(start_url=None, max_pages=1, delay=5, use_mock=True):
    """Mock crawling - no Tor connection attempts"""
    logger.info(f"[MOCK] Starting crawl (mock mode)")
    
    # Always use mock data
    num_posts = random.randint(3, 7)
    selected_posts = random.sample(THREAT_DATA, min(num_posts, len(THREAT_DATA)))
    
    stats = {
        'posts_found': len(selected_posts),
        'posts_inserted': 0,
        'malware_detected': 0,
        'source': 'mock_data'
    }
    
    for post in selected_posts:
        # Create full post content
        full_content = f"{post['content']}\n\nContact: darkmarket.onion/{post['author'].lower()}"
        if 'hash' in post:
            full_content += f"\nSHA256: {post['hash']}"
        
        # Insert
        inserted = insert_forum_post(
            source_id=1,
            post_content=full_content,
            author=post['author'],
            post_date=datetime.now(),
            forum_url=f"http://mockforum.onion/post/{random.randint(1000, 9999)}"
        )
        
        if inserted:
            stats['posts_inserted'] += 1
            
            # Check for malware
            if any(kw in full_content.lower() for kw in ['malware', 'ransomware', 'exploit', 'virus']):
                stats['malware_detected'] += 1
    
    logger.info(f"Crawl completed: {stats}")
    return stats

def send_to_api(post):
    """Mock API function"""
    logger.info(f"[MOCK] API send for {post.get('author', 'Unknown')}")
    return True

# For ELK compatibility
try:
    from elk_integration.send_to_elk import send_to_elk
    ELK_ENABLED = True
except:
    ELK_ENABLED = False

if __name__ == "__main__":
    print("="*60)
    print("MOCK DARKWEB CRAWLER")
    print("="*60)
    print("This crawler uses mock data only (no Tor connection attempts)")
    print("")
    
    result = crawl_dread()
    print(f"\nCrawl result: {result}")
    print("\n✅ Ready for testing!")
