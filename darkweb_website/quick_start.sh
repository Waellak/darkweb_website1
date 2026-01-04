#!/bin/bash
# Quick start script for DarkWeb ELK Integration

echo "Starting DarkWeb Threat Intelligence Platform..."

# Check if running as root
if [ "$EUID" -ne 0 ]; then 
    echo "Please run with sudo"
    exit 1
fi

# Start Tor
echo "Starting Tor..."
systemctl start tor

# Start ELK
cd elk
echo "Starting ELK stack..."
docker-compose up -d

# Wait for ELK
echo "Waiting for ELK to start..."
sleep 30

# Start Flask app
echo "Starting Flask application..."
cd ..
python3 app.py &

# Start database sync
echo "Starting database sync..."
python3 elk_integration/db_sync.py --mode incremental --interval 5 &

# Start crawler
echo "Starting crawler..."
python3 dread_crawler.py &

echo ""
echo "=========================================="
echo "Services started!"
echo "=========================================="
echo ""
echo "Access:"
echo "  Web Interface: http://localhost:5000"
echo "  Kibana: http://localhost:5601"
echo ""
echo "Press Ctrl+C to stop all services"
echo "=========================================="

# Wait for Ctrl+C
trap 'kill $(jobs -p)' EXIT
wait
