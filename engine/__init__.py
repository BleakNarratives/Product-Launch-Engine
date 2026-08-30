"""
Product Launch Engine - Core Module

Provides the main LaunchEngine class and utilities for deploying
RootBase projects as monetizable SaaS/PaaS products.
"""

from .discovery import ProjectDiscovery
from .packager import ProjectPackager
from .deployer import ProjectDeployer
from .pricing import PricingCalculator
from .payment_integration import PaymentIntegrator
from .landing_page import LandingPageGenerator
from .monitor import ProjectMonitor


class LaunchEngine:
    """
    Main engine class for launching products.
    
    Orchestrates all modules: discovery, packaging, deployment,
    pricing, payment integration, landing page generation, and monitoring.
    
    Usage:
        engine = LaunchEngine()
        result = engine.launch(
            project_path="/path/to/project",
            product_name="MyProduct",
            target="fly.io"
        )
    """
    
    def __init__(self, bus_project_name="product_launch_engine"):
        """
        Initialize the LaunchEngine.
        
        Args:
            bus_project_name: Name to use for integration bus messages
        """
        self.discovery = ProjectDiscovery()
        self.packager = ProjectPackager()
        self.deployer = ProjectDeployer()
        self.pricing = PricingCalculator()
        self.payment = PaymentIntegrator()
        self.landing = LandingPageGenerator()
        self.monitor = ProjectMonitor()
        self.bus_project_name = bus_project_name
        
        # Initialize integration bus
        try:
            import sys
            sys.path.insert(0, '/home/bleaknarratives/RootBase')
            from integration_bus import MessageBus
            self.bus = MessageBus(bus_project_name)
            self._send_status("initialized")
        except ImportError:
            self.bus = None
    
    def _send_status(self, status, message=None, payload=None):
        """Send status update via integration bus."""
        if self.bus:
            try:
                self.bus.broadcast({
                    "engine": "product_launch",
                    "status": status,
                    "message": message or status,
                    "payload": payload or {}
                }, "status")
            except Exception:
                pass  # Don't let bus errors break the engine
    
    def discover(self, project_path):
        """
        Discover project capabilities and configuration.
        
        Args:
            project_path: Path to the project directory
            
        Returns:
            dict: Discovered project information
        """
        self._send_status("discovering", f"Discovering {project_path}")
        return self.discovery.discover(project_path)
    
    def validate(self, project_path, strict=False):
        """
        Validate a project before launch.
        
        Args:
            project_path: Path to the project directory
            strict: If True, fail on warnings
            
        Returns:
            list: List of validation issues (empty if valid)
        """
        self._send_status("validating", f"Validating {project_path}")
        return self.discovery.validate(project_path, strict)
    
    def generate_config(self, project_path, product_name, target="fly.io", 
                       tier="saas", pricing_model=None):
        """
        Generate deployment configuration for a project.
        
        Args:
            project_path: Path to the project directory
            product_name: Name for the product
            target: Deployment target (fly.io, railway, etc.)
            tier: Product tier (saas, api, cli, etc.)
            pricing_model: Pricing model (subscription, per_request, etc.)
            
        Returns:
            dict: Generated configuration
        """
        self._send_status("generating_config", 
                         f"Config for {product_name}")
        
        # Discover project
        project_info = self.discover(project_path)
        
        # Calculate pricing if not provided
        if pricing_model is None:
            pricing_model = self.pricing.recommend_pricing_model(project_info)
        
        # Generate pricing
        pricing = self.pricing.calculate(
            project_info=project_info,
            model=pricing_model,
            tier=tier
        )
        
        # Generate base config
        config = {
            "product_name": product_name,
            "project_path": project_path,
            "target": target,
            "tier": tier,
            "pricing": pricing,
            "project_info": project_info
        }
        
        return config
    
    def package(self, project_path, config):
        """
        Package a project for deployment.
        
        Args:
            project_path: Path to the project directory
            config: Deployment configuration
            
        Returns:
            str: Path to packaged artifacts
        """
        self._send_status("packaging", 
                         f"Packaging {config.get('product_name', 'project')}")
        return self.packager.package(project_path, config)
    
    def deploy(self, package_path, config):
        """
        Deploy a packaged project.
        
        Args:
            package_path: Path to packaged artifacts
            config: Deployment configuration
            
        Returns:
            dict: Deployment result
        """
        self._send_status("deploying", 
                         f"Deploying {config.get('product_name', 'project')}")
        return self.deployer.deploy(package_path, config)
    
    def setup_payment(self, config, product_name):
        """
        Set up payment integration for a product.
        
        Args:
            config: Deployment configuration
            product_name: Name of the product
            
        Returns:
            dict: Payment integration details
        """
        self._send_status("setting_up_payment", 
                         f"Payment for {product_name}")
        return self.payment.setup(config, product_name)
    
    def generate_landing_page(self, config):
        """
        Generate a landing page for a product.
        
        Args:
            config: Deployment configuration
            
        Returns:
            str: Path to generated landing page
        """
        self._send_status("generating_landing_page", 
                         f"Landing page for {config.get('product_name', 'product')}")
        return self.landing.generate(config)
    
    def launch(self, project_path, product_name, target="fly.io", 
               tier="saas", pricing_model=None, skip_validation=False):
        """
        Complete launch workflow: discover, validate, package, deploy.
        
        Args:
            project_path: Path to the project directory
            product_name: Name for the product
            target: Deployment target
            tier: Product tier
            pricing_model: Pricing model (optional)
            skip_validation: Skip validation step
            
        Returns:
            dict: Launch result with all details
        """
        self._send_status("launch_started", 
                         f"Launching {product_name} from {project_path}")
        
        result = {
            "success": False,
            "product_name": product_name,
            "steps": {}
        }
        
        try:
            # Step 1: Discover
            result["steps"]["discovery"] = self.discover(project_path)
            
            # Step 2: Validate
            if not skip_validation:
                issues = self.validate(project_path)
                if issues:
                    result["error"] = "Validation failed"
                    result["issues"] = issues
                    self._send_status("launch_failed", 
                                     f"Validation failed for {product_name}")
                    return result
                result["steps"]["validation"] = {"status": "passed", "issues": []}
            
            # Step 3: Generate config
            config = self.generate_config(
                project_path, product_name, target, tier, pricing_model
            )
            result["config"] = config
            result["steps"]["config"] = {"status": "generated"}
            
            # Step 4: Package
            package_path = self.package(project_path, config)
            result["package_path"] = package_path
            result["steps"]["package"] = {"status": "packaged", "path": package_path}
            
            # Step 5: Setup payment
            payment_info = self.setup_payment(config, product_name)
            result["payment"] = payment_info
            result["steps"]["payment"] = {"status": "setup", "info": payment_info}
            
            # Step 6: Deploy
            deploy_result = self.deploy(package_path, config)
            result["deployment"] = deploy_result
            result["steps"]["deploy"] = deploy_result
            
            # Step 7: Generate landing page
            landing_path = self.generate_landing_page(config)
            result["landing_page"] = landing_path
            result["steps"]["landing_page"] = {"status": "generated", "path": landing_path}
            
            # Success!
            result["success"] = True
            self._send_status("launch_completed", 
                             f"Successfully launched {product_name}")
            
        except Exception as e:
            result["error"] = str(e)
            self._send_status("launch_failed", 
                             f"Failed to launch {product_name}: {e}")
        
        return result
    
    def cleanup(self, product_name, target="fly.io"):
        """
        Clean up and decommission a deployed product.
        
        Args:
            product_name: Name of the product to cleanup
            target: Deployment target
            
        Returns:
            dict: Cleanup result
        """
        self._send_status("cleanup_started", 
                         f"Cleaning up {product_name}")
        return self.deployer.cleanup(product_name, target)


# Convenience functions for direct module access
def discover_project(project_path):
    """Quick access to discovery module."""
    return LaunchEngine().discover(project_path)


def validate_project(project_path, strict=False):
    """Quick access to validation."""
    return LaunchEngine().validate(project_path, strict)


def launch_project(project_path, product_name, **kwargs):
    """Quick access to launch workflow."""
    return LaunchEngine().launch(project_path, product_name, **kwargs)
