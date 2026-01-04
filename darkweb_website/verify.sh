#!/bin/bash
echo "DarkWeb Platform - Final Verification"
echo "===================================="

echo "1. MariaDB Status:"
if systemctl is-active --quiet mariadb; then
    echo "   ✅ Running"
else
    echo "   ❌ Not running"
fi

echo ""
echo "2. Database Content:"
python3 -c "
from db_config import get_connection
conn = get_connection()
if conn:
    cursor = conn.cursor()
    cursor.execute('SELECT COUNT(*) FROM forum_posts')
    posts = cursor.fetchone()[0]
    cursor.execute('SELECT COUNT(*) FROM malware_logs')
    malware = cursor.fetchone()[0]
    cursor.execute('SELECT threat_level, COUNT(*) FROM forum_posts GROUP BY threat_level ORDER BY COUNT(*) DESC')
    threats = cursor.fetchall()
    
    print(f'   Forum posts: {posts}')
    print(f'   Malware logs: {malware}')
    print(f'   Threat levels:')
    for level, count in threats:
        print(f'     {level}: {count}')
    
    cursor.close()
    conn.close()
else:
    print('   ❌ Cannot connect to database')
"

echo ""
echo "3. Project Files:"
[ -f "app.py" ] && echo "   ✅ app.py" || echo "   ❌ app.py"
[ -f "api.py" ] && echo "   ✅ api.py" || echo "   ❌ api.py"
[ -f "db_config.py" ] && echo "   ✅ db_config.py" || echo "   ❌ db_config.py"
[ -f "malware_detection.py" ] && echo "   ✅ malware_detection.py" || echo "   ❌ malware_detection.py"
[ -f "dread_crawler.py" ] && echo "   ✅ dread_crawler.py" || echo "   ❌ dread_crawler.py"

echo ""
echo "4. Quick Test Endpoints:"
echo -n "   Test API: "
python3 -c "
import requests
try:
    resp = requests.get('http://localhost:5001/api/health', timeout=2)
    print('✅ Available' if resp.status_code == 200 else '❌ Unavailable')
except:
    print('❌ Not running')
"

echo -n "   Test Flask: "
python3 -c "
import requests
try:
    resp = requests.get('http://localhost:5000/api/health', timeout=2)
    print('✅ Available' if resp.status_code == 200 else '❌ Unavailable')
except:
    print('❌ Not running')
"

echo ""
echo "===================================="
echo "Verification complete!"
