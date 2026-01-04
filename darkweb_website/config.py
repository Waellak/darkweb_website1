"""
Centralized configuration for DarkWeb Threat Intelligence Platform
"""
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class Config:
    """Base configuration"""
    # Flask
    SECRET_KEY = os.getenv('SECRET_KEY', 'dev-secret-key-change-in-production')
    DEBUG = os.getenv('DEBUG', 'False').lower() == 'true'
    
    # Database
    DB_HOST = os.getenv('DATABASE_HOST', 'localhost')
    DB_NAME = os.getenv('DATABASE_NAME', 'darkweb_monitor')
    DB_USER = os.getenv('DATABASE_USER', 'crawler')
    DB_PASSWORD = os.getenv('DATABASE_PASSWORD', 'kali')
    
    # ELK Stack
    ELK_HOST = os.getenv('ELK_HOST', 'http://localhost:9200')
    LOGSTASH_HOST = os.getenv('LOGSTASH_HOST', 'http://localhost:5044')
    KIBANA_HOST = os.getenv('KIBANA_HOST', 'http://localhost:5601')
    
    # Tor Proxy
    TOR_PROXY = os.getenv('TOR_PROXY', 'socks5h://127.0.0.1:9050')
    
    # Paths
    LOG_DIR = '/var/log/darkweb'
    DATA_DIR = os.path.join(os.path.dirname(__file__), 'data')
    
    # Crawling
    MAX_CRAWL_PAGES = 5
    CRAWL_DELAY = 10  # seconds
    MAX_RETRIES = 3
    
    # Alerting
    ALERT_THRESHOLD_CRITICAL = 80
    ALERT_THRESHOLD_HIGH = 60
    ALERT_THRESHOLD_MEDIUM = 40
    
    # Logging
    LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')
    LOG_FORMAT = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    
    @classmethod
    def get_database_url(cls):
        """Get database connection URL"""
        return {
            'host': cls.DB_HOST,
            'database': cls.DB_NAME,
            'user': cls.DB_USER,
            'password': cls.DB_PASSWORD,
            'charset': 'utf8mb4'
        }
    
    @classmethod
    def get_tor_proxies(cls):
        """Get Tor proxy configuration"""
        return {
            'http': cls.TOR_PROXY,
            'https': cls.TOR_PROXY
        }
    
    @classmethod
    def validate_config(cls):
        """Validate configuration"""
        errors = []
        
        # Check required settings
        if not cls.SECRET_KEY or cls.SECRET_KEY == 'dev-secret-key-change-in-production':
            errors.append("SECRET_KEY must be set in production")
        
        # Check ELK connectivity
        import requests
        try:
            response = requests.get(cls.ELK_HOST, timeout=5)
            if response.status_code != 200:
                errors.append(f"Cannot connect to Elasticsearch at {cls.ELK_HOST}")
        except:
            errors.append(f"Cannot connect to Elasticsearch at {cls.ELK_HOST}")
        
        return errors

# Create configuration instance
config = Config()
