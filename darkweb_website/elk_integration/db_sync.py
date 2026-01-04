"""
Database to ELK Synchronization
Syncs existing database records to ELK
"""
import mysql.connector
from datetime import datetime, timedelta
import time
import logging
from typing import Dict, List, Optional
import json

# Import ELK integration
from elk_integration.send_to_elk import (
    get_elk_client, 
    send_to_elk, 
    send_forum_post,
    send_malware_detection
)
from malware_detection import get_analyzer

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('/var/log/darkweb/db_sync.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class DatabaseSync:
    """Synchronizes database records to ELK"""
    
    def __init__(self, db_config: Dict = None):
        self.db_config = db_config or {
            "host": "127.0.0.1",
            "user": "crawler",
            "password": "kali",
            "database": "darkweb_monitor",
            "charset": "utf8mb4"
        }
        
        self.analyzer = get_analyzer()
        self.elk_client = get_elk_client()
        
        # Sync statistics
        self.stats = {
            'forum_posts_synced': 0,
            'malware_logs_synced': 0,
            'errors': 0,
            'last_sync': None
        }
    
    def get_connection(self):
        """Get database connection"""
        return mysql.connector.connect(**self.db_config)
    
    def sync_forum_posts(self, days_back: int = 7, batch_size: int = 100) -> Dict:
        """
        Sync forum posts from database to ELK
        
        Args:
            days_back: How many days back to sync
            batch_size: Number of records per batch
        
        Returns:
            Dict: Sync statistics
        """
        logger.info(f"Starting forum posts sync (last {days_back} days)")
        
        try:
            conn = self.get_connection()
            cursor = conn.cursor(dictionary=True)
            
            # Calculate date threshold
            cutoff_date = datetime.now() - timedelta(days=days_back)
            
            # Get total count
            cursor.execute("""
                SELECT COUNT(*) as total 
                FROM forum_posts 
                WHERE post_date >= %s
            """, (cutoff_date,))
            total_count = cursor.fetchone()['total']
            
            logger.info(f"Found {total_count} forum posts to sync")
            
            # Sync in batches
            offset = 0
            batch_stats = {'synced': 0, 'failed': 0}
            
            while offset < total_count:
                # Fetch batch
                cursor.execute("""
                    SELECT * FROM forum_posts 
                    WHERE post_date >= %s
                    ORDER BY post_date DESC
                    LIMIT %s OFFSET %s
                """, (cutoff_date, batch_size, offset))
                
                batch = cursor.fetchall()
                if not batch:
                    break
                
                # Process each post
                for post in batch:
                    try:
                        # Prepare post data
                        post_data = {
                            'forum': 'database_sync',
                            'author': post['author'],
                            'content': post['post_content'],
                            'url': post.get('post_url', ''),
                            'date': post['post_date'].isoformat() if hasattr(post['post_date'], 'isoformat') else str(post['post_date']),
                            'post_id': post['id'],
                            'source_id': post['source_id'],
                            'post_hash': post['post_hash']
                        }
                        
                        # Send to ELK
                        send_forum_post(post_data)
                        
                        # Analyze for malware and send results
                        analysis = self.analyzer.analyze_text(
                            post['post_content'],
                            metadata=post_data
                        )
                        
                        if analysis['is_suspicious']:
                            # Already sent by analyzer, just count
                            pass
                        
                        batch_stats['synced'] += 1
                        
                    except Exception as e:
                        logger.error(f"Error syncing post ID {post.get('id')}: {str(e)}")
                        batch_stats['failed'] += 1
                        continue
                
                # Update offset and log progress
                offset += batch_size
                progress = min(100, (offset / total_count) * 100) if total_count > 0 else 100
                logger.info(f"Progress: {progress:.1f}% ({offset}/{total_count})")
                
                # Small delay to not overload ELK
                time.sleep(0.1)
            
            cursor.close()
            conn.close()
            
            # Update statistics
            self.stats['forum_posts_synced'] += batch_stats['synced']
            self.stats['errors'] += batch_stats['failed']
            self.stats['last_sync'] = datetime.now().isoformat()
            
            logger.info(f"Forum posts sync completed: {batch_stats['synced']} synced, {batch_stats['failed']} failed")
            return batch_stats
            
        except Exception as e:
            logger.error(f"Error in forum posts sync: {str(e)}")
            return {'synced': 0, 'failed': 0, 'error': str(e)}
    
    def sync_malware_logs(self, days_back: int = 30, batch_size: int = 50) -> Dict:
        """
        Sync malware logs from database to ELK
        
        Args:
            days_back: How many days back to sync
            batch_size: Number of records per batch
        
        Returns:
            Dict: Sync statistics
        """
        logger.info(f"Starting malware logs sync (last {days_back} days)")
        
        try:
            conn = self.get_connection()
            cursor = conn.cursor(dictionary=True)
            
            # Calculate date threshold
            cutoff_date = datetime.now() - timedelta(days=days_back)
            
            # Get total count
            cursor.execute("""
                SELECT COUNT(*) as total 
                FROM malware_logs 
                WHERE detected_at >= %s
            """, (cutoff_date,))
            total_count = cursor.fetchone()['total']
            
            logger.info(f"Found {total_count} malware logs to sync")
            
            # Sync in batches
            offset = 0
            batch_stats = {'synced': 0, 'failed': 0}
            
            while offset < total_count:
                # Fetch batch
                cursor.execute("""
                    SELECT * FROM malware_logs 
                    WHERE detected_at >= %s
                    ORDER BY detected_at DESC
                    LIMIT %s OFFSET %s
                """, (cutoff_date, batch_size, offset))
                
                batch = cursor.fetchall()
                if not batch:
                    break
                
                # Process each log
                for log in batch:
                    try:
                        # Prepare threat data
                        threat_data = {
                            'threat_type': 'malware_detection',
                            'source': log['source'],
                            'actor': 'system',
                            'confidence_score': 75,  # Default for historical logs
                            'description': f"Historical malware detection: {log['malware_name']}",
                            'malware_name': log['malware_name'],
                            'log_description': log['description'],
                            'detected_at': log['detected_at'].isoformat() if hasattr(log['detected_at'], 'isoformat') else str(log['detected_at']),
                            'log_id': log['id']
                        }
                        
                        # Send to ELK
                        send_to_elk(threat_data, immediate=True)
                        batch_stats['synced'] += 1
                        
                    except Exception as e:
                        logger.error(f"Error syncing malware log ID {log.get('id')}: {str(e)}")
                        batch_stats['failed'] += 1
                        continue
                
                # Update offset and log progress
                offset += batch_size
                progress = min(100, (offset / total_count) * 100) if total_count > 0 else 100
                logger.info(f"Progress: {progress:.1f}% ({offset}/{total_count})")
                
                # Small delay
                time.sleep(0.1)
            
            cursor.close()
            conn.close()
            
            # Update statistics
            self.stats['malware_logs_synced'] += batch_stats['synced']
            self.stats['errors'] += batch_stats['failed']
            self.stats['last_sync'] = datetime.now().isoformat()
            
            logger.info(f"Malware logs sync completed: {batch_stats['synced']} synced, {batch_stats['failed']} failed")
            return batch_stats
            
        except Exception as e:
            logger.error(f"Error in malware logs sync: {str(e)}")
            return {'synced': 0, 'failed': 0, 'error': str(e)}
    
    def incremental_sync(self, interval_minutes: int = 5):
        """
        Continuous incremental sync of new records
        
        Args:
            interval_minutes: Sync interval in minutes
        """
        logger.info(f"Starting incremental sync (every {interval_minutes} minutes)")
        
        last_forum_sync = datetime.now()
        last_malware_sync = datetime.now()
        
        try:
            while True:
                current_time = datetime.now()
                
                # Sync new forum posts
                if (current_time - last_forum_sync).total_seconds() >= interval_minutes * 60:
                    logger.info("Checking for new forum posts...")
                    
                    conn = self.get_connection()
                    cursor = conn.cursor(dictionary=True)
                    
                    # Get posts since last sync
                    cursor.execute("""
                        SELECT * FROM forum_posts 
                        WHERE post_date > %s
                        ORDER BY post_date ASC
                    """, (last_forum_sync,))
                    
                    new_posts = cursor.fetchall()
                    
                    if new_posts:
                        logger.info(f"Found {len(new_posts)} new forum posts")
                        
                        for post in new_posts:
                            try:
                                post_data = {
                                    'forum': 'incremental_sync',
                                    'author': post['author'],
                                    'content': post['post_content'],
                                    'url': post.get('post_url', ''),
                                    'date': post['post_date'].isoformat(),
                                    'post_id': post['id']
                                }
                                
                                send_forum_post(post_data)
                                self.stats['forum_posts_synced'] += 1
                                
                            except Exception as e:
                                logger.error(f"Error syncing new post: {str(e)}")
                                self.stats['errors'] += 1
                    
                    cursor.close()
                    conn.close()
                    last_forum_sync = current_time
                
                # Sync new malware logs
                if (current_time - last_malware_sync).total_seconds() >= interval_minutes * 60:
                    logger.info("Checking for new malware logs...")
                    
                    conn = self.get_connection()
                    cursor = conn.cursor(dictionary=True)
                    
                    # Get logs since last sync
                    cursor.execute("""
                        SELECT * FROM malware_logs 
                        WHERE detected_at > %s
                        ORDER BY detected_at ASC
                    """, (last_malware_sync,))
                    
                    new_logs = cursor.fetchall()
                    
                    if new_logs:
                        logger.info(f"Found {len(new_logs)} new malware logs")
                        
                        for log in new_logs:
                            try:
                                threat_data = {
                                    'threat_type': 'malware_detection',
                                    'source': log['source'],
                                    'confidence_score': 75,
                                    'description': f"New malware detection: {log['malware_name']}",
                                    'malware_name': log['malware_name'],
                                    'detected_at': log['detected_at'].isoformat()
                                }
                                
                                send_to_elk(threat_data, immediate=True)
                                self.stats['malware_logs_synced'] += 1
                                
                            except Exception as e:
                                logger.error(f"Error syncing new log: {str(e)}")
                                self.stats['errors'] += 1
                    
                    cursor.close()
                    conn.close()
                    last_malware_sync = current_time
                
                # Send sync stats to ELK periodically
                if current_time.minute % 15 == 0:  # Every 15 minutes
                    self._send_sync_stats()
                
                # Wait before next check
                time.sleep(60)  # Check every minute
                
        except KeyboardInterrupt:
            logger.info("Incremental sync stopped by user")
        except Exception as e:
            logger.error(f"Error in incremental sync: {str(e)}")
    
    def _send_sync_stats(self):
        """Send synchronization statistics to ELK"""
        try:
            stats_data = {
                'threat_type': 'db_sync_stats',
                'source': 'database_sync',
                'description': 'Database synchronization statistics',
                'stats': self.stats.copy(),
                'timestamp': datetime.now().isoformat()
            }
            
            send_to_elk(stats_data, immediate=True)
            logger.debug("Sent sync statistics to ELK")
            
        except Exception as e:
            logger.error(f"Error sending sync stats: {str(e)}")
    
    def get_sync_status(self) -> Dict:
        """Get current sync status"""
        return {
            'stats': self.stats,
            'elk_health': self.elk_client.health_check() if self.elk_client else False,
            'timestamp': datetime.now().isoformat()
        }

def main():
    """Main function for CLI usage"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Database to ELK Synchronization')
    parser.add_argument('--mode', choices=['full', 'incremental', 'forum-only', 'malware-only'],
                       default='full', help='Sync mode')
    parser.add_argument('--days', type=int, default=7, help='Days to sync back')
    parser.add_argument('--interval', type=int, default=5, help='Interval for incremental sync (minutes)')
    
    args = parser.parse_args()
    
    sync = DatabaseSync()
    
    logger.info(f"Starting sync in {args.mode} mode")
    
    if args.mode in ['full', 'forum-only']:
        sync.sync_forum_posts(days_back=args.days)
    
    if args.mode in ['full', 'malware-only']:
        sync.sync_malware_logs(days_back=args.days)
    
    if args.mode == 'incremental':
        sync.incremental_sync(interval_minutes=args.interval)
    
    # Print final status
    status = sync.get_sync_status()
    logger.info("Sync completed. Final status:")
    logger.info(json.dumps(status, indent=2))

if __name__ == "__main__":
    main()
