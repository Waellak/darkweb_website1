"""
MariaDB database configuration for Kali Linux with low disk space
"""
import mysql.connector
from mysql.connector import Error
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def get_connection(max_retries=2, retry_delay=1):
    """
    Get database connection with retry logic
    """
    # Kali Linux: root often has no password
    configs = [
        # Try as crawler user first
        {
            'host': 'localhost',
            'user': 'crawler',
            'password': 'kali',
            'database': 'darkweb_monitor',
            'charset': 'utf8mb4',
            'collation': 'utf8mb4_unicode_ci',
            'autocommit': True,
            'connection_timeout': 5,
            'buffered': True,
            'use_pure': True
        },
        # Fallback to root (no password on Kali)
        {
            'host': 'localhost',
            'user': 'root',
            'password': '',
            'database': 'darkweb_monitor',
            'charset': 'utf8mb4',
            'collation': 'utf8mb4_unicode_ci',
            'autocommit': True,
            'connection_timeout': 5
        }
    ]
    
    for attempt in range(max_retries):
        for config in configs:
            try:
                logger.info(f"Attempt {attempt + 1}: Connecting as {config['user']}...")
                connection = mysql.connector.connect(**config)
                
                # Test connection
                cursor = connection.cursor()
                cursor.execute("SELECT 1")
                cursor.fetchall()
                cursor.close()
                
                logger.info(f"✅ Connected as {config['user']}")
                return connection
                
            except Error as e:
                logger.debug(f"Connection as {config['user']} failed: {e}")
                continue
        
        if attempt < max_retries - 1:
            logger.info(f"Retrying in {retry_delay} seconds...")
            import time
            time.sleep(retry_delay)
    
    logger.error("❌ All connection attempts failed")
    return None

def init_database():
    """Initialize or verify database"""
    print("Initializing MariaDB database...")
    
    conn = get_connection()
    if not conn:
        print("❌ Could not connect to database")
        return False
    
    cursor = conn.cursor()
    
    try:
        # Check if tables exist, create if not
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS forum_posts (
                id INT AUTO_INCREMENT PRIMARY KEY,
                source_id INT DEFAULT 1,
                post_content TEXT,
                author VARCHAR(255),
                post_date DATETIME DEFAULT CURRENT_TIMESTAMP,
                post_hash VARCHAR(64) UNIQUE,
                post_url VARCHAR(500),
                threat_level VARCHAR(20) DEFAULT 'info',
                threat_score INT DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                INDEX idx_author (author),
                INDEX idx_date (post_date),
                INDEX idx_threat (threat_level)
            ) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci
        """)
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS malware_logs (
                id INT AUTO_INCREMENT PRIMARY KEY,
                source VARCHAR(255),
                malware_name VARCHAR(255),
                description TEXT,
                detected_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                severity VARCHAR(20) DEFAULT 'medium',
                iocs_json TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                INDEX idx_source (source),
                INDEX idx_detected (detected_at),
                INDEX idx_severity (severity)
            ) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci
        """)
        
        # Add test data
        import hashlib
        from datetime import datetime
        
        test_hash = hashlib.sha256(b"test_data").hexdigest()
        cursor.execute("""
            INSERT IGNORE INTO forum_posts 
            (source_id, post_content, author, post_hash, post_url)
            VALUES (%s, %s, %s, %s, %s)
        """, (1, 'Test forum post for MariaDB', 'Admin', test_hash, 'http://test.onion'))
        
        cursor.execute("""
            INSERT IGNORE INTO malware_logs 
            (source, malware_name, description, severity)
            VALUES (%s, %s, %s, %s)
        """, ('Test', 'Test Malware', 'MariaDB test entry', 'medium'))
        
        conn.commit()
        
        # Verify
        cursor.execute("SELECT COUNT(*) FROM forum_posts")
        post_count = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM malware_logs")
        malware_count = cursor.fetchone()[0]
        
        print(f"✅ Database initialized successfully")
        print(f"   Forum posts: {post_count}")
        print(f"   Malware logs: {malware_count}")
        
        cursor.close()
        conn.close()
        return True
        
    except Exception as e:
        print(f"❌ Database initialization failed: {e}")
        return False

def test_connection():
    """Test database connection"""
    print("Testing MariaDB connection...")
    
    conn = get_connection()
    if conn:
        cursor = conn.cursor()
        
        try:
            # Check server version
            cursor.execute("SELECT VERSION()")
            version = cursor.fetchone()[0]
            print(f"✅ MariaDB version: {version}")
            
            # Check database
            cursor.execute("SELECT DATABASE()")
            db_name = cursor.fetchone()[0]
            print(f"✅ Connected to database: {db_name}")
            
            # Check tables
            cursor.execute("SHOW TABLES")
            tables = [table[0] for table in cursor.fetchall()]
            print(f"✅ Tables: {', '.join(tables)}")
            
            # Check data
            cursor.execute("SELECT COUNT(*) FROM forum_posts")
            post_count = cursor.fetchone()[0]
            print(f"✅ Forum posts: {post_count}")
            
            cursor.execute("SELECT COUNT(*) FROM malware_logs")
            malware_count = cursor.fetchone()[0]
            print(f"✅ Malware logs: {malware_count}")
            
            cursor.close()
            conn.close()
            return True
            
        except Exception as e:
            print(f"❌ Error during test: {e}")
            return False
    else:
        print("❌ Could not establish connection")
        return False

if __name__ == "__main__":
    if test_connection():
        print("\n✅ MariaDB is working correctly!")
    else:
        print("\n❌ MariaDB needs setup")
        init_database()
