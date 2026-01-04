#!/bin/bash
# Complete DarkWeb ELK Integration Deployment Script

echo "=========================================="
echo "DarkWeb Threat Intelligence Platform"
echo "Complete ELK Integration Deployment"
echo "=========================================="

# Configuration
PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LOG_DIR="/var/log/darkweb"
ELK_DIR="$PROJECT_DIR/elk"
TEMPLATES_DIR="$PROJECT_DIR/templates"
CONFIG_DIR="$PROJECT_DIR/config"

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Functions
print_success() { echo -e "${GREEN}[✓]${NC} $1"; }
print_warning() { echo -e "${YELLOW}[!]${NC} $1"; }
print_error() { echo -e "${RED}[✗]${NC} $1"; }
print_info() { echo -e "${NC}[i] $1"; }

# Check if running as root
if [ "$EUID" -ne 0 ]; then 
    print_warning "Please run as root or with sudo"
    exit 1
fi

# Create necessary directories
print_info "Creating directories..."
mkdir -p "$LOG_DIR"
mkdir -p "$PROJECT_DIR/elk_integration"
mkdir -p "$PROJECT_DIR/static"
mkdir -p "$PROJECT_DIR/config"
chmod 755 "$LOG_DIR"

# Install system dependencies
print_info "Installing system dependencies..."
apt-get update
apt-get install -y \
    python3 python3-pip python3-venv \
    docker.io docker-compose \
    mysql-server mysql-client \
    curl wget git \
    tor proxychains4

# Install Python dependencies
print_info "Installing Python dependencies..."
pip3 install -r "$PROJECT_DIR/requirements.txt" 2>/dev/null || {
    print_warning "requirements.txt not found, installing common dependencies..."
    pip3 install \
        flask \
        mysql-connector-python \
        requests \
        beautifulsoup4 \
        elasticsearch \
        python-dateutil \
        schedule
}

# Setup Tor service
print_info "Configuring Tor service..."
systemctl enable tor
systemctl start tor

# Setup MySQL database
print_info "Setting up MySQL database..."
mysql -u root << 'EOF'
CREATE DATABASE IF NOT EXISTS darkweb_monitor;
USE darkweb_monitor;

-- Forum posts table
CREATE TABLE IF NOT EXISTS forum_posts (
    id INT AUTO_INCREMENT PRIMARY KEY,
    source_id INT,
    post_content TEXT,
    author VARCHAR(255),
    post_date DATETIME,
    post_hash VARCHAR(64) UNIQUE,
    post_url VARCHAR(500),
    threat_level VARCHAR(20) DEFAULT 'info',
    threat_score INT DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_author (author),
    INDEX idx_date (post_date),
    INDEX idx_threat (threat_level)
);

-- Malware logs table
CREATE TABLE IF NOT EXISTS malware_logs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    source VARCHAR(255),
    malware_name VARCHAR(255),
    description TEXT,
    detected_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    severity VARCHAR(20) DEFAULT 'medium',
    iocs_json TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_source (source),
    INDEX idx_detected (detected_at),
    INDEX idx_severity (severity)
);

-- System logs table
CREATE TABLE IF NOT EXISTS system_logs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    component VARCHAR(50),
    log_level VARCHAR(20),
    message TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_component (component),
    INDEX idx_level (log_level),
    INDEX idx_created (created_at)
);

-- Create database user
CREATE USER IF NOT EXISTS 'crawler'@'localhost' IDENTIFIED BY 'kali';
GRANT ALL PRIVILEGES ON darkweb_monitor.* TO 'crawler'@'localhost';
GRANT ALL PRIVILEGES ON darkweb_monitor.* TO 'root'@'localhost';
FLUSH PRIVILEGES;

-- Insert sample data
INSERT IGNORE INTO forum_posts (source_id, post_content, author, post_date, post_hash) VALUES
(1, 'Sample forum post about cybersecurity', 'anon123', NOW(), 'samplehash1'),
(1, 'Malware discussion: ransomware techniques', 'hacker456', NOW(), 'samplehash2');

