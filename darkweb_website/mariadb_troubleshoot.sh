#!/bin/bash
echo "MariaDB Troubleshooting Script for Kali Linux"
echo "============================================"

# Check disk space
echo "1. Disk Space:"
df -h / /var /var/lib

# Check MariaDB status
echo -e "\n2. MariaDB Service:"
if systemctl is-active --quiet mariadb; then
    echo "✅ MariaDB is running"
else
    echo "❌ MariaDB is not running"
    echo "Attempting to start..."
    sudo systemctl start mariadb
    sleep 2
    systemctl is-active --quiet mariadb && echo "✅ Started successfully" || echo "❌ Failed to start"
fi

# Check if mariadb command works
echo -e "\n3. MariaDB Client:"
if command -v mariadb >/dev/null 2>&1; then
    echo "✅ mariadb command found"
else
    echo "❌ mariadb command not found"
    echo "Installing mariadb-client..."
    sudo apt-get install -y mariadb-client
fi

# Test connection as root (Kali default: no password)
echo -e "\n4. Testing MariaDB Connection:"
sudo mariadb -u root -e "SELECT 1;" 2>/dev/null
if [ $? -eq 0 ]; then
    echo "✅ Can connect as root (no password)"
    
    # Check if our database exists
    echo -e "\n5. Checking Database:"
    sudo mariadb -u root -e "SHOW DATABASES;" | grep -q darkweb_monitor
    if [ $? -eq 0 ]; then
        echo "✅ darkweb_monitor database exists"
        sudo mariadb -u root darkweb_monitor -e "SHOW TABLES;"
    else
        echo "❌ darkweb_monitor database missing"
        echo "Creating database..."
        sudo mariadb -u root << 'SQL'
CREATE DATABASE IF NOT EXISTS darkweb_monitor;
USE darkweb_monitor;
CREATE USER IF NOT EXISTS 'crawler'@'localhost' IDENTIFIED BY 'kali';
GRANT ALL ON darkweb_monitor.* TO 'crawler'@'localhost';
FLUSH PRIVILEGES;
SQL
    fi
else
    echo "❌ Cannot connect as root"
    echo "Trying to reset root password..."
    sudo systemctl stop mariadb
    sudo mysqld_safe --skip-grant-tables &
    sleep 3
    sudo mariadb -u root mysql << 'SQL'
UPDATE user SET password=PASSWORD('') WHERE User='root';
FLUSH PRIVILEGES;
EXIT;
SQL
    sudo pkill mysqld
    sudo systemctl start mariadb
fi

# Test Python connection
echo -e "\n6. Testing Python Connection:"
python3 -c "
import mysql.connector
try:
    # Try root (no password)
    conn = mysql.connector.connect(
        host='localhost',
        user='root',
        password='',
        database='mysql'
    )
    print('✅ Python can connect as root')
    
    # Try crawler user
    try:
        conn2 = mysql.connector.connect(
            host='localhost',
            user='crawler',
            password='kali',
            database='darkweb_monitor'
        )
        print('✅ Python can connect as crawler')
        conn2.close()
    except:
        print('⚠ Python cannot connect as crawler')
    
    conn.close()
except Exception as e:
    print(f'❌ Python connection failed: {e}')
"

echo -e "\n============================================"
echo "Troubleshooting complete!"
