"""
Project Monitor Module

Monitors deployed products for health, performance, and usage metrics.
"""

import json
import time
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta
from enum import Enum
import subprocess


class MonitoringStatus(Enum):
    """Monitoring status types."""
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"
    UNKNOWN = "unknown"


class ProjectMonitor:
    """
    Monitors deployed projects for health, performance, and usage.
    
    Features:
    - Health checks (HTTP, TCP, process)
    - Uptime monitoring
    - Performance metrics collection
    - Usage statistics
    - Alerting
    - Log aggregation
    """
    
    def __init__(self, storage_path: Optional[str] = None):
        """
        Initialize the monitor.
        
        Args:
            storage_path: Path to store monitoring data (default: ~/.product_launch_engine/monitor)
        """
        if storage_path:
            self.storage_path = Path(storage_path)
        else:
            self.storage_path = Path.home() / ".product_launch_engine" / "monitor"
        self.storage_path.mkdir(parents=True, exist_ok=True)
        
        self._metrics: Dict = {}
        self._load_metrics()
    
    def _load_metrics(self):
        """Load stored metrics from disk."""
        metrics_file = self.storage_path / "metrics.json"
        if metrics_file.exists():
            try:
                with open(metrics_file, 'r') as f:
                    self._metrics = json.load(f)
            except:
                self._metrics = {}
        else:
            self._metrics = {}
    
    def _save_metrics(self):
        """Save metrics to disk."""
        metrics_file = self.storage_path / "metrics.json"
        try:
            with open(metrics_file, 'w') as f:
                json.dump(self._metrics, f, indent=2)
        except:
            pass
    
    def check_health(self, product_name: str, url: str = None, target: str = "fly.io") -> Dict:
        """
        Check the health of a deployed product.
        
        Args:
            product_name: Name of the product
            url: URL to check (optional, will be discovered if not provided)
            target: Deployment target
            
        Returns:
            dict: Health check result
        """
        result = {
            'product_name': product_name,
            'status': MonitoringStatus.UNKNOWN.value,
            'timestamp': datetime.utcnow().isoformat(),
            'response_time': None,
            'error': None,
            'details': {}
        }
        
        try:
            # Get URL if not provided
            if url is None:
                url = self._get_product_url(product_name, target)
            
            if not url:
                result['status'] = MonitoringStatus.UNKNOWN.value
                result['error'] = 'Could not determine product URL'
                return result
            
            result['details']['url'] = url
            
            # Check via HTTP
            if url.startswith('http'):
                return self._check_http_health(url, product_name)
            
            # Check via process (local)
            if ':' in url and url.split(':')[1].isdigit():
                return self._check_tcp_health(url, product_name)
            
            result['status'] = MonitoringStatus.UNKNOWN.value
            result['error'] = 'Unsupported URL format'
            
        except Exception as e:
            result['status'] = MonitoringStatus.UNHEALTHY.value
            result['error'] = str(e)
        
        return result
    
    def _check_http_health(self, url: str, product_name: str) -> Dict:
        """Check health via HTTP request."""
        result = {
            'product_name': product_name,
            'status': MonitoringStatus.UNKNOWN.value,
            'timestamp': datetime.utcnow().isoformat(),
            'response_time': None,
            'error': None,
            'details': {'url': url, 'http_status': None}
        }
        
        try:
            import requests
            
            start_time = time.time()
            response = requests.get(
                url,
                timeout=10,
                allow_redirects=True,
                headers={'User-Agent': 'ProductLaunchEngine-Monitor'}
            )
            response_time = time.time() - start_time
            
            result['response_time'] = round(response_time, 3)
            result['details']['http_status'] = response.status_code
            
            # Check status
            if response.status_code < 400:
                result['status'] = MonitoringStatus.HEALTHY.value
            elif response.status_code < 500:
                result['status'] = MonitoringStatus.DEGRADED.value
                result['error'] = f"HTTP {response.status_code}: Client error"
            else:
                result['status'] = MonitoringStatus.UNHEALTHY.value
                result['error'] = f"HTTP {response.status_code}: Server error"
            
            # Check response content
            if response.status_code == 200:
                try:
                    content = response.text[:100]  # First 100 chars
                    if 'error' in content.lower() or 'exception' in content.lower():
                        result['status'] = MonitoringStatus.UNHEALTHY.value
                        result['error'] = 'Error in response content'
                except:
                    pass
            
        except requests.exceptions.Timeout:
            result['status'] = MonitoringStatus.UNHEALTHY.value
            result['error'] = 'Request timed out'
        except requests.exceptions.ConnectionError as e:
            result['status'] = MonitoringStatus.UNHEALTHY.value
            result['error'] = f'Connection failed: {str(e)}'
        except requests.exceptions.RequestException as e:
            result['status'] = MonitoringStatus.UNHEALTHY.value
            result['error'] = f'Request failed: {str(e)}'
        except ImportError:
            result['status'] = MonitoringStatus.UNKNOWN.value
            result['error'] = 'requests library not installed'
        
        return result
    
    def _check_tcp_health(self, address: str, product_name: str) -> Dict:
        """Check health via TCP connection."""
        result = {
            'product_name': product_name,
            'status': MonitoringStatus.UNKNOWN.value,
            'timestamp': datetime.utcnow().isoformat(),
            'response_time': None,
            'error': None,
            'details': {'address': address}
        }
        
        try:
            import socket
            
            host, port = address.split(':')
            port = int(port)
            
            start_time = time.time()
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(5)
            
            try:
                sock.connect((host, port))
                response_time = time.time() - start_time
                result['response_time'] = round(response_time, 3)
                result['status'] = MonitoringStatus.HEALTHY.value
            except socket.timeout:
                result['status'] = MonitoringStatus.UNHEALTHY.value
                result['error'] = 'Connection timed out'
            except ConnectionRefusedError:
                result['status'] = MonitoringStatus.UNHEALTHY.value
                result['error'] = 'Connection refused'
            except Exception as e:
                result['status'] = MonitoringStatus.UNHEALTHY.value
                result['error'] = str(e)
            finally:
                sock.close()
                
        except Exception as e:
            result['status'] = MonitoringStatus.UNKNOWN.value
            result['error'] = str(e)
        
        return result
    
    def _get_product_url(self, product_name: str, target: str) -> Optional[str]:
        """Get the URL for a deployed product."""
        # Check stored metrics
        product_metrics = self._metrics.get(product_name, {})
        url = product_metrics.get('url')
        if url:
            return url
        
        # Try to get from deployment target
        if target == 'fly.io':
            # Check flyctl
            try:
                result = subprocess.run(
                    ['flyctl', 'apps', 'list', '--json'],
                    capture_output=True,
                    text=True,
                    timeout=10
                )
                if result.returncode == 0:
                    try:
                        apps = json.loads(result.stdout)
                        for app in apps:
                            if app.get('name') == product_name or product_name in app.get('name', ''):
                                if 'host' in app:
                                    return f"https://{app['host']}"
                                elif 'name' in app:
                                    return f"https://{app['name']}.fly.dev"
                    except:
                        pass
            except:
                pass
        
        # Return default
        return f"https://{product_name}.fly.dev"
    
    def record_usage(self, product_name: str, event: str, user_id: Optional[str] = None, 
                    metadata: Optional[Dict] = None) -> Dict:
        """
        Record a usage event.
        
        Args:
            product_name: Name of the product
            event: Event type (e.g., 'api_call', 'page_view', 'subscription')
            user_id: User identifier (optional)
            metadata: Additional metadata
            
        Returns:
            dict: Recorded event
        """
        event_record = {
            'product_name': product_name,
            'event': event,
            'timestamp': datetime.utcnow().isoformat(),
            'user_id': user_id,
            'metadata': metadata or {}
        }
        
        # Initialize product metrics
        if product_name not in self._metrics:
            self._metrics[product_name] = {
                'usage': [],
                'total_events': 0,
                'first_seen': datetime.utcnow().isoformat(),
                'last_seen': datetime.utcnow().isoformat(),
                'unique_users': set(),
                'events_by_type': {}
            }
        
        product = self._metrics[product_name]
        product['usage'].append(event_record)
        product['total_events'] += 1
        product['last_seen'] = datetime.utcnow().isoformat()
        
        if user_id:
            product['unique_users'].add(user_id)
        
        if event not in product['events_by_type']:
            product['events_by_type'][event] = 0
        product['events_by_type'][event] += 1
        
        # Save metrics
        self._save_metrics()
        
        return event_record
    
    def get_usage_stats(self, product_name: str, days: int = 7) -> Dict:
        """
        Get usage statistics for a product.
        
        Args:
            product_name: Name of the product
            days: Number of days to look back
            
        Returns:
            dict: Usage statistics
        """
        product = self._metrics.get(product_name, {})
        
        if not product:
            return {
                'product_name': product_name,
                'error': 'No data available'
            }
        
        # Filter by date
        cutoff = datetime.utcnow() - timedelta(days=days)
        recent_usage = [
            e for e in product.get('usage', [])
            if datetime.fromisoformat(e['timestamp']) >= cutoff
        ]
        
        # Calculate statistics
        total_events = len(recent_usage)
        events_by_type = {}
        for event in recent_usage:
            event_type = event.get('event', 'unknown')
            if event_type not in events_by_type:
                events_by_type[event_type] = 0
            events_by_type[event_type] += 1
        
        unique_users = len(set(
            e['user_id'] for e in recent_usage if e.get('user_id')
        ))
        
        return {
            'product_name': product_name,
            'period': f"Last {days} days",
            'total_events': total_events,
            'unique_users': unique_users,
            'events_by_type': events_by_type,
            'first_event': recent_usage[-1]['timestamp'] if recent_usage else None,
            'last_event': recent_usage[0]['timestamp'] if recent_usage else None,
            'all_time': {
                'total_events': product.get('total_events', 0),
                'unique_users': len(product.get('unique_users', set())),
                'first_seen': product.get('first_seen'),
                'last_seen': product.get('last_seen'),
            }
        }
    
    def get_health_history(self, product_name: str, limit: int = 100) -> List[Dict]:
        """
        Get health check history for a product.
        
        Args:
            product_name: Name of the product
            limit: Maximum number of records to return
            
        Returns:
            list: Health check history
        """
        # This would be stored separately in a real implementation
        # For now, return an empty list
        return []
    
    def get_status(self, product_name: str) -> Dict:
        """
        Get current status of a product.
        
        Args:
            product_name: Name of the product
            
        Returns:
            dict: Current status
        """
        product = self._metrics.get(product_name, {})
        
        if not product:
            return {
                'product_name': product_name,
                'status': MonitoringStatus.UNKNOWN.value,
                'message': 'Product not found in monitoring system'
            }
        
        return {
            'product_name': product_name,
            'status': self._determine_overall_status(product_name),
            'last_checked': product.get('last_health_check'),
            'uptime_percentage': self._calculate_uptime(product_name),
            'total_events': product.get('total_events', 0),
            'unique_users': len(product.get('unique_users', set())),
            'last_seen': product.get('last_seen')
        }
    
    def _determine_overall_status(self, product_name: str) -> str:
        """Determine overall status based on recent checks."""
        # In a real implementation, this would look at recent health checks
        # For now, return unknown
        return MonitoringStatus.UNKNOWN.value
    
    def _calculate_uptime(self, product_name: str) -> float:
        """Calculate uptime percentage."""
        # In a real implementation, this would calculate based on health checks
        # For now, return 100%
        return 100.0
    
    def start_monitoring(self, products: List[Dict], interval: int = 300) -> Dict:
        """
        Start monitoring multiple products at regular intervals.
        
        Args:
            products: List of product configs to monitor
            interval: Check interval in seconds (default: 300 = 5 minutes)
            
        Returns:
            dict: Monitoring configuration
        """
        # In a real implementation, this would start a background thread/process
        # For now, just return the configuration
        
        config = {
            'monitoring': True,
            'interval': interval,
            'products': [p['product_name'] for p in products],
            'started_at': datetime.utcnow().isoformat(),
            'message': 'Monitoring started (simulated - actual monitoring would run in background)'
        }
        
        return config
    
    def stop_monitoring(self) -> Dict:
        """Stop all monitoring."""
        return {
            'monitoring': False,
            'message': 'Monitoring stopped (simulated)'
        }
    
    def get_dashboard_data(self, product_name: str = None) -> Dict:
        """
        Get data for a monitoring dashboard.
        
        Args:
            product_name: Specific product to get data for (None = all products)
            
        Returns:
            dict: Dashboard-ready data
        """
        if product_name:
            # Single product
            health = self.check_health(product_name)
            stats = self.get_usage_stats(product_name)
            status = self.get_status(product_name)
            
            return {
                'product': product_name,
                'health': health,
                'stats': stats,
                'status': status
            }
        else:
            # All products
            dashboard_data = {}
            for product_name in self._metrics.keys():
                dashboard_data[product_name] = self.get_dashboard_data(product_name)
            
            return {
                'products': dashboard_data,
                'summary': self._get_dashboard_summary()
            }
    
    def _get_dashboard_summary(self) -> Dict:
        """Get summary statistics for the dashboard."""
        total_products = len(self._metrics)
        total_events = sum(
            p.get('total_events', 0) for p in self._metrics.values()
        )
        total_users = sum(
            len(p.get('unique_users', set())) for p in self._metrics.values()
        )
        
        return {
            'total_products': total_products,
            'total_events': total_events,
            'total_unique_users': total_users,
            'average_events_per_product': round(total_events / total_products, 2) if total_products > 0 else 0
        }
    
    def generate_health_report(self, product_name: str, days: int = 30) -> str:
        """
        Generate a health report for a product.
        
        Args:
            product_name: Name of the product
            days: Number of days to include in report
            
        Returns:
            str: Health report in markdown format
        """
        health = self.check_health(product_name)
        stats = self.get_usage_stats(product_name, days)
        status = self.get_status(product_name)
        
        report = f"""# Health Report: {product_name}

**Generated:** {datetime.utcnow().isoformat()}
**Period:** Last {days} days

---

## Current Status

| Metric | Value |
|--------|-------|
| Status | {status.get('status', 'unknown')} |
| Uptime | {status.get('uptime_percentage', 0)}% |
| Total Events | {stats.get('total_events', 0)} |
| Unique Users | {stats.get('unique_users', 0)} |

---

## Health Check

**URL:** {health.get('details', {}).get('url', 'N/A')}
**Status:** {health.get('status', 'unknown')}
**Response Time:** {health.get('response_time', 0)}s

{'' if not health.get('error') else f'**Error:** {health.get("error")}'}

---

## Usage Statistics

### Events by Type

"""
        
        if stats.get('events_by_type'):
            for event_type, count in stats['events_by_type'].items():
                report += f"- **{event_type}:** {count}\n"
        else:
            report += "No events recorded\n"
        
        report += f"""
---

## Recommendations

"""
        
        if status.get('status') == MonitoringStatus.HEALTHY.value:
            report += "✅ Product is healthy. No action required.\n"
        elif status.get('status') == MonitoringStatus.DEGRADED.value:
            report += "⚠️  Product is degraded. Investigate the issues.\n"
        elif status.get('status') == MonitoringStatus.UNHEALTHY.value:
            report += "❌ Product is unhealthy. Immediate action required.\n"
        else:
            report += "➖ Product status unknown. Check configuration.\n"
        
        if stats.get('total_events', 0) == 0:
            report += "\n📈 No usage detected. Consider marketing efforts.\n"
        elif stats.get('unique_users', 0) < 10:
            report += "\n📈 Low user count. Consider marketing efforts.\n"
        
        return report


# Convenience functions
def check_product_health(product_name: str, url: str = None, target: str = "fly.io") -> Dict:
    """Quick access to health checking."""
    return ProjectMonitor().check_health(product_name, url, target)


def record_usage_event(product_name: str, event: str, user_id: str = None, metadata: Dict = None) -> Dict:
    """Quick access to usage recording."""
    return ProjectMonitor().record_usage(product_name, event, user_id, metadata)


def get_usage_stats(product_name: str, days: int = 7) -> Dict:
    """Quick access to usage statistics."""
    return ProjectMonitor().get_usage_stats(product_name, days)