INSERT IGNORE INTO malware_logs (source, malware_name, description) VALUES
('DarkWeb Forum', 'Locky Ransomware', 'Discussion about Locky ransomware distribution'),
('DarkWeb Market', 'Emotet Trojan', 'Emotet Trojan being sold on dark web market');
EOF

print_success "Database setup complete"

# Setup ELK Stack
print_info "Setting up ELK Stack..."
cd "$ELK_DIR"

# Check if Docker is running
if ! systemctl is-active --quiet docker; then
    print_warning "Docker not running, starting..."
    systemctl start docker
    systemctl enable docker
fi

# Start ELK stack
print_info "Starting ELK containers..."
docker-compose down 2>/dev/null
docker-compose up -d

# Wait for ELK to start
print_info "Waiting for ELK to start (this may take 2-3 minutes)..."
sleep 60

for i in {1..30}; do
    if curl -s http://localhost:9200 > /dev/null; then
        print_success "Elasticsearch is running"
        break
    fi
    if [ $i -eq 30 ]; then
        print_error "Elasticsearch failed to start"
        exit 1
    fi
    echo -n "."
    sleep 5
done

for i in {1..30}; do
    if curl -s http://localhost:5601 > /dev/null; then
        print_success "Kibana is running"
        break
    fi
    if [ $i -eq 30 ]; then
        print_error "Kibana failed to start"
        exit 1
    fi
    echo -n "."
    sleep 5
done

# Import Kibana dashboards
print_info "Importing Kibana dashboards..."
sleep 30  # Give Kibana more time to initialize
if [ -f "$ELK_DIR/import_dashboards.sh" ]; then
    bash "$ELK_DIR/import_dashboards.sh"
else
    print_warning "Dashboard import script not found"
fi

# Setup systemd services
print_info "Setting up systemd services..."

# Flask app service
cat > /etc/systemd/system/darkweb-app.service << EOF
[Unit]
Description=DarkWeb Threat Intelligence Flask App
After=network.target mysql.service docker.service
Requires=mysql.service

[Service]
Type=simple
User=$SUDO_USER
WorkingDirectory=$PROJECT_DIR
Environment="PATH=$PROJECT_DIR/venv/bin:/usr/local/bin:/usr/bin:/bin"
ExecStart=/usr/bin/python3 $PROJECT_DIR/app.py
Restart=always
RestartSec=10
StandardOutput=append:$LOG_DIR/app.log
StandardError=append:$LOG_DIR/app-error.log

[Install]
WantedBy=multi-user.target
EOF

# Database sync service
cat > /etc/systemd/system/darkweb-db-sync.service << EOF
[Unit]
Description=DarkWeb Database to ELK Sync
After=network.target darkweb-app.service
Requires=darkweb-app.service

[Service]
Type=simple
User=$SUDO_USER
WorkingDirectory=$PROJECT_DIR
Environment="PATH=$PROJECT_DIR/venv/bin:/usr/local/bin:/usr/bin:/bin"
ExecStart=/usr/bin/python3 $PROJECT_DIR/elk_integration/db_sync.py --mode incremental --interval 10
Restart=always
RestartSec=30
StandardOutput=append:$LOG_DIR/db-sync.log
StandardError=append:$LOG_DIR/db-sync-error.log

[Install]
WantedBy=multi-user.target
EOF

# Crawler service
cat > /etc/systemd/system/darkweb-crawler.service << EOF
[Unit]
Description=DarkWeb Forum Crawler
After=network.target tor.service
Requires=tor.service

[Service]
Type=simple
User=$SUDO_USER
WorkingDirectory=$PROJECT_DIR
Environment="PATH=$PROJECT_DIR/venv/bin:/usr/local/bin:/usr/bin:/bin"
ExecStart=/usr/bin/python3 $PROJECT_DIR/dread_crawler.py
Restart=always
RestartSec=60
StandardOutput=append:$LOG_DIR/crawler.log
StandardError=append:$LOG_DIR/crawler-error.log

[Install]
WantedBy=multi-user.target
EOF

