#!/bin/bash
echo "=== Starting DarkWeb Monitor ==="

# Start ELK stack
cd elk
echo "1. Starting ELK stack..."
docker compose up -d
sleep 30

# Start Flask app
cd ..
echo "2. Starting website..."
echo "Website: http://localhost:5000"
echo "Kibana:  http://localhost:5601"
echo ""
echo "Press Ctrl+C to stop"
python3 app.py
