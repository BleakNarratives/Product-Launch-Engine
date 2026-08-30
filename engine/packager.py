"""
Project Packager Module

Packages projects into deployable artifacts (Docker images, ZIP files, etc.)
"""

import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Dict, Optional, Tuple
import zipfile


class ProjectPackager:
    """
    Packages projects for deployment to various platforms.
    
    Supports:
    - Docker containerization
    - ZIP packaging
    - Platform-specific packaging (Fly.io, Railway, etc.)
    - Dependency management
    """
    
    def __init__(self):
        self._cache_dir = Path(tempfile.gettempdir()) / "product_launch_engine"
        self._cache_dir.mkdir(exist_ok=True)
    
    def package(self, project_path: str, config: Dict) -> str:
        """
        Package a project for deployment.
        
        Args:
            project_path: Path to the project directory
            config: Deployment configuration
            
        Returns:
            str: Path to the packaged artifact
        """
        project_path = Path(project_path)
        product_name = config.get('product_name', project_path.name)
        target = config.get('target', 'fly.io')
        
        # Determine packaging method based on target
        if target in ['fly.io', 'railway', 'render']:
            return self._package_docker(project_path, config)
        elif target == 'zip':
            return self._package_zip(project_path, config)
        else:
            # Default to Docker
            return self._package_docker(project_path, config)
    
    def _package_docker(self, project_path: Path, config: Dict) -> str:
        """Package project as Docker image."""
        product_name = config.get('product_name', project_path.name)
        target = config.get('target', 'fly.io')
        
        # Check if Dockerfile exists
        dockerfile = project_path / 'Dockerfile'
        
        if not dockerfile.exists():
            # Generate a default Dockerfile
            self._generate_dockerfile(project_path, config)
        
        # Build the Docker image
        image_tag = f"{product_name.lower().replace(' ', '-')}:latest"
        
        try:
            result = subprocess.run(
                ['docker', 'build', '-t', image_tag, '.'],
                cwd=project_path,
                capture_output=True,
                text=True,
                timeout=600  # 10 minutes
            )
            
            if result.returncode != 0:
                raise Exception(f"Docker build failed: {result.stderr}")
            
            # For Fly.io, we can also generate fly.toml if it doesn't exist
            if target == 'fly.io':
                fly_toml = project_path / 'fly.toml'
                if not fly_toml.exists():
                    self._generate_fly_toml(project_path, config)
            
            return image_tag
            
        except subprocess.TimeoutExpired:
            raise Exception("Docker build timed out (10 minutes)")
        except FileNotFoundError:
            raise Exception("Docker is not installed or not in PATH")
    
    def _package_zip(self, project_path: Path, config: Dict) -> str:
        """Package project as ZIP file."""
        product_name = config.get('product_name', project_path.name)
        
        # Create a temporary directory
        temp_dir = self._cache_dir / f"{product_name}_zip"
        temp_dir.mkdir(exist_ok=True)
        
        # Copy project to temp directory
        output_path = temp_dir / f"{product_name}.zip"
        
        with zipfile.ZipFile(output_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
            # Write all files
            for item in project_path.rglob('*'):
                if item.is_file():
                    # Skip hidden files and common non-deployment files
                    relative = item.relative_to(project_path)
                    if not str(relative).startswith('.'):
                        if not str(relative).startswith('__pycache__'):
                            if not str(relative).endswith('.pyc'):
                                arcname = f"{product_name}/{relative}"
                                zipf.write(item, arcname)
        
        return str(output_path)
    
    def _generate_dockerfile(self, project_path: Path, config: Dict):
        """Generate a default Dockerfile for a Python project."""
        dockerfile = project_path / 'Dockerfile'
        
        # Detect if it's a web app
        discovery = ProjectDiscovery()
        project_info = discovery.discover(str(project_path))
        frameworks = project_info.get('frameworks', {})
        
        web_frameworks = frameworks.get('web', [])
        is_web = any(fw in web_frameworks for fw in ['flask', 'fastapi', 'django', 'streamlit'])
        
        if is_web:
            dockerfile_content = self._generate_web_dockerfile(project_path, web_frameworks)
        else:
            dockerfile_content = self._generate_generic_dockerfile(project_path)
        
        dockerfile.write_text(dockerfile_content)
    
    def _generate_web_dockerfile(self, project_path: Path, frameworks: list) -> str:
        """Generate Dockerfile for web applications."""
        # Detect port from frameworks
        port = 8000
        if 'flask' in frameworks:
            port = 5000
        elif 'fastapi' in frameworks:
            port = 8000
        elif 'django' in frameworks:
            port = 8000
        elif 'streamlit' in frameworks:
            port = 8501
        
        # Check for requirements files
        if (project_path / 'requirements.txt').exists():
            requirements_cmd = 'COPY requirements.txt .\nRUN pip install -r requirements.txt'
        elif (project_path / 'pyproject.toml').exists():
            requirements_cmd = 'COPY pyproject.toml .\nRUN pip install -e .'
        elif (project_path / 'setup.py').exists():
            requirements_cmd = 'COPY setup.py .\nRUN pip install -e .'
        else:
            requirements_cmd = '# No requirements file found'
        
        # Detect entry point
        main_files = ['main.py', 'app.py', 'server.py', 'application.py']
        entry_point = 'app.py'
        for f in main_files:
            if (project_path / f).exists():
                entry_point = f
                break
        
        # Generate Dockerfile based on framework
        if 'streamlit' in frameworks:
            return f"""# Streamlit Dockerfile
FROM python:3.11-slim

WORKDIR /app

COPY . .

{requirements_cmd}

# Install streamlit
RUN pip install streamlit

EXPOSE {port}

CMD ["streamlit", "run", "{entry_point}", "--server.port={port}", "--server.address=0.0.0.0"]
"""
        elif 'fastapi' in frameworks:
            return f"""# FastAPI Dockerfile
FROM python:3.11-slim

WORKDIR /app

COPY . .

{requirements_cmd}

# Install uvicorn
RUN pip install uvicorn

EXPOSE {port}

CMD ["uvicorn", "{entry_point.split('.')[0]}:app", "--host", "0.0.0.0", "--port", "{port}"]
"""
        else:
            return f"""# Generic Web Dockerfile
FROM python:3.11-slim

WORKDIR /app

COPY . .

{requirements_cmd}

EXPOSE {port}

CMD ["python", "{entry_point}"]
"""
    
    def _generate_generic_dockerfile(self, project_path: Path) -> str:
        """Generate generic Dockerfile for CLI/library projects."""
        # Check for requirements files
        if (project_path / 'requirements.txt').exists():
            requirements_cmd = 'COPY requirements.txt .\nRUN pip install -r requirements.txt'
        elif (project_path / 'pyproject.toml').exists():
            requirements_cmd = 'COPY pyproject.toml .\nRUN pip install -e .'
        elif (project_path / 'setup.py').exists():
            requirements_cmd = 'COPY setup.py .\nRUN pip install -e .'
        else:
            requirements_cmd = '# No requirements file found'
        
        return f"""# Generic Python Dockerfile
FROM python:3.11-slim

WORKDIR /app

COPY . .

{requirements_cmd}

CMD ["python", "-c", "print('Container ready')"]
"""
    
    def _generate_fly_toml(self, project_path: Path, config: Dict):
        """Generate fly.toml for Fly.io deployment."""
        fly_toml = project_path / 'fly.toml'
        product_name = config.get('product_name', project_path.name).lower().replace(' ', '-')
        
        # Detect framework for port
        discovery = ProjectDiscovery()
        project_info = discovery.discover(str(project_path))
        frameworks = project_info.get('frameworks', {})
        web_frameworks = frameworks.get('web', [])
        
        port = 8080
        if 'flask' in web_frameworks:
            port = 8080
        elif 'fastapi' in web_frameworks:
            port = 8000
        elif 'django' in web_frameworks:
            port = 8000
        elif 'streamlit' in web_frameworks:
            port = 8501
        
        # Check if Dockerfile exists (we just created it)
        has_dockerfile = (project_path / 'Dockerfile').exists()
        
        if has_dockerfile:
            fly_toml_content = f"""app = "{product_name}"

[build]
  dockerfile = "Dockerfile"

[http_service]
  internal_port = {port}
  force_https = true
  auto_stop_machines = true
  auto_start_machines = true
  min_machines_running = 0

[[vm]]
  memory = "1gb"
  cpu_kind = "shared"
  cpus = 1
"""
        else:
            # If no Dockerfile, use buildpacks
            fly_toml_content = f"""app = "{product_name}"

[build]
  builder = "paketobuildpacks/builder:base"
  buildpacks = ["paketobuildpacks/python"]

[http_service]
  internal_port = {port}
  force_https = true
  auto_stop_machines = true
  auto_start_machines = true
  min_machines_running = 0

[[vm]]
  memory = "1gb"
  cpu_kind = "shared"
  cpus = 1
"""
        
        fly_toml.write_text(fly_toml_content)
    
    def generate_dockerfile(self, project_path: str, config: Dict) -> str:
        """
        Generate a Dockerfile for a project.
        
        Args:
            project_path: Path to the project
            config: Deployment configuration
            
        Returns:
            str: Path to generated Dockerfile
        """
        project_path = Path(project_path)
        dockerfile = project_path / 'Dockerfile'
        
        self._generate_dockerfile(project_path, config)
        
        return str(dockerfile)
    
    def generate_fly_config(self, project_path: str, config: Dict) -> str:
        """
        Generate fly.toml for Fly.io deployment.
        
        Args:
            project_path: Path to the project
            config: Deployment configuration
            
        Returns:
            str: Path to generated fly.toml
        """
        project_path = Path(project_path)
        fly_toml = project_path / 'fly.toml'
        
        self._generate_fly_toml(project_path, config)
        
        return str(fly_toml)


# Import for type hints
from .discovery import ProjectDiscovery


# Convenience function
def package_project(project_path: str, config: Dict) -> str:
    """Quick access to packaging functionality."""
    return ProjectPackager().package(project_path, config)
