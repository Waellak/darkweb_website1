#!/bin/bash
echo "Starting DarkWeb Platform with MariaDB"
echo "======================================"

# Check MariaDB
echo "1. Checking MariaDB..."
if systemctl is-active --quiet mariadb; then
    echo "   ✅ MariaDB is running"
else
    echo "   ❌ Starting MariaDB..."
    sudo systemctl start mariadb
    sleep 2
fi

# Check if database is initialized
echo "2. Initializing database..."
python3 -c "
from db_config import init_database
init_database()
"

# Start ELK (optional)
echo "3. Starting ELK stack..."
if [ -d "elk" ] && command -v docker-compose >/dev/null; then
    cd elk && docker-compose up -d && cd ..
    echo "   ✅ ELK started"
    sleep 5
else
    echo "   ⚠ ELK not available (optional)"
fi

# Start API server
echo "4. Starting API server..."
python3 api.py &
API_PID=$!
echo "   API server PID: $API_PID"
sleep 3

# Start Flask app
echo "5. Starting Flask application..."
python3 app.py &
FLASK_PID=$!
echo "   Flask app PID: $FLASK_PID"
sleep 5

# Verify services
echo ""
echo "6. Verifying services..."
echo -n "   Flask app: "
curl -s http://localhost:5000/api/health >/dev/null && echo "✅ OK" || echo "❌ FAILED"

echo -n "   API server: "
curl -s http://localhost:5001/api/health >/dev/null && echo "✅ OK" || echo "❌ FAILED"

if [ -d "elk" ]; then
    echo -n "   Elasticsearch: "
    curl -s http://localhost:9200 >/dev/null && echo "✅ OK" || echo "❌ FAILED"
fi

echo ""
echo "========================================"
echo "DARKWEB PLATFORM STARTED SUCCESSFULLY!"
echo "========================================"
echo ""
echo "Access URLs:"
echo "  Web Interface: http://localhost:5000"
echo "  API Server:    http://localhost:5001"
if [ -d "elk" ]; then
    echo "  Kibana:        http://localhost:5601"
    echo "  Elasticsearch: http://localhost:9200"
fi
echo ""
echo "To stop everything:"
echo "  pkill -f 'python3 app.py'"
echo "  pkill -f 'python3 api.py'"
if [ -d "elk" ]; then
    echo "  cd elk && docker-compose down"
fi
echo ""
echo "Logs:"
echo "  Flask: tail -f nohup.out 2>/dev/null || echo 'Check terminal'"
echo "  API:   tail -f nohup.out 2>/dev/null || echo 'Check terminal'"
