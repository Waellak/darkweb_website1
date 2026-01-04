from flask import Flask, request, jsonify
import hashlib
from datetime import datetime
import logging
import mysql.connector

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Import db_config
try:
    from db_config import get_connection
    logger.info("✅ Using MariaDB database")
except ImportError as e:
    logger.error(f"❌ Failed to import db_config: {e}")
    raise

app = Flask(__name__)

@app.route('/api/posts', methods=['POST'])
def add_post():
    """Add a forum post to database"""
    data = request.get_json()
    if not data:
        return jsonify({"error": "No data received"}), 400

    # Extract data
    author = data.get("author", "Unknown")
    content = data.get("content", "")
    url = data.get("url", "")
    date = data.get("date", datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    source_id = data.get("source_id", 1)

    # Generate hash for duplicate prevention
    post_hash = hashlib.sha256(f"{author}{content}".encode('utf-8')).hexdigest()

    try:
        # Get connection
        conn = get_connection()
        if not conn:
            return jsonify({"error": "Database connection failed"}), 500
        
        cursor = conn.cursor()
        
        # Check for duplicate
        cursor.execute("SELECT id FROM forum_posts WHERE post_hash=%s", (post_hash,))
        if cursor.fetchone():
            cursor.close()
            conn.close()
            return jsonify({"status": "duplicate", "hash": post_hash}), 200

        # Insert post
        cursor.execute(
            "INSERT INTO forum_posts (source_id, post_content, author, post_date, post_hash, post_url) "
            "VALUES (%s, %s, %s, %s, %s, %s)",
            (source_id, content, author, date, post_hash, url)
        )
        
        post_id = cursor.lastrowid
        conn.commit()
        
        cursor.close()
        conn.close()
        
        logger.info(f"✅ Inserted post ID: {post_id} from {author}")
        return jsonify({
            "status": "inserted",
            "id": post_id,
            "hash": post_hash,
            "timestamp": datetime.now().isoformat()
        }), 201
        
    except mysql.connector.Error as e:
        logger.error(f"❌ Database error: {e}")
        return jsonify({"error": str(e)}), 500
    except Exception as e:
        logger.error(f"❌ Unexpected error: {e}")
        return jsonify({"error": str(e)}), 500

@app.route('/api/health', methods=['GET'])
def health():
    """Health check endpoint"""
    try:
        conn = get_connection()
        if conn:
            cursor = conn.cursor()
            cursor.execute("SELECT 1")
            cursor.fetchall()
            cursor.close()
            conn.close()
            
            return jsonify({
                "status": "healthy",
                "database": "mariadb",
                "timestamp": datetime.now().isoformat()
            })
        else:
            return jsonify({
                "status": "unhealthy",
                "database": "disconnected",
                "timestamp": datetime.now().isoformat()
            }), 500
            
    except Exception as e:
        return jsonify({
            "status": "error",
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        }), 500

@app.route('/api/stats', methods=['GET'])
def stats():
    """Get database statistics"""
    try:
        conn = get_connection()
        if not conn:
            return jsonify({"error": "Database connection failed"}), 500
        
        cursor = conn.cursor(dictionary=True)
        
        # Get counts
        cursor.execute("SELECT COUNT(*) as count FROM forum_posts")
        post_count = cursor.fetchone()['count']
        
        cursor.execute("SELECT COUNT(*) as count FROM malware_logs")
        malware_count = cursor.fetchone()['count']
        
        # Get recent posts
        cursor.execute("""
            SELECT id, author, LEFT(post_content, 100) as preview, created_at 
            FROM forum_posts 
            ORDER BY created_at DESC 
            LIMIT 5
        """)
        recent_posts = cursor.fetchall()
        
        cursor.close()
        conn.close()
        
        return jsonify({
            "forum_posts": post_count,
            "malware_logs": malware_count,
            "recent_posts": recent_posts,
            "timestamp": datetime.now().isoformat()
        })
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/test', methods=['GET'])
def test():
    """Test endpoint"""
    return jsonify({
        "message": "API Server is running with MariaDB",
        "timestamp": datetime.now().isoformat()
    })

if __name__ == "__main__":
    logger.info("Starting MariaDB API server on port 5001")
    app.run(host='0.0.0.0', port=5001, debug=True, use_reloader=False)