# Alert monitor service
cat > /etc/systemd/system/darkweb-alert-monitor.service << EOF
[Unit]
Description=DarkWeb Alert Monitor
After=network.target darkweb-app.service
Requires=darkweb-app.service

[Service]
Type=simple
User=$SUDO_USER
WorkingDirectory=$PROJECT_DIR
Environment="PATH=$PROJECT_DIR/venv/bin:/usr/local/bin:/usr/bin:/bin"
ExecStart=/usr/bin/python3 $PROJECT_DIR/elk/manage_alerts.py --list
Restart=always
RestartSec=30
StandardOutput=append:$LOG_DIR/alert-monitor.log
StandardError=append:$LOG_DIR/alert-monitor-error.log

[Install]
WantedBy=multi-user.target
EOF

# Reload systemd and enable services
systemctl daemon-reload

systemctl enable darkweb-app
systemctl enable darkweb-db-sync
systemctl enable darkweb-crawler
systemctl enable darkweb-alert-monitor

systemctl start darkweb-app
systemctl start darkweb-db-sync
systemctl start darkweb-crawler
systemctl start darkweb-alert-monitor

print_success "Systemd services configured and started"

# Setup log rotation
print_info "Setting up log rotation..."
cat > /etc/logrotate.d/darkweb << EOF
$LOG_DIR/*.log {
    daily
    rotate 7
    compress
    delaycompress
    missingok
    notifempty
    create 644 $SUDO_USER $SUDO_USER
    postrotate
        systemctl restart darkweb-app > /dev/null 2>&1 || true
    endscript
}
EOF

# Create Python virtual environment
print_info "Setting up Python virtual environment..."
python3 -m venv "$PROJECT_DIR/venv"
source "$PROJECT_DIR/venv/bin/activate"
pip install --upgrade pip
pip install -r requirements.txt 2>/dev/null || pip install \
    flask mysql-connector-python requests beautifulsoup4 \
    elasticsearch python-dateutil schedule

# Create configuration files
print_info "Creating configuration files..."

# Create requirements.txt if not exists
if [ ! -f "$PROJECT_DIR/requirements.txt" ]; then
    cat > "$PROJECT_DIR/requirements.txt" << 'EOF'
Flask==2.3.2
mysql-connector-python==8.1.0
requests==2.31.0
beautifulsoup4==4.12.2
elasticsearch==8.9.0
python-dateutil==2.8.2
schedule==1.2.0
python-dotenv==1.0.0
EOF
fi

# Create .env file
cat > "$PROJECT_DIR/.env" << EOF
# DarkWeb Threat Intelligence Configuration
DEBUG=False
SECRET_KEY=$(openssl rand -hex 32)
DATABASE_HOST=localhost
DATABASE_NAME=darkweb_monitor
DATABASE_USER=crawler
DATABASE_PASSWORD=kali
ELK_HOST=http://localhost:9200
LOGSTASH_HOST=http://localhost:5044
KIBANA_HOST=http://localhost:5601
TOR_PROXY=socks5h://127.0.0.1:9050
LOG_LEVEL=INFO
EOF

# Create initial database sync
print_info "Running initial database sync..."
cd "$PROJECT_DIR"
python3 elk_integration/db_sync.py --mode full --days 7

# Set permissions
print_info "Setting permissions..."
chown -R $SUDO_USER:$SUDO_USER "$PROJECT_DIR"
chmod -R 755 "$PROJECT_DIR"
chmod 644 "$PROJECT_DIR"/*.py "$PROJECT_DIR"/*.html 2>/dev/null || true

# Create startup script
cat > "$PROJECT_DIR/start_all.sh" << 'EOF'
#!/bin/bash
echo "Starting DarkWeb Threat Intelligence Platform..."

# Start ELK stack
cd elk
docker-compose up -d
echo "ELK stack started"

# Start systemd services
sudo systemctl start darkweb-app
sudo systemctl start darkweb-db-sync
sudo systemctl start darkweb-crawler
sudo systemctl start darkweb-alert-monitor

echo "All services started"
echo ""
echo "Access URLs:"
echo "  - Web Interface: http://localhost:5000"
echo "  - Kibana: http://localhost:5601"
echo "  - Elasticsearch: http://localhost:9200"
echo ""
echo "Check status: systemctl status darkweb-*"
EOF

chmod +x "$PROJECT_DIR/start_all.sh"

# Create stop script
cat > "$PROJECT_DIR/stop_all.sh" << 'EOF'
#!/bin/bash
echo "Stopping DarkWeb Threat Intelligence Platform..."

# Stop systemd services
sudo systemctl stop darkweb-app
sudo systemctl stop darkweb-db-sync
sudo systemctl stop darkweb-crawler
sudo systemctl stop darkweb-alert-monitor

# Stop ELK stack
cd elk
docker-compose down

echo "All services stopped"
EOF

chmod +x "$PROJECT_DIR/stop_all.sh"

# Create status script
cat > "$PROJECT_DIR/status.sh" << 'EOF'
#!/bin/bash
echo "=== DarkWeb Threat Intelligence Platform Status ==="
echo ""

echo "Systemd Services:"
echo "-----------------"
for service in darkweb-app darkweb-db-sync darkweb-crawler darkweb-alert-monitor; do
    status=$(systemctl is-active $service 2>/dev/null)
    if [ "$status" = "active" ]; then
        echo -e "  $service: \033[0;32mACTIVE\033[0m"
    else
        echo -e "  $service: \033[0;31mINACTIVE\033[0m"
    fi
done

echo ""
echo "ELK Stack:"
echo "----------"
if curl -s http://localhost:9200 > /dev/null; then
    echo -e "  Elasticsearch: \033[0;32mRUNNING\033[0m"
else
    echo -e "  Elasticsearch: \033[0;31mSTOPPED\033[0m"
fi

if curl -s http://localhost:5601 > /dev/null; then
    echo -e "  Kibana: \033[0;32mRUNNING\033[0m"
else
    echo -e "  Kibana: \033[0;31mSTOPPED\033[0m"
fi

echo ""
echo "Database:"
echo "---------"
if mysql -u crawler -pkali -e "SELECT 1" darkweb_monitor 2>/dev/null; then
    echo -e "  MySQL: \033[0;32mCONNECTED\033[0m"
else
    echo -e "  MySQL: \033[0;31mDISCONNECTED\033[0m"
fi

echo ""
echo "Log Files:"
echo "----------"
ls -la /var/log/darkweb/*.log 2>/dev/null | head -5

echo ""
echo "Quick Access:"
echo "-------------"
echo "  Web Interface: http://localhost:5000"
echo "  Kibana: http://localhost:5601"
echo "  Logs: tail -f /var/log/darkweb/*.log"
EOF

chmod +x "$PROJECT_DIR/status.sh"

# Final summary
echo ""
echo "=========================================="
echo "DEPLOYMENT COMPLETE!"
echo "=========================================="
echo ""
echo "Services installed and started:"
echo "  - Flask Web App (port 5000)"
echo "  - ELK Stack (Elasticsearch:9200, Kibana:5601)"
echo "  - MySQL Database"
echo "  - Tor Proxy"
echo "  - Database Sync Service"
echo "  - Crawler Service"
echo "  - Alert Monitor"
echo ""
echo "Access URLs:"
echo "  - Web Interface: http://localhost:5000"
echo "  - Kibana Dashboards: http://localhost:5601"
echo ""
echo "Management scripts:"
echo "  ./start_all.sh    - Start all services"
echo "  ./stop_all.sh     - Stop all services"
echo "  ./status.sh       - Check service status"
echo ""
echo "Log files: /var/log/darkweb/"
echo ""
echo "Next steps:"
echo "  1. Access the web interface at http://localhost:5000"
echo "  2. Check Kibana dashboards at http://localhost:5601"
echo "  3. Configure alerts in the web interface"
echo "  4. Monitor logs: tail -f /var/log/darkweb/*.log"
echo ""
echo "=========================================="
