"""
Manage Elasticsearch alerts for darkweb monitoring
"""
import requests
import json
import base64
from typing import Dict, List, Optional
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class AlertManager:
    """Manage Elasticsearch alerts"""
    
    def __init__(self, elastic_url: str = "http://localhost:9200", 
                 kibana_url: str = "http://localhost:5601",
                 username: str = "elastic",
                 password: str = "changeme"):
        
        self.elastic_url = elastic_url
        self.kibana_url = kibana_url
        self.auth = (username, password)
        self.headers = {
            'Content-Type': 'application/json',
            'kbn-xsrf': 'true'
        }
    
    def create_alert(self, alert_config: Dict) -> bool:
        """Create a new alert"""
        try:
            url = f"{self.kibana_url}/api/alerting/rule"
            response = requests.post(
                url,
                json=alert_config,
                headers=self.headers,
                auth=self.auth,
                timeout=30
            )
            
            if response.status_code == 200:
                logger.info(f"Alert created: {alert_config.get('name')}")
                return True
            else:
                logger.error(f"Failed to create alert: {response.text}")
                return False
                
        except Exception as e:
            logger.error(f"Error creating alert: {str(e)}")
            return False
    
    def delete_alert(self, alert_id: str) -> bool:
        """Delete an alert"""
        try:
            url = f"{self.kibana_url}/api/alerting/rule/{alert_id}"
            response = requests.delete(
                url,
                headers=self.headers,
                auth=self.auth,
                timeout=30
            )
            
            if response.status_code == 204:
                logger.info(f"Alert deleted: {alert_id}")
                return True
            else:
                logger.error(f"Failed to delete alert: {response.text}")
                return False
                
        except Exception as e:
            logger.error(f"Error deleting alert: {str(e)}")
            return False
    
    def get_alerts(self) -> List[Dict]:
        """Get all alerts"""
        try:
            url = f"{self.kibana_url}/api/alerting/rules/_find"
            response = requests.get(
                url,
                headers=self.headers,
                auth=self.auth,
                timeout=30
            )
            
            if response.status_code == 200:
                return response.json().get('data', [])
            else:
                logger.error(f"Failed to get alerts: {response.text}")
                return []
                
        except Exception as e:
            logger.error(f"Error getting alerts: {str(e)}")
            return []
    
    def enable_alert(self, alert_id: str, enable: bool = True) -> bool:
        """Enable or disable an alert"""
        try:
            url = f"{self.kibana_url}/api/alerting/rule/{alert_id}/_enable"
            method = requests.post if enable else requests.post.replace('enable', 'disable')
            
            response = method(
                url,
                headers=self.headers,
                auth=self.auth,
                timeout=30
            )
            
            if response.status_code == 204:
                status = "enabled" if enable else "disabled"
                logger.info(f"Alert {status}: {alert_id}")
                return True
            else:
                logger.error(f"Failed to modify alert: {response.text}")
                return False
                
        except Exception as e:
            logger.error(f"Error modifying alert: {str(e)}")
            return False
    
    def get_alert_executions(self, alert_id: str, days: int = 1) -> List[Dict]:
        """Get alert execution history"""
        try:
            from_date = f"now-{days}d"
            url = f"{self.elastic_url}/.kibana_alerting_logs*/_search"
            
            query = {
                "query": {
                    "bool": {
                        "must": [
                            {"term": {"rule.id": alert_id}},
                            {"range": {"@timestamp": {"gte": from_date}}}
                        ]
                    }
                },
                "sort": [{"@timestamp": "desc"}],
                "size": 100
            }
            
            response = requests.post(
                url,
                json=query,
                auth=self.auth,
                timeout=30
            )
            
            if response.status_code == 200:
                hits = response.json().get('hits', {}).get('hits', [])
                return [hit['_source'] for hit in hits]
            else:
                logger.error(f"Failed to get executions: {response.text}")
                return []
                
        except Exception as e:
            logger.error(f"Error getting executions: {str(e)}")
            return []
    
    def test_alert(self, alert_config: Dict) -> Dict:
        """Test alert configuration"""
        try:
            url = f"{self.kibana_url}/api/alerting/rule/_test"
            response = requests.post(
                url,
                json=alert_config,
                headers=self.headers,
                auth=self.auth,
                timeout=30
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                logger.error(f"Alert test failed: {response.text}")
                return {}
                
        except Exception as e:
            logger.error(f"Error testing alert: {str(e)}")
            return {}
    
    def import_alerts_from_file(self, filepath: str) -> Dict:
        """Import alerts from JSON file"""
        try:
            with open(filepath, 'r') as f:
                alerts_config = json.load(f)
            
            results = {'created': 0, 'failed': 0, 'errors': []}
            
            # Import alerts
            for alert in alerts_config.get('alerts', []):
                success = self.create_alert(alert)
                if success:
                    results['created'] += 1
                else:
                    results['failed'] += 1
                    results['errors'].append(f"Failed to create: {alert.get('name')}")
            
            logger.info(f"Imported {results['created']} alerts, {results['failed']} failed")
            return results
            
        except Exception as e:
            logger.error(f"Error importing alerts: {str(e)}")
            return {'created': 0, 'failed': 0, 'errors': [str(e)]}
    
    def setup_alerting_infrastructure(self):
        """Setup initial alerting infrastructure"""
        try:
            # Check if alerting is enabled
            url = f"{self.kibana_url}/api/features"
            response = requests.get(url, auth=self.auth, timeout=30)
            
            if response.status_code == 200:
                features = response.json()
                if 'alerting' not in features or not features['alerting'].get('enabled'):
                    logger.warning("Alerting feature is not enabled in Kibana")
                    logger.warning("Enable it in: Management → Kibana → Advanced Settings")
            
            # Create default connector if not exists
            connectors = self.get_connectors()
            if not any(c['name'] == 'DarkWeb Slack' for c in connectors):
                self.create_slack_connector()
            
            logger.info("Alerting infrastructure check completed")
            
        except Exception as e:
            logger.error(f"Error setting up infrastructure: {str(e)}")
    
    def get_connectors(self) -> List[Dict]:
        """Get all alert connectors"""
        try:
            url = f"{self.kibana_url}/api/actions/connectors"
            response = requests.get(
                url,
                headers=self.headers,
                auth=self.auth,
                timeout=30
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                logger.error(f"Failed to get connectors: {response.text}")
                return []
                
        except Exception as e:
            logger.error(f"Error getting connectors: {str(e)}")
            return []
    
    def create_slack_connector(self, webhook_url: str = None) -> bool:
        """Create Slack webhook connector"""
        if not webhook_url:
            webhook_url = input("Enter Slack webhook URL: ").strip()
        
        connector = {
            "name": "DarkWeb Slack",
            "connector_type_id": ".slack",
            "config": {
                "webhookUrl": webhook_url
            }
        }
        
        try:
            url = f"{self.kibana_url}/api/actions/connector"
            response = requests.post(
                url,
                json=connector,
                headers=self.headers,
                auth=self.auth,
                timeout=30
            )
            
            if response.status_code == 200:
                logger.info("Slack connector created successfully")
                return True
            else:
                logger.error(f"Failed to create connector: {response.text}")
                return False
                
        except Exception as e:
            logger.error(f"Error creating connector: {str(e)}")
            return False

def main():
    """Command line interface for alert management"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Manage DarkWeb Monitoring Alerts')
    parser.add_argument('--import-file', help='Import alerts from JSON file')
    parser.add_argument('--list', action='store_true', help='List all alerts')
    parser.add_argument('--delete', help='Delete alert by ID')
    parser.add_argument('--enable', help='Enable alert by ID')
    parser.add_argument('--disable', help='Disable alert by ID')
    parser.add_argument('--executions', help='Get executions for alert ID')
    parser.add_argument('--setup', action='store_true', help='Setup alerting infrastructure')
    parser.add_argument('--create-slack', action='store_true', help='Create Slack connector')
    
    args = parser.parse_args()
    
    manager = AlertManager()
    
    if args.import_file:
        results = manager.import_alerts_from_file(args.import_file)
        print(f"Import results: {results}")
    
    elif args.list:
        alerts = manager.get_alerts()
        for alert in alerts:
            print(f"\nID: {alert['id']}")
            print(f"Name: {alert['name']}")
            print(f"Enabled: {alert['enabled']}")
            print(f"Tags: {', '.join(alert.get('tags', []))}")
    
    elif args.delete:
        success = manager.delete_alert(args.delete)
        print(f"Delete {'successful' if success else 'failed'}")
    
    elif args.enable:
        success = manager.enable_alert(args.enable, True)
        print(f"Enable {'successful' if success else 'failed'}")
    
    elif args.disable:
        success = manager.enable_alert(args.disable, False)
        print(f"Disable {'successful' if success else 'failed'}")
    
    elif args.executions:
        executions = manager.get_alert_executions(args.executions)
        for exec in executions[:5]:  # Show last 5
            print(f"\nTime: {exec.get('@timestamp')}")
            print(f"Status: {exec.get('event', {}).get('outcome')}")
            print(f"Message: {exec.get('message', '')}")
    
    elif args.setup:
        manager.setup_alerting_infrastructure()
    
    elif args.create_slack:
        manager.create_slack_connector()
    
    else:
        parser.print_help()

if __name__ == "__main__":
    main()
