"""
Project Discovery Module

Auto-discovers project capabilities, dependencies, and configuration needs.
"""

import os
import re
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import yaml


class ProjectDiscovery:
    """
    Discovers project structure, dependencies, and capabilities.
    
    Analyzes Python projects to determine:
    - Entry points (main modules, CLI, web frameworks)
    - Dependencies (requirements.txt, pyproject.toml, setup.py)
    - Configuration needs (environment variables, config files)
    - External integrations (APIs, databases, services)
    - Project type (CLI, web app, library, etc.)
    """
    
    # Patterns for detecting frameworks and entry points
    FRAMEWORK_PATTERNS = {
        'flask': r'import flask|from flask',
        'fastapi': r'import fastapi|from fastapi',
        'streamlit': r'import streamlit|from streamlit',
        'django': r'import django|from django',
        'click': r'import click|@click\.command',
        'argparse': r'argparse\.ArgumentParser|argparse\.',
        'typer': r'import typer|from typer',
        'grpc': r'import grpc|from grpc',
    }
    
    # Patterns for detecting entry points
    ENTRY_PATTERNS = {
        'cli': r'if __name__ == ["\']__main__["\']|def main\(',
        'flask_app': r'app\s*=\s*Flask|app\s*=\s*FastAPI|app\s*=\s*APIRouter',
        'wsgi': r'application\s*=\s*|wsgi_app\s*=',
        'asgi': r'asgi_app\s*=',
    }
    
    # Patterns for detecting API integrations
    API_PATTERNS = {
        'stripe': r'stripe\.|import stripe',
        'openai': r'openai\.|import openai',
        'anthropic': r'anthropic\.|import anthropic',
        'groq': r'groq\.|import groq',
        'requests': r'requests\.(get|post|put|delete)',
        'httpx': r'httpx\.(get|post|put|delete)',
        'redis': r'redis\.|import redis',
        'postgres': r'psycopg2|sqlalchemy|asyncpg',
        'mysql': r'mysql|pymysql|mariadb',
        'sqlite': r'sqlite3|sqlalchemy',
        'telegram': r'python-telegram-bot|telebot|pyTelegramBotAPI',
        'discord': r'discord\.|import discord',
        'slack': r'slack\.|import slack',
    }
    
    def __init__(self):
        self._cache = {}
    
    def discover(self, project_path: str) -> Dict:
        """
        Perform complete discovery of a project.
        
        Args:
            project_path: Path to the project directory
            
        Returns:
            dict: Complete project information
        """
        project_path = Path(project_path)
        
        # Use cache if available
        if str(project_path) in self._cache:
            return self._cache[str(project_path)]
        
        result = {
            'path': str(project_path),
            'name': project_path.name,
            'exists': project_path.exists(),
            'is_dir': project_path.is_dir(),
        }
        
        if not result['exists']:
            result['error'] = f"Project path does not exist: {project_path}"
            return result
        
        if not result['is_dir']:
            result['error'] = f"Project path is not a directory: {project_path}"
            return result
        
        # Gather all information
        result.update(self._discover_structure(project_path))
        result.update(self._discover_files(project_path))
        result.update(self._discover_dependencies(project_path))
        result.update(self._discover_frameworks(project_path))
        result.update(self._discover_integrations(project_path))
        result.update(self._discover_config(project_path))
        result.update(self._infer_type(project_path))
        
        # Cache result
        self._cache[str(project_path)] = result
        
        return result
    
    def _discover_structure(self, project_path: Path) -> Dict:
        """Discover directory structure."""
        result = {
            'structure': {
                'python_files': [],
                'directories': [],
                'total_files': 0,
                'total_python_files': 0,
                'total_lines': 0,
            }
        }
        
        for item in project_path.rglob('*'):
            if item.is_file():
                result['structure']['total_files'] += 1
                if item.suffix == '.py':
                    result['structure']['python_files'].append(str(item.relative_to(project_path)))
                    result['structure']['total_python_files'] += 1
                    # Count lines
                    try:
                        lines = len(item.read_text().splitlines())
                        result['structure']['total_lines'] += lines
                    except:
                        pass
            elif item.is_dir():
                # Skip hidden directories
                if not item.name.startswith('.'):
                    result['structure']['directories'].append(str(item.relative_to(project_path)))
        
        return result
    
    def _discover_files(self, project_path: Path) -> Dict:
        """Discover important files."""
        important_files = {
            'readme': None,
            'license': None,
            'requirements': None,
            'setup': None,
            'pyproject': None,
            'dockerfile': None,
            'docker_compose': None,
            'fly_toml': None,
            'railway_json': None,
            'gitignore': None,
            'env_example': None,
            'config_files': [],
            'test_files': [],
            'main_files': [],
        }
        
        for item in project_path.rglob('*'):
            if not item.is_file():
                continue
            
            name = item.name.lower()
            relative = str(item.relative_to(project_path))
            
            if name == 'readme.md':
                important_files['readme'] = relative
            elif name in ['license', 'licence', 'license.md', 'licence.md']:
                important_files['license'] = relative
            elif name in ['requirements.txt', 'requirements-dev.txt']:
                important_files['requirements'] = relative
            elif name == 'setup.py':
                important_files['setup'] = relative
            elif name == 'pyproject.toml':
                important_files['pyproject'] = relative
            elif name == 'Dockerfile':
                important_files['dockerfile'] = relative
            elif name in ['docker-compose.yml', 'docker-compose.yaml']:
                important_files['docker_compose'] = relative
            elif name == 'fly.toml':
                important_files['fly_toml'] = relative
            elif name == 'railway.json':
                important_files['railway_json'] = relative
            elif name == '.gitignore':
                important_files['gitignore'] = relative
            elif name in ['.env.example', '.env.template', 'env.example']:
                important_files['env_example'] = relative
            elif name.endswith('.yaml') or name.endswith('.yml') or name.endswith('.json'):
                if 'test' not in name and 'example' not in name:
                    important_files['config_files'].append(relative)
            elif name.startswith('test_') or name.endswith('_test.py') or '_test' in name:
                important_files['test_files'].append(relative)
            elif name in ['__main__.py', 'main.py', 'app.py', 'server.py', 'cli.py']:
                important_files['main_files'].append(relative)
        
        return {'files': important_files}
    
    def _discover_dependencies(self, project_path: Path) -> Dict:
        """Discover project dependencies."""
        dependencies = {
            'requirements_txt': [],
            'setup_py': [],
            'pyproject_toml': [],
            'all_dependencies': set(),
            'direct_dependencies': set(),
            'dev_dependencies': set(),
        }
        
        # Check requirements.txt
        req_file = project_path / 'requirements.txt'
        if req_file.exists():
            try:
                content = req_file.read_text()
                deps = self._parse_requirements(content)
                dependencies['requirements_txt'] = deps
                dependencies['all_dependencies'].update(deps)
                dependencies['direct_dependencies'].update(deps)
            except:
                pass
        
        # Check setup.py
        setup_file = project_path / 'setup.py'
        if setup_file.exists():
            try:
                content = setup_file.read_text()
                deps = self._parse_setup_py(content)
                dependencies['setup_py'] = deps
                dependencies['all_dependencies'].update(deps)
                dependencies['direct_dependencies'].update(deps)
            except:
                pass
        
        # Check pyproject.toml
        pyproject_file = project_path / 'pyproject.toml'
        if pyproject_file.exists():
            try:
                content = pyproject_file.read_text()
                deps, dev_deps = self._parse_pyproject(content)
                dependencies['pyproject_toml'] = deps + dev_deps
                dependencies['all_dependencies'].update(deps + dev_deps)
                dependencies['direct_dependencies'].update(deps)
                dependencies['dev_dependencies'].update(dev_deps)
            except:
                pass
        
        # Convert sets to lists for JSON serialization
        dependencies['all_dependencies'] = sorted(list(dependencies['all_dependencies']))
        dependencies['direct_dependencies'] = sorted(list(dependencies['direct_dependencies']))
        dependencies['dev_dependencies'] = sorted(list(dependencies['dev_dependencies']))
        
        return {'dependencies': dependencies}
    
    def _parse_requirements(self, content: str) -> List[str]:
        """Parse requirements.txt content."""
        deps = []
        for line in content.splitlines():
            line = line.strip()
            # Skip comments and empty lines
            if not line or line.startswith('#') or line.startswith('-'):
                continue
            # Handle multi-line requirements
            if line.startswith('\\'):
                continue
            # Clean up
            if '==' in line:
                dep = line.split('==')[0].strip()
            elif '>=' in line:
                dep = line.split('>=')[0].strip()
            elif '<=' in line:
                dep = line.split('<=')[0].strip()
            elif '>' in line:
                dep = line.split('>')[0].strip()
            elif '<' in line:
                dep = line.split('<')[0].strip()
            else:
                dep = line.split('[')[0].split(';')[0].strip()
            
            if dep and dep not in deps:
                deps.append(dep)
        
        return deps
    
    def _parse_setup_py(self, content: str) -> List[str]:
        """Parse setup.py for install_requires."""
        deps = []
        # Look for install_requires
        pattern = r'install_requires\s*=\s*\[([^\]]+)\]'
        match = re.search(pattern, content)
        if match:
            deps_str = match.group(1)
            # Parse the list
            for dep in re.findall(r'["\']([^"\']+)["\']', deps_str):
                dep = dep.split('==')[0].split('>=')[0].split('<=')[0].strip()
                if dep:
                    deps.append(dep)
        return deps
    
    def _parse_pyproject(self, content: str) -> Tuple[List[str], List[str]]:
        """Parse pyproject.toml for dependencies."""
        deps = []
        dev_deps = []
        
        try:
            data = yaml.safe_load(content)
            if not data:
                return deps, dev_deps
            
            # Handle tool.poetry
            if 'tool' in data and 'poetry' in data.get('tool', {}):
                poetry = data['tool']['poetry']
                if 'dependencies' in poetry:
                    for dep in poetry['dependencies']:
                        if dep != 'python':
                            deps.append(dep)
                if 'dev-dependencies' in poetry:
                    dev_deps.extend(poetry['dev-dependencies'].keys())
            
            # Handle project.optional-dependencies
            if 'project' in data and 'optional-dependencies' in data['project']:
                for group in data['project']['optional-dependencies'].values():
                    dev_deps.extend(group)
            
            # Handle project.dependencies
            if 'project' in data and 'dependencies' in data['project']:
                deps.extend(data['project']['dependencies'])
            
        except:
            # Try manual parsing
            for line in content.splitlines():
                if 'dependencies' in line.lower() or 'requires' in line.lower():
                    # Extract package names
                    packages = re.findall(r'["\']([a-zA-Z0-9_-]+)["\']', line)
                    deps.extend(packages)
        
        return deps, dev_deps
    
    def _discover_frameworks(self, project_path: Path) -> Dict:
        """Detect frameworks and libraries used in the project."""
        frameworks = {
            'web': [],
            'cli': [],
            'llm': [],
            'database': [],
            'cache': [],
            'messaging': [],
            'testing': [],
        }
        
        # Scan Python files
        for py_file in project_path.rglob('*.py'):
            try:
                content = py_file.read_text()
                for framework, pattern in self.FRAMEWORK_PATTERNS.items():
                    if re.search(pattern, content, re.IGNORECASE):
                        if framework in ['flask', 'fastapi', 'django', 'streamlit']:
                            if framework not in frameworks['web']:
                                frameworks['web'].append(framework)
                        elif framework in ['click', 'argparse', 'typer']:
                            if framework not in frameworks['cli']:
                                frameworks['cli'].append(framework)
                        elif framework == 'grpc':
                            if framework not in frameworks['messaging']:
                                frameworks['messaging'].append(framework)
            except:
                continue
        
        # Detect LLM frameworks
        llm_keywords = ['openai', 'anthropic', 'groq', 'mistral', 'llama', 'langchain', 'transformers']
        for py_file in project_path.rglob('*.py'):
            try:
                content = py_file.read_text().lower()
                for keyword in llm_keywords:
                    if keyword in content and keyword not in frameworks['llm']:
                        frameworks['llm'].append(keyword)
            except:
                continue
        
        # Detect databases
        for py_file in project_path.rglob('*.py'):
            try:
                content = py_file.read_text()
                for db, pattern in self.API_PATTERNS.items():
                    if db in ['postgres', 'mysql', 'sqlite', 'redis']:
                        if re.search(pattern, content, re.IGNORECASE):
                            if db not in frameworks['database']:
                                frameworks['database'].append(db)
                    elif db == 'redis':
                        if re.search(pattern, content, re.IGNORECASE):
                            if db not in frameworks['cache']:
                                frameworks['cache'].append(db)
            except:
                continue
        
        # Detect testing frameworks
        test_keywords = ['pytest', 'unittest', 'pytest', 'hypothesis']
        for py_file in project_path.rglob('*.py'):
            try:
                content = py_file.read_text()
                for keyword in test_keywords:
                    if keyword in content and keyword not in frameworks['testing']:
                        frameworks['testing'].append(keyword)
            except:
                continue
        
        return {'frameworks': frameworks}
    
    def _discover_integrations(self, project_path: Path) -> Dict:
        """Detect external API integrations."""
        integrations = {
            'payment': [],
            'llm_providers': [],
            'messaging': [],
            'databases': [],
            'cloud_services': [],
            'other': [],
        }
        
        for py_file in project_path.rglob('*.py'):
            try:
                content = py_file.read_text()
                for service, pattern in self.API_PATTERNS.items():
                    if re.search(pattern, content, re.IGNORECASE):
                        # Categorize
                        if service in ['stripe', 'paypal']:
                            if service not in integrations['payment']:
                                integrations['payment'].append(service)
                        elif service in ['openai', 'anthropic', 'groq']:
                            if service not in integrations['llm_providers']:
                                integrations['llm_providers'].append(service)
                        elif service in ['telegram', 'discord', 'slack']:
                            if service not in integrations['messaging']:
                                integrations['messaging'].append(service)
                        elif service in ['postgres', 'mysql', 'sqlite']:
                            if service not in integrations['databases']:
                                integrations['databases'].append(service)
                        elif service in ['redis']:
                            if service not in integrations['cloud_services']:
                                integrations['cloud_services'].append(service)
                        elif service in ['requests', 'httpx']:
                            # Generic HTTP, don't list
                            pass
                        else:
                            if service not in integrations['other']:
                                integrations['other'].append(service)
            except:
                continue
        
        return {'integrations': integrations}
    
    def _discover_config(self, project_path: Path) -> Dict:
        """Discover configuration needs."""
        config = {
            'env_vars': [],
            'config_files': [],
            'needs_database': False,
            'needs_cache': False,
            'needs_api_keys': False,
        }
        
        # Check for environment variable usage
        for py_file in project_path.rglob('*.py'):
            try:
                content = py_file.read_text()
                # Look for os.getenv, os.environ, config.get
                env_patterns = [
                    r'os\.getenv\s*\(["\']([^"\']+)["\']',
                    r'os\.environ\s*\.\s*get\s*\(["\']([^"\']+)["\']',
                    r'config\s*\.\s*get\s*\(["\']([^"\']+)["\']',
                    r'settings\s*\.\s*([A-Z_]+)',
                ]
                
                for pattern in env_patterns:
                    matches = re.findall(pattern, content)
                    for match in matches:
                        var = match.upper()
                        if var not in config['env_vars']:
                            config['env_vars'].append(var)
                
                # Check for database/cache needs
                if 'DATABASE' in content.upper() or 'DB' in content.upper():
                    config['needs_database'] = True
                if 'REDIS' in content.upper() or 'CACHE' in content.upper():
                    config['needs_cache'] = True
                if 'API_KEY' in content.upper() or 'APIKEY' in content.upper():
                    config['needs_api_keys'] = True
                    
            except:
                continue
        
        # Check .env.example if exists
        env_file = project_path / '.env.example'
        if env_file.exists():
            try:
                content = env_file.read_text()
                for line in content.splitlines():
                    if line.strip() and not line.startswith('#'):
                        var = line.split('=')[0].strip()
                        if var not in config['env_vars']:
                            config['env_vars'].append(var)
            except:
                pass
        
        return {'config_needs': config}
    
    def _infer_type(self, project_path: Path) -> Dict:
        """Infer project type based on discovered features."""
        # Get files info
        files = self._discover_files(project_path).get('files', {})
        frameworks = self._discover_frameworks(project_path).get('frameworks', {})
        
        project_type = 'library'
        entry_points = []
        
        # Check for web frameworks
        if frameworks.get('web'):
            project_type = 'web_app'
            entry_points = files.get('main_files', [])
        
        # Check for CLI frameworks
        elif frameworks.get('cli'):
            project_type = 'cli_tool'
            entry_points = files.get('main_files', [])
        
        # Check for main files
        if files.get('main_files'):
            for main_file in files.get('main_files'):
                if main_file not in entry_points:
                    entry_points.append(main_file)
        
        # More specific classification
        if 'flask' in frameworks.get('web', []) or 'fastapi' in frameworks.get('web', []):
            project_type = 'api_service'
        elif 'streamlit' in frameworks.get('web', []):
            project_type = 'data_app'
        elif 'django' in frameworks.get('web', []):
            project_type = 'full_stack_app'
        
        # Check if it has tests (suggests it's a library or well-tested app)
        has_tests = bool(files.get('test_files'))
        
        return {
            'project_type': project_type,
            'entry_points': entry_points,
            'has_tests': has_tests,
            'test_count': len(files.get('test_files', [])),
        }
    
    def validate(self, project_path: str, strict: bool = False) -> List[Dict]:
        """
        Validate a project for launch readiness.
        
        Args:
            project_path: Path to the project directory
            strict: If True, treat warnings as errors
            
        Returns:
            list: List of validation issues
        """
        issues = []
        project_path = Path(project_path)
        
        if not project_path.exists():
            issues.append({
                'severity': 'error',
                'code': 'PATH_NOT_EXISTS',
                'message': f"Project path does not exist: {project_path}",
                'fix': 'Verify the project path is correct'
            })
            return issues
        
        if not project_path.is_dir():
            issues.append({
                'severity': 'error',
                'code': 'NOT_A_DIRECTORY',
                'message': f"Project path is not a directory: {project_path}",
                'fix': 'Point to a directory, not a file'
            })
            return issues
        
        # Check for Python files
        python_files = list(project_path.rglob('*.py'))
        if not python_files:
            issues.append({
                'severity': 'error',
                'code': 'NO_PYTHON_FILES',
                'message': 'No Python files found in project',
                'fix': 'Add Python source files to the project'
            })
            return issues
        
        # Check for requirements
        files = self._discover_files(project_path).get('files', {})
        
        has_requirements = (
            files.get('requirements') or 
            files.get('setup') or 
            files.get('pyproject')
        )
        
        if not has_requirements:
            issues.append({
                'severity': 'warning' if not strict else 'error',
                'code': 'NO_DEPENDENCIES',
                'message': 'No dependency specification file found',
                'fix': 'Add requirements.txt, setup.py, or pyproject.toml',
                'suggestion': 'Use: pip freeze > requirements.txt'
            })
        
        # Check for README
        if not files.get('readme'):
            issues.append({
                'severity': 'warning' if not strict else 'error',
                'code': 'NO_README',
                'message': 'No README.md found',
                'fix': 'Add a README.md describing the project',
                'suggestion': 'Use: # Project Name\n\nDescription...'
            })
        
        # Check for entry points
        project_type_info = self._infer_type(project_path)
        if not project_type_info.get('entry_points'):
            issues.append({
                'severity': 'warning' if not strict else 'error',
                'code': 'NO_ENTRY_POINT',
                'message': 'No clear entry point found',
                'fix': 'Add a main.py, app.py, or __main__.py with a main() function',
                'suggestion': 'Add: def main():\n    pass\n\nif __name__ == "__main__":\n    main()'
            })
        
        # Check project type inference
        if project_type_info.get('project_type') == 'library':
            issues.append({
                'severity': 'info',
                'code': 'LIBRARY_PROJECT',
                'message': 'Project detected as a library (not an application)',
                'fix': 'Consider wrapping as an API or CLI for deployment',
                'suggestion': 'Use Flask/FastAPI to create a web interface'
            })
        
        # Check for tests
        if not project_type_info.get('has_tests'):
            issues.append({
                'severity': 'warning' if not strict else 'error',
                'code': 'NO_TESTS',
                'message': 'No test files found',
                'fix': 'Add tests for critical functionality',
                'suggestion': 'Use pytest or unittest'
            })
        
        # Check frameworks
        frameworks = self._discover_frameworks(project_path).get('frameworks', {})
        if not any([frameworks.get('web'), frameworks.get('cli')]):
            issues.append({
                'severity': 'info',
                'code': 'NO_FRAMEWORK',
                'message': 'No web or CLI framework detected',
                'fix': 'Consider adding Flask, FastAPI, or Click for easier deployment',
            })
        
        return issues


# Convenience function
def discover(project_path: str) -> Dict:
    """Quick access to project discovery."""
    return ProjectDiscovery().discover(project_path)
