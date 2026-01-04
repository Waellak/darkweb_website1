"""
DarkWeb Threat Intelligence Platform - Clean Version
"""
from flask import Flask, render_template, jsonify, request
import requests
from datetime import datetime
import json
import mysql.connector

app = Flask(__name__)

# Import db_config
try:
    from db_config import get_connection
    print("✅ Using MariaDB database")
except ImportError as e:
    print(f"❌ db_config import error: {e}")

@app.route('/')
def index():
    """Main dashboard page"""
    return render_template('index.html')

@app.route('/api/health')
def health():
    """API health check"""
    try:
        # Check database
        db_status = False
        try:
            conn = get_connection()
            if conn:
                cursor = conn.cursor()
                cursor.execute("SELECT 1")
                cursor.fetchall()
                cursor.close()
                conn.close()
                db_status = True
        except:
            db_status = False
        
        # Check Elasticsearch (optional)
        es_status = False
        try:
            response = requests.get('http://localhost:9200', timeout=2)
            es_status = response.status_code == 200
        except:
            es_status = False
        
        return jsonify({
            'status': 'online',
            'timestamp': datetime.now().isoformat(),
            'services': {
                'database': 'online' if db_status else 'offline',
                'elasticsearch': 'online' if es_status else 'offline',
                'flask': 'online'
            }
        })
    except Exception as e:
        return jsonify({
            'status': 'error',
            'error': str(e),
            'timestamp': datetime.now().isoformat()
        }), 500

@app.route('/api/db/stats')
def db_stats():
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
        
        # Get threat level distribution
        cursor.execute("""
            SELECT threat_level, COUNT(*) as count 
            FROM forum_posts 
            GROUP BY threat_level 
            ORDER BY count DESC
        """)
        threat_levels = cursor.fetchall()
        
        # Get recent threats
        cursor.execute("""
            SELECT id, author, LEFT(post_content, 100) as preview, 
                   threat_level, threat_score, created_at
            FROM forum_posts 
            ORDER BY created_at DESC 
            LIMIT 10
        """)
        recent_posts = cursor.fetchall()
        
        cursor.close()
        conn.close()
        
        return jsonify({
            'forum_posts': post_count,
            'malware_logs': malware_count,
            'threat_levels': threat_levels,
            'recent_posts': recent_posts,
            'timestamp': datetime.now().isoformat()
        })
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/test/insert', methods=['POST'])
def test_insert():
    """Test database insert"""
    try:
        from db_config import get_connection
        import hashlib
        
        data = request.get_json()
        content = data.get('content', 'Test content')
        author = data.get('author', 'TestUser')
        
        conn = get_connection()
        if not conn:
            return jsonify({"error": "Database connection failed"}), 500
        
        cursor = conn.cursor()
        
        # Generate hash
        post_hash = hashlib.sha256(f"{author}{content}".encode()).hexdigest()
        
        cursor.execute("""
            INSERT INTO forum_posts 
            (source_id, post_content, author, post_hash, post_url)
            VALUES (%s, %s, %s, %s, %s)
        """, (1, content, author, post_hash, 'http://test.onion'))
        
        post_id = cursor.lastrowid
        conn.commit()
        
        cursor.close()
        conn.close()
        
        return jsonify({
            "status": "inserted",
            "id": post_id,
            "hash": post_hash,
            "timestamp": datetime.now().isoformat()
        }), 201
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/malware/analyze', methods=['POST'])
def analyze_malware():
    """Analyze text for malware"""
    try:
        data = request.get_json()
        text = data.get('text', '')
        
        if not text:
            return jsonify({"error": "No text provided"}), 400
        
        # Import malware detection
        try:
            from malware_detection import analyze_text_for_malware
            result = analyze_text_for_malware(text)
            
            # Log to database if suspicious
            if result.get('is_suspicious'):
                conn = get_connection()
                if conn:
                    cursor = conn.cursor()
                    cursor.execute("""
                        INSERT INTO malware_logs 
                        (source, malware_name, description, severity)
                        VALUES (%s, %s, %s, %s)
                    """, (
                        'web_interface',
                        'Detected from text analysis',
                        f"Malware analysis: {result.get('reasons', [])}",
                        'medium'
                    ))
                    conn.commit()
                    cursor.close()
                    conn.close()
            
            return jsonify({
                "analysis": result,
                "timestamp": datetime.now().isoformat()
            })
            
        except ImportError:
            return jsonify({
                "warning": "Malware detection module not available",
                "text_length": len(text),
                "timestamp": datetime.now().isoformat()
            })
            
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/dashboard')
def dashboard():
    """Dashboard page"""
    return render_template('dashboard.html')

@app.route('/database')
def database_view():
    """Database view page"""
    return render_template('database.html')

@app.route('/analysis')
def analysis():
    """Analysis page"""
    return render_template('analysis.html')

@app.route('/api/system/info')
def system_info():
    """Get system information"""
    import platform
    import socket
    
    return jsonify({
        'system': {
            'hostname': socket.gethostname(),
            'platform': platform.platform(),
            'python_version': platform.python_version(),
            'processor': platform.processor()
        },
        'project': {
            'name': 'DarkWeb Threat Intelligence',
            'version': '1.0.0',
            'database': 'MariaDB'
        },
        'timestamp': datetime.now().isoformat()
    })

if __name__ == '__main__':
    print("=" * 60)
    print("DarkWeb Threat Intelligence Platform")
    print("=" * 60)
    print("Starting server on http://localhost:5000")
    print("")
    print("Endpoints:")
    print("  /                    - Main dashboard")
    print("  /api/health          - System health")
    print("  /api/db/stats        - Database statistics")
    print("  /api/test/insert     - Test database insert (POST)")
    print("  /api/malware/analyze - Analyze text for malware (POST)")
    print("  /api/system/info     - System information")
    print("  /dashboard           - Dashboard")
    print("  /database            - Database view")
    print("  /analysis            - Analysis tools")
    print("=" * 60)
    
    app.run(host='0.0.0.0', port=5000, debug=True, use_reloader=False)
