#!/bin/bash
# Import Kibana dashboards and visualizations

echo "Importing Kibana dashboards..."

KIBANA_URL="http://localhost:5601"
DASHBOARDS_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/dashboards"

# Wait for Kibana to be ready
echo "Waiting for Kibana to be ready..."
for i in {1..30}; do
    if curl -s "$KIBANA_URL/api/status" | grep -q '"status":"green"'; then
        echo "Kibana is ready!"
        break
    fi
    if [ $i -eq 30 ]; then
        echo "Kibana not ready after 30 seconds. Exiting."
        exit 1
    fi
    echo -n "."
    sleep 1
done

# Import dashboards
for file in "$DASHBOARDS_DIR"/*.ndjson; do
    if [ -f "$file" ]; then
        echo "Importing $(basename "$file")..."
        response=$(curl -s -X POST "$KIBANA_URL/api/saved_objects/_import" \
            -H "kbn-xsrf: true" \
            --form file=@"$file")
        
        if echo "$response" | grep -q '"successCount":[1-9]'; then
            echo "✓ Successfully imported $(basename "$file")"
        else
            echo "✗ Failed to import $(basename "$file")"
            echo "Response: $response"
        fi
    fi
done

echo "Dashboard import complete!"
echo "Access Kibana at: $KIBANA_URL"
echo "Default dashboards:"
echo "  - DarkWeb Threat Intelligence Dashboard"
echo "  - Critical Threats Alert Dashboard"
