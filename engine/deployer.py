"""
Project Deployer Module

Deploys packaged projects to various platforms (Fly.io, Railway, etc.)
"""

import os
import subprocess
import time
from pathlib import Path
from typing import Dict, Optional, Tuple


class ProjectDeployer:
    """
    Deploys projects to various hosting platforms.
    
    Supports:
    - Fly.io deployment
    - Railway deployment
    - Render deployment
    - Generic deployment via SSH
    """
    
    def __init__(self):
        pass
    
    def deploy(self, package_path: str, config: Dict) -> Dict:
        """
        Deploy a packaged project.
        
        Args:
            package_path: Path to the packaged artifact or Docker image tag
            config: Deployment configuration
            
        Returns:
            dict: Deployment result with status, URL, and details
        """
        target = config.get('target', 'fly.io')
        product_name = config.get('product_name', 'product')
        
        if target == 'fly.io':
            return self._deploy_flyio(package_path, config)
        elif target == 'railway':
            return self._deploy_railway(package_path, config)
        elif target == 'render':
            return self._deploy_render(package_path, config)
        else:
            return self._deploy_generic(package_path, config)
    
    def _deploy_flyio(self, package_path: str, config: Dict) -> Dict:
        """Deploy to Fly.io."""
        product_name = config.get('product_name', 'product').lower().replace(' ', '-')
        project_path = Path(package_path).parent if Path(package_path).is_file() else Path(package_path)
        
        result = {
            'success': False,
            'target': 'fly.io',
            'product_name': product_name,
            'error': None,
            'url': None,
            'app_name': product_name,
            'status': 'pending'
        }
        
        try:
            # Check if flyctl is installed
            flyctl_check = subprocess.run(['flyctl', '--version'], capture_output=True, text=True)
            if flyctl_check.returncode != 0:
                raise Exception("flyctl is not installed. Install from https://fly.io/docs/hands-on/install-flyctl/")
            
            # Check if user is logged in
            auth_check = subprocess.run(['flyctl', 'auth', 'whoami'], capture_output=True, text=True)
            if auth_check.returncode != 0:
                raise Exception("Not logged in to Fly.io. Run: flyctl auth login")
            
            # Check if app exists
            app_check = subprocess.run(
                ['flyctl', 'apps', 'list', '--json'],
                capture_output=True,
                text=True
            )
            
            app_exists = False
            if app_check.returncode == 0:
                apps = app_check.stdout
                if product_name in apps:
                    app_exists = True
            
            # If app doesn't exist, create it
            if not app_exists:
                create_result = subprocess.run(
                    ['flyctl', 'apps', 'create', '--name', product_name],
                    cwd=project_path,
                    capture_output=True,
                    text=True,
                    timeout=120
                )
                
                if create_result.returncode != 0:
                    # Try to create without name (let fly.io generate one)
                    create_result = subprocess.run(
                        ['flyctl', 'apps', 'create'],
                        cwd=project_path,
                        capture_output=True,
                        text=True,
                        timeout=120
                    )
                    if create_result.returncode != 0:
                        raise Exception(f"Failed to create Fly.io app: {create_result.stderr}")
            
            # Deploy the app
            deploy_result = subprocess.run(
                ['flyctl', 'deploy', '--app', product_name],
                cwd=project_path,
                capture_output=True,
                text=True,
                timeout=600  # 10 minutes
            )
            
            if deploy_result.returncode != 0:
                raise Exception(f"Fly.io deployment failed: {deploy_result.stderr}")
            
            # Get the app URL
            # Wait a bit for the app to be assigned a URL
            time.sleep(5)
            
            url_result = subprocess.run(
                ['flyctl', 'apps', 'list', '--json'],
                capture_output=True,
                text=True
            )
            
            # Parse URL from output (simplified parsing)
            app_url = None
            if url_result.returncode == 0:
                for line in url_result.stdout.split('\n'):
                    if product_name in line:
                        # Extract URL from JSON or text output
                        if '.fly.dev' in line:
                            parts = line.split()
                            for part in parts:
                                if '.fly.dev' in part:
                                    app_url = f"https://{part.strip('"[]')}"
                                    break
            
            if not app_url:
                app_url = f"https://{product_name}.fly.dev"
            
            result['success'] = True
            result['url'] = app_url
            result['status'] = 'deployed'
            result['output'] = deploy_result.stdout
            
        except subprocess.TimeoutExpired:
            result['error'] = "Fly.io deployment timed out (10 minutes)"
        except Exception as e:
            result['error'] = str(e)
        
        return result
    
    def _deploy_railway(self, package_path: str, config: Dict) -> Dict:
        """Deploy to Railway.app."""
        product_name = config.get('product_name', 'product')
        project_path = Path(package_path).parent if Path(package_path).is_file() else Path(package_path)
        
        result = {
            'success': False,
            'target': 'railway',
            'product_name': product_name,
            'error': None,
            'url': None,
            'status': 'pending'
        }
        
        try:
            # Check if railway CLI is installed
            railway_check = subprocess.run(['railway', '--version'], capture_output=True, text=True)
            if railway_check.returncode != 0:
                raise Exception("Railway CLI is not installed. Install from https://railway.app/cli")
            
            # Check if user is logged in
            auth_check = subprocess.run(['railway', 'whoami'], capture_output=True, text=True)
            if auth_check.returncode != 0:
                raise Exception("Not logged in to Railway. Run: railway login")
            
            # Initialize railway project if not already
            init_result = subprocess.run(
                ['railway', 'init'],
                cwd=project_path,
                capture_output=True,
                text=True,
                timeout=120
            )
            
            if init_result.returncode != 0 and 'already exists' not in init_result.stderr.lower():
                raise Exception(f"Failed to initialize Railway project: {init_result.stderr}")
            
            # Deploy
            deploy_result = subprocess.run(
                ['railway', 'up', '--detach'],
                cwd=project_path,
                capture_output=True,
                text=True,
                timeout=600
            )
            
            if deploy_result.returncode != 0:
                raise Exception(f"Railway deployment failed: {deploy_result.stderr}")
            
            # Get the URL
            # Railway typically outputs the URL on successful deploy
            app_url = None
            output = deploy_result.stdout + deploy_result.stderr
            
            for line in output.split('\n'):
                if 'railway.app' in line:
                    app_url = line.strip()
                    break
            
            if not app_url:
                # Try to get from railway CLI
                url_result = subprocess.run(
                    ['railway', 'open'],
                    cwd=project_path,
                    capture_output=True,
                    text=True
                )
                if url_result.returncode == 0:
                    app_url = url_result.stdout.strip()
            
            if not app_url:
                app_url = f"https://{product_name.lower()}.up.railway.app"
            
            result['success'] = True
            result['url'] = app_url
            result['status'] = 'deployed'
            result['output'] = deploy_result.stdout
            
        except subprocess.TimeoutExpired:
            result['error'] = "Railway deployment timed out (10 minutes)"
        except Exception as e:
            result['error'] = str(e)
        
        return result
    
    def _deploy_render(self, package_path: str, config: Dict) -> Dict:
        """Deploy to Render.com."""
        product_name = config.get('product_name', 'product')
        project_path = Path(package_path).parent if Path(package_path).is_file() else Path(package_path)
        
        result = {
            'success': False,
            'target': 'render',
            'product_name': product_name,
            'error': None,
            'url': None,
            'status': 'pending'
        }
        
        # Note: Render doesn't have a CLI, this would need to use their API
        # This is a placeholder for API-based deployment
        result['error'] = "Render.com deployment requires API integration. Use web dashboard or implement API client."
        result['url'] = f"https://{product_name.lower()}.onrender.com"
        
        return result
    
    def _deploy_generic(self, package_path: str, config: Dict) -> Dict:
        """Generic deployment (placeholder)."""
        product_name = config.get('product_name', 'product')
        
        result = {
            'success': False,
            'target': 'generic',
            'product_name': product_name,
            'error': 'Generic deployment not implemented. Specify a target platform.',
            'url': None,
            'status': 'failed'
        }
        
        return result
    
    def cleanup(self, product_name: str, target: str = "fly.io") -> Dict:
        """
        Clean up and decommission a deployed product.
        
        Args:
            product_name: Name of the product to cleanup
            target: Deployment target
            
        Returns:
            dict: Cleanup result
        """
        if target == 'fly.io':
            return self._cleanup_flyio(product_name)
        elif target == 'railway':
            return self._cleanup_railway(product_name)
        else:
            return {'success': False, 'error': f'Cleanup not supported for {target}'}
    
    def _cleanup_flyio(self, product_name: str) -> Dict:
        """Clean up Fly.io deployment."""
        result = {
            'success': False,
            'target': 'fly.io',
            'product_name': product_name,
            'error': None
        }
        
        try:
            # Remove the app
            remove_result = subprocess.run(
                ['flyctl', 'apps', 'destroy', '--yes', product_name],
                capture_output=True,
                text=True,
                timeout=120
            )
            
            if remove_result.returncode != 0:
                raise Exception(f"Failed to destroy Fly.io app: {remove_result.stderr}")
            
            result['success'] = True
            result['output'] = remove_result.stdout
            
        except subprocess.TimeoutExpired:
            result['error'] = "Fly.io cleanup timed out"
        except Exception as e:
            result['error'] = str(e)
        
        return result
    
    def _cleanup_railway(self, product_name: str) -> Dict:
        """Clean up Railway deployment."""
        result = {
            'success': False,
            'target': 'railway',
            'product_name': product_name,
            'error': None
        }
        
        try:
            # Find and remove the project
            # This is a simplified approach
            list_result = subprocess.run(
                ['railway', 'list'],
                capture_output=True,
                text=True
            )
            
            if list_result.returncode == 0:
                # Find the project ID
                project_id = None
                for line in list_result.stdout.split('\n'):
                    if product_name in line:
                        # Extract ID (simplified)
                        parts = line.split()
                        if parts:
                            project_id = parts[0]
                            break
                
                if project_id:
                    remove_result = subprocess.run(
                        ['railway', 'remove', project_id, '--yes'],
                        capture_output=True,
                        text=True,
                        timeout=120
                    )
                    
                    if remove_result.returncode != 0:
                        raise Exception(f"Failed to remove Railway project: {remove_result.stderr}")
            
            result['success'] = True
            
        except subprocess.TimeoutExpired:
            result['error'] = "Railway cleanup timed out"
        except Exception as e:
            result['error'] = str(e)
        
        return result
    
    def get_status(self, product_name: str, target: str = "fly.io") -> Dict:
        """
        Get the deployment status of a product.
        
        Args:
            product_name: Name of the product
            target: Deployment target
            
        Returns:
            dict: Status information
        """
        if target == 'fly.io':
            return self._get_flyio_status(product_name)
        elif target == 'railway':
            return self._get_railway_status(product_name)
        else:
            return {'status': 'unknown', 'error': f'Status check not supported for {target}'}
    
    def _get_flyio_status(self, product_name: str) -> Dict:
        """Get Fly.io app status."""
        result = {
            'status': 'unknown',
            'details': None,
            'url': None
        }
        
        try:
            status_result = subprocess.run(
                ['flyctl', 'apps', 'list', '--json'],
                capture_output=True,
                text=True,
                timeout=30
            )
            
            if status_result.returncode == 0:
                # Parse JSON output
                import json
                try:
                    apps = json.loads(status_result.stdout)
                    for app in apps:
                        if app.get('name') == product_name:
                            result['status'] = app.get('status', 'unknown')
                            result['details'] = app
                            # Build URL
                            if 'host' in app:
                                result['url'] = f"https://{app['host']}"
                            elif 'name' in app:
                                result['url'] = f"https://{app['name']}.fly.dev"
                            break
                except:
                    pass
        except:
            pass
        
        return result
    
    def _get_railway_status(self, product_name: str) -> Dict:
        """Get Railway app status."""
        result = {
            'status': 'unknown',
            'details': None,
            'url': None
        }
        
        try:
            status_result = subprocess.run(
                ['railway', 'list'],
                capture_output=True,
                text=True,
                timeout=30
            )
            
            if status_result.returncode == 0:
                # Parse output
                for line in status_result.stdout.split('\n'):
                    if product_name in line:
                        result['details'] = line
                        if 'running' in line.lower():
                            result['status'] = 'running'
                        elif 'stopped' in line.lower():
                            result['status'] = 'stopped'
                        elif 'error' in line.lower():
                            result['status'] = 'error'
                        break
        except:
            pass
        
        return result


# Convenience functions
def deploy_project(package_path: str, config: Dict) -> Dict:
    """Quick access to deployment functionality."""
    return ProjectDeployer().deploy(package_path, config)


def get_deployment_status(product_name: str, target: str = "fly.io") -> Dict:
    """Quick access to deployment status."""
    return ProjectDeployer().get_status(product_name, target)
