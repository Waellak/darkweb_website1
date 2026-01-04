import requests
from bs4 import BeautifulSoup
from datetime import datetime
import hashlib
from db_config import get_connection
import time
from urllib.parse import urljoin
import logging

# Import enhanced ELK integration
try:
    from elk_integration.send_to_elk import (
        send_to_elk, 
        send_malware_detection, 
        send_forum_post,
        get_elk_client
    )
    ELK_ENABLED = True
except ImportError:
    ELK_ENABLED = False
    print("[WARNING] ELK integration module not found, continuing without ELK")

# Import malware detection
try:
    from malware_detection import analyze_text_for_malware
    MALWARE_DETECTION_ENABLED = True
except ImportError:
    MALWARE_DETECTION_ENABLED = False
    print("[WARNING] Malware detection module not found")

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('/var/log/darkweb/dread_crawler.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# ---- TOR PROXIES ----
proxies = {
    'http': 'socks5h://127.0.0.1:9050',
    'https': 'socks5h://127.0.0.1:9050'
}

# ---- API CONFIG ----
API_URL = "http://127.0.0.1:5001/api/posts"
MAX_RETRIES = 5
FAILED_LOG = "failed_sites.log"

# ---- DATABASE FUNCTION ----
def insert_forum_post(source_id, post_content, author, post_date, forum_url=None):
    """Insert post into database and send to ELK"""
    try:
        conn = get_connection()
        cursor = conn.cursor()
        
        # Generate hash for duplicate check
        post_hash = hashlib.sha256(f"{author}{post_content}".encode('utf-8')).hexdigest()

        # Check if post already exists
        cursor.execute("SELECT id FROM forum_posts WHERE post_hash=%s", (post_hash,))
        if cursor.fetchone():
            logger.info(f"Skipped duplicate post by {author}")
            cursor.close()
            conn.close()
            return False

        # Insert post
        query = """
            INSERT INTO forum_posts (source_id, post_content, author, post_date, post_hash, post_url)
            VALUES (%s, %s, %s, %s, %s, %s)
        """
        cursor.execute(query, (source_id, post_content, author, post_date, post_hash, forum_url))
        conn.commit()
        post_id = cursor.lastrowid
        cursor.close()
        conn.close()
        
        logger.info(f"Inserted post by {author} (ID: {post_id})")
        
        # Send to ELK if enabled
        if ELK_ENABLED:
            try:
                post_data = {
                    'forum': 'dread',
                    'author': author,
                    'content': post_content,
                    'url': forum_url or '',
                    'date': post_date.isoformat() if hasattr(post_date, 'isoformat') else str(post_date),
                    'post_id': post_id
                }
                
                # Send as forum post
                send_forum_post(post_data)
                
                # Run malware detection and send results
                if MALWARE_DETECTION_ENABLED:
                    send_malware_detection(post_content, metadata=post_data)
                else:
                    # Basic keyword check
                    if any(kw in post_content.lower() for kw in ['malware', 'ransomware', 'exploit', '0day']):
                        threat_data = {
                            'threat_type': 'suspicious_post',
                            'source': 'dread_forum',
                            'actor': author,
                            'confidence_score': 60,
                            'description': f'Suspicious post containing malware-related keywords',
                            'content_sample': post_content[:300],
                            'forum_url': forum_url
                        }
                        send_to_elk(threat_data)
                
            except Exception as e:
                logger.error(f"Failed to send to ELK: {str(e)}")
        
        return True
        
    except Exception as err:
        logger.error(f"Database error: {err}")
        return False

# ---- SEND TO FLASK API ----
def send_to_api(post):
    try:
        response = requests.post(API_URL, json=post, timeout=10)
        logger.info(f"API Response: {response.status_code}")
        return response.status_code == 200 or response.status_code == 201
    except Exception as e:
        logger.error(f"API Error: {e}")
        return False

# ---- CRAWLER FUNCTION ----
def crawl_dread(start_url, max_pages=1, delay=5):
    """Main crawling function with ELK integration"""
    url = start_url
    stats = {
        'posts_found': 0,
        'posts_inserted': 0,
        'malware_detected': 0,
        'elk_sent': 0
    }
    
    logger.info(f"Starting crawl of {start_url}")
    
    for page_num in range(1, max_pages + 1):
        success = False
        
        for attempt in range(1, MAX_RETRIES + 1):
            try:
                logger.info(f"Fetching page {page_num} (attempt {attempt}): {url}")
                response = requests.get(url, proxies=proxies, timeout=60)
                response.raise_for_status()
                success = True
                break
            except requests.exceptions.RequestException as e:
                logger.warning(f"Attempt {attempt} failed: {e}")
                time.sleep(5)

        if not success:
            logger.error(f"Could not fetch {url}")
            with open(FAILED_LOG, "a") as f:
                f.write(f"{datetime.now().isoformat()} - {url}\n")
            break

        soup = BeautifulSoup(response.text, "html.parser")
        posts = soup.find_all("div", class_="item")  # Adjust selector as needed
        
        logger.info(f"Found {len(posts)} posts on page {page_num}")
        stats['posts_found'] += len(posts)

        for post in posts:
            try:
                title = post.find("a", class_="title").get_text(strip=True) if post.find("a", class_="title") else "(No Title)"
                author = post.find("div", class_="author").get_text(strip=True) if post.find("div", class_="author") else "Anonymous"
                content = post.find("div", class_="postMain").get_text(strip=True) if post.find("div", class_="postMain") else ""
                
                combined_content = f"{title}\n\n{content}"
                
                # Insert into database
                inserted = insert_forum_post(
                    source_id=1,
                    post_content=combined_content,
                    author=author,
                    post_date=datetime.now(),
                    forum_url=url
                )
                
                if inserted:
                    stats['posts_inserted'] += 1
                    
                    # Send to API
                    post_data = {
                        "title": title,
                        "content": combined_content,
                        "author": author,
                        "url": url,
                        "date": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    }
                    send_to_api(post_data)
                    
                # Send crawling stats to ELK
                if ELK_ENABLED and page_num % 3 == 0:  # Every 3 pages
                    crawl_stats = {
                        'threat_type': 'crawl_stats',
                        'source': 'dread_crawler',
                        'description': f'Crawling statistics for {start_url}',
                        'pages_crawled': page_num,
                        'posts_found': stats['posts_found'],
                        'posts_inserted': stats['posts_inserted'],
                        'current_url': url,
                        'timestamp': datetime.utcnow().isoformat()
                    }
                    send_to_elk(crawl_stats)
                    stats['elk_sent'] += 1
                    
            except Exception as e:
                logger.error(f"Error processing post: {e}")
                continue

        # Find next page
        next_page = soup.find("a", class_="next")
        if next_page and 'href' in next_page.attrs:
            url = urljoin(start_url, next_page['href'])
            time.sleep(delay)
        else:
            logger.info("No more pages found")
            break
    
    # Send final stats to ELK
    if ELK_ENABLED:
        final_stats = {
            'threat_type': 'crawl_complete',
            'source': 'dread_crawler',
            'description': f'Crawl completed for {start_url}',
            'total_pages': min(page_num, max_pages),
            'total_posts_found': stats['posts_found'],
            'total_posts_inserted': stats['posts_inserted'],
            'elk_records_sent': stats['elk_sent'],
            'timestamp': datetime.utcnow().isoformat()
        }
        send_to_elk(final_stats)
    
    logger.info(f"Crawl completed. Stats: {stats}")
    return stats

# ---- ENTRY POINT ----
if __name__ == "__main__":
    # Test ELK connection if enabled
    if ELK_ENABLED:
        try:
            client = get_elk_client()
            if client.health_check():
                logger.info("ELK connection: ✓ OK")
            else:
                logger.warning("ELK connection: ✗ Unavailable")
        except Exception as e:
            logger.error(f"ELK connection test failed: {e}")
    
    onion_sites = [
        "http://expyuzz4wqqyqhjn.onion",
        "http://askonibijn6wl43mps54dlmsvmlqdwyebmj3gtatooa2ov3yxujtkcqd.onion"
    ]
    
    all_stats = []
    for site in onion_sites:
        logger.info(f"\n{'='*60}")
        logger.info(f"Starting crawl of: {site}")
        logger.info(f"{'='*60}")
        
        stats = crawl_dread(site, max_pages=2, delay=10)
        all_stats.append({'site': site, **stats})
        
        logger.info(f"Crawl of {site} completed")
        time.sleep(30)  # Longer delay between sites
    
    # Print summary
    logger.info("\n" + "="*60)
    logger.info("CRAWLING SUMMARY")
    logger.info("="*60)
    for stat in all_stats:
        logger.info(f"Site: {stat['site']}")
        logger.info(f"  Posts found: {stat['posts_found']}")
        logger.info(f"  Posts inserted: {stat['posts_inserted']}")
        logger.info(f"  ELK records sent: {stat.get('elk_sent', 0)}")
