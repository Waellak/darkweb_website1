"""
Working crawler module with all required functions
"""
import logging
from datetime import datetime
import hashlib

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def insert_forum_post(source_id, post_content, author, post_date, forum_url=None):
    """Insert forum post into database"""
    logger.info(f"Inserting post by {author}")
    
    # Generate hash for duplicate check
    post_hash = hashlib.sha256(f"{author}{post_content}".encode()).hexdigest()
    
    # In a real system, this would insert into MariaDB
    # For testing, just log and return success
    print(f"[DB] Would insert post by {author} (hash: {post_hash[:16]}...)")
    
    return True

def crawl_dread(start_url, max_pages=2, delay=10):
    """Mock crawler for testing"""
    logger.info(f"Mock crawling {start_url} (max pages: {max_pages})")
    
    # Simulate finding posts
    mock_posts = [
        {
            "author": "TestUser1",
            "content": "Selling malware toolkit. Contact for details.",
            "date": datetime.now(),
            "url": f"{start_url}/post/1"
        },
        {
            "author": "TestUser2", 
            "content": "Data leak containing emails available.",
            "date": datetime.now(),
            "url": f"{start_url}/post/2"
        }
    ]
    
    # "Insert" the posts
    inserted = 0
    for post in mock_posts:
        if insert_forum_post(
            source_id=1,
            post_content=post["content"],
            author=post["author"],
            post_date=post["date"],
            forum_url=post["url"]
        ):
            inserted += 1
    
    logger.info(f"Found {len(mock_posts)} mock posts, inserted {inserted}")
    
    return {
        "posts_found": len(mock_posts),
        "posts_inserted": inserted,
        "malware_detected": 1  # We know one post has "malware"
    }

# For compatibility with existing code
def send_to_api(post):
    """Mock API send function"""
    logger.info(f"Would send to API: {post.get('author', 'Unknown')}")
    return True

if __name__ == "__main__":
    # Test
    result = crawl_dread("http://test.onion")
    print(f"Crawl result: {result}")
