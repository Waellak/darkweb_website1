#!/bin/bash
# Setup alerting system for darkweb monitoring

echo "Setting up DarkWeb Monitoring Alerts..."

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ALERTS_DIR="$SCRIPT_DIR/alerts"

# Check if Elasticsearch is running
if ! curl -s http://localhost:9200 > /dev/null; then
    echo "ERROR: Elasticsearch is not running"
    exit 1
fi

# Check if Kibana is running
if ! curl -s http://localhost:5601 > /dev/null; then
    echo "ERROR: Kibana is not running"
    exit 1
fi

# Create necessary directories
mkdir -p "$ALERTS_DIR"
mkdir -p /var/log/darkweb/alerts

# Setup alerting infrastructure
echo "Setting up alerting infrastructure..."
python3 "$SCRIPT_DIR/manage_alerts.py" --setup

# Ask for Slack webhook
read -p "Do you want to setup Slack alerts? (y/n): " setup_slack
if [[ $setup_slack == "y" || $setup_slack == "Y" ]]; then
    python3 "$SCRIPT_DIR/manage_alerts.py" --create-slack
fi

# Import default alerts
if [ -f "$ALERTS_DIR/darkweb-alerts.json" ]; then
    echo "Importing default alerts..."
    python3 "$SCRIPT_DIR/manage_alerts.py" --import-file "$ALERTS_DIR/darkweb-alerts.json"
else
    echo "Warning: Alert configuration file not found at $ALERTS_DIR/darkweb-alerts.json"
    echo "Creating sample alert configuration..."
    
    cat > "$ALERTS_DIR/darkweb-alerts.json" << 'EOF'
{
  "alerts": [
    {
      "name": "Test Critical Alert",
      "tags": ["test", "darkweb"],
      "consumer": "alerts",
      "enabled": false,
      "throttle": null,
      "schedule": {
        "interval": "5m"
      },
      "params": {
        "searchType": "searchSource",
        "searchSource": {
          "index": "darkweb-threats-*",
          "query": {
            "query_string": {
              "query": "threat.type:test",
              "analyze_wildcard": true
            }
          },
          "filter": []
        },
        "timeWindowSize": 5,
        "timeWindowUnit": "m",
        "thresholdComparator": ">",
        "threshold": [0]
      },
      "actions": [
        {
          "group": "default",
          "id": "slack-webhook",
          "params": {
            "message": "🧪 TEST ALERT\n\nThis is a test alert from DarkWeb Monitoring system.\n\nIf you see this, alerting is working correctly!"
          }
        }
      ]
    }
  ]
}
EOF
    
    echo "Sample alert configuration created. Please edit $ALERTS_DIR/darkweb-alerts.json with your actual alert rules."
fi

# Create alert monitoring service
echo "Creating alert monitoring service..."
sudo tee /etc/systemd/system/darkweb-alert-monitor.service > /dev/null << EOF
[Unit]
Description=DarkWeb Alert Monitor
After=network.target
Wants=elasticsearch.service

[Service]
Type=simple
User=$USER
WorkingDirectory=$SCRIPT_DIR
ExecStart=/usr/bin/python3 $SCRIPT_DIR/manage_alerts.py --list
Restart=on-failure
RestartSec=10
StandardOutput=append:/var/log/darkweb/alert-monitor.log
StandardError=append:/var/log/darkweb/alert-monitor-error.log

[Install]
WantedBy=multi-user.target
EOF

sudo systemctl daemon-reload
sudo systemctl enable darkweb-alert-monitor.service
sudo systemctl start darkweb-alert-monitor.service

echo "Alerting system setup complete!"
echo ""
echo "Next steps:"
echo "1. Review and edit alert rules in: $ALERTS_DIR/darkweb-alerts.json"
echo "2. Import your final alerts: python3 $SCRIPT_DIR/manage_alerts.py --import-file $ALERTS_DIR/darkweb-alerts.json"
echo "3. Test alerts by creating test threats"
echo "4. Monitor alerts in Kibana: http://localhost:5601/app/management/insightsAndAlerting/triggersActions/alerts"
echo ""
echo "Alert logs:"
echo "  - Service logs: journalctl -u darkweb-alert-monitor -f"
echo "  - Alert execution: /var/log/darkweb/alert-monitor.log"
