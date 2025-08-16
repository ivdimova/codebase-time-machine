"""Repository functionality summarizer and analyzer."""

import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Set

from openai import OpenAI

from ..models import CommitInfo


class RepositorySummarizer:
    """Analyzes repository to generate functionality summary."""
    
    def __init__(self, openai_api_key: Optional[str] = None) -> None:
        """Initialize the repository summarizer."""
        self.client = OpenAI(api_key=openai_api_key) if openai_api_key else None
        
        # Technology patterns for detection
        self.tech_patterns = {
            "web_frameworks": {
                "flask": [r"from flask", r"Flask\(", r"@app\.route"],
                "django": [r"from django", r"Django", r"models\.Model"],
                "fastapi": [r"from fastapi", r"FastAPI\(", r"@app\.get"],
                "express": [r"express\(\)", r"app\.get\(", r"require\(['\"]express"],
                "react": [r"import.*React", r"from ['\"]react", r"jsx?$"],
                "vue": [r"Vue\.", r"from ['\"]vue", r"\.vue$"],
                "angular": [r"@Component", r"@angular", r"ng "],
            },
            "databases": {
                "postgresql": [r"postgresql", r"psycopg", r"pg_"],
                "mysql": [r"mysql", r"pymysql", r"MySQLdb"],
                "mongodb": [r"mongodb", r"pymongo", r"mongoose"],
                "redis": [r"redis", r"RedisClient"],
                "sqlite": [r"sqlite", r"\.db$", r"\.sqlite"],
            },
            "deployment": {
                "docker": [r"Dockerfile", r"docker-compose", r"FROM "],
                "kubernetes": [r"kubectl", r"deployment\.yaml", r"k8s"],
                "terraform": [r"\.tf$", r"terraform", r"provider "],
                "aws": [r"boto3", r"aws-", r"lambda"],
                "gcp": [r"google-cloud", r"gcp", r"app\.yaml"],
            },
            "testing": {
                "pytest": [r"pytest", r"test_.*\.py", r"@pytest"],
                "unittest": [r"unittest", r"TestCase"],
                "jest": [r"jest", r"\.test\.js", r"describe\("],
                "cypress": [r"cypress", r"cy\."],
            },
            "ml_ai": {
                "tensorflow": [r"tensorflow", r"tf\.", r"keras"],
                "pytorch": [r"torch", r"pytorch", r"nn\.Module"],
                "scikit": [r"sklearn", r"scikit-learn"],
                "openai": [r"openai", r"gpt-", r"embeddings"],
            }
        }
        
        # Functionality patterns
        self.functionality_patterns = {
            "authentication": [
                r"auth", r"login", r"password", r"jwt", r"oauth", r"session"
            ],
            "api_server": [
                r"api", r"endpoint", r"route", r"rest", r"graphql", r"webhook"
            ],
            "data_processing": [
                r"pipeline", r"etl", r"transform", r"parse", r"analyze", r"process"
            ],
            "web_application": [
                r"frontend", r"backend", r"server", r"client", r"ui", r"interface"
            ],
            "cli_tool": [
                r"click", r"argparse", r"command", r"cli", r"terminal", r"console"
            ],
            "library_framework": [
                r"library", r"framework", r"sdk", r"package", r"module", r"import"
            ],
            "automation": [
                r"workflow", r"ci", r"cd", r"deploy", r"build", r"script"
            ],
            "monitoring": [
                r"logging", r"metrics", r"monitoring", r"alert", r"dashboard"
            ]
        }
    
    def analyze_repository_functionality(
        self, 
        git_analyzer: Any,
        commits: List[CommitInfo]
    ) -> Dict[str, Any]:
        """Analyze repository to determine its functionality and purpose."""
        
        # Get README content
        readme_content = self._get_readme_content(git_analyzer)
        
        # Analyze file structure and content
        file_analysis = self._analyze_file_structure(git_analyzer)
        
        # Detect technologies
        technologies = self._detect_technologies(file_analysis, commits)
        
        # Detect functionality patterns
        functionality = self._detect_functionality(file_analysis, commits, readme_content)
        
        # Generate summary
        if self.client and readme_content:
            ai_summary = self._generate_ai_summary(readme_content, file_analysis, commits)
        else:
            ai_summary = self._generate_rule_based_summary(
                readme_content, file_analysis, technologies, functionality
            )
        
        return {
            "summary": ai_summary,
            "technologies": technologies,
            "functionality_categories": functionality,
            "project_type": self._determine_project_type(file_analysis, functionality),
            "main_purpose": self._extract_main_purpose(readme_content, functionality),
            "key_components": self._identify_key_components(file_analysis)
        }
    
    def _get_readme_content(self, git_analyzer: Any) -> str:
        """Extract README content from repository."""
        try:
            if not git_analyzer.repo:
                return ""
            
            # Try different README file names
            readme_files = ["README.md", "README.rst", "README.txt", "README", "readme.md"]
            
            for readme_file in readme_files:
                try:
                    content = git_analyzer.get_file_content_at_commit(
                        readme_file, 
                        git_analyzer.repo.head.commit.hexsha
                    )
                    return content
                except FileNotFoundError:
                    continue
            
            return ""
        except Exception:
            return ""
    
    def _analyze_file_structure(self, git_analyzer: Any) -> Dict[str, Any]:
        """Analyze the file structure and get sample content."""
        try:
            if not git_analyzer.repo:
                return {}
            
            file_info = {
                "total_files": 0,
                "file_types": {},
                "directory_structure": set(),
                "key_files": [],
                "sample_content": {}
            }
            
            # Analyze repository structure
            for item in git_analyzer.repo.head.commit.tree.traverse():
                if item.type == "blob":  # It's a file
                    file_info["total_files"] += 1
                    
                    # Track file extensions
                    ext = Path(item.path).suffix.lower()
                    if ext:
                        file_info["file_types"][ext] = file_info["file_types"].get(ext, 0) + 1
                    
                    # Track directory structure
                    if "/" in item.path:
                        dir_name = item.path.split("/")[0]
                        file_info["directory_structure"].add(dir_name)
                    
                    # Identify key files
                    if any(key_file in item.path.lower() for key_file in [
                        "main", "app", "server", "index", "setup", "config", "__init__"
                    ]):
                        file_info["key_files"].append(item.path)
                    
                    # Sample content from important files (limit to avoid memory issues)
                    if (len(file_info["sample_content"]) < 10 and 
                        item.path.endswith((".py", ".js", ".ts", ".java", ".go", ".rs", ".cpp")) and
                        item.size < 10000):  # Only small files
                        try:
                            content = item.data_stream.read().decode("utf-8", errors="ignore")
                            file_info["sample_content"][item.path] = content[:1000]  # First 1000 chars
                        except Exception:
                            pass
            
            file_info["directory_structure"] = list(file_info["directory_structure"])
            return file_info
            
        except Exception:
            return {}
    
    def _detect_technologies(
        self, 
        file_analysis: Dict[str, Any], 
        commits: List[CommitInfo]
    ) -> Dict[str, List[str]]:
        """Detect technologies used in the repository."""
        detected_tech = {}
        
        # Combine all text to search
        search_content = ""
        
        # Add file paths
        if "key_files" in file_analysis:
            search_content += " ".join(file_analysis["key_files"])
        
        # Add sample content
        if "sample_content" in file_analysis:
            search_content += " ".join(file_analysis["sample_content"].values())
        
        # Add commit messages
        search_content += " ".join([commit.message for commit in commits[:50]])
        
        search_content = search_content.lower()
        
        # Check each technology category
        for category, technologies in self.tech_patterns.items():
            detected_tech[category] = []
            
            for tech_name, patterns in technologies.items():
                for pattern in patterns:
                    if re.search(pattern, search_content, re.IGNORECASE):
                        detected_tech[category].append(tech_name)
                        break
        
        # Remove empty categories
        return {k: v for k, v in detected_tech.items() if v}
    
    def _detect_functionality(
        self, 
        file_analysis: Dict[str, Any], 
        commits: List[CommitInfo],
        readme_content: str
    ) -> List[str]:
        """Detect main functionality categories."""
        detected_functions = []
        
        # Combine searchable content
        search_content = readme_content.lower()
        
        if "sample_content" in file_analysis:
            search_content += " ".join(file_analysis["sample_content"].values()).lower()
        
        search_content += " ".join([commit.message for commit in commits[:100]]).lower()
        
        # Check functionality patterns
        for func_name, patterns in self.functionality_patterns.items():
            score = 0
            for pattern in patterns:
                score += len(re.findall(pattern, search_content, re.IGNORECASE))
            
            if score > 2:  # Threshold for detection
                detected_functions.append(func_name)
        
        return detected_functions
    
    def _determine_project_type(
        self, 
        file_analysis: Dict[str, Any], 
        functionality: List[str]
    ) -> str:
        """Determine the primary project type."""
        file_types = file_analysis.get("file_types", {})
        
        # Check for web application indicators
        if any(func in functionality for func in ["web_application", "api_server"]):
            return "Web Application"
        
        # Check for CLI tool indicators
        if "cli_tool" in functionality:
            return "Command Line Tool"
        
        # Check for library/framework
        if "library_framework" in functionality:
            return "Library/Framework"
        
        # Check by file types
        if ".py" in file_types and file_types[".py"] > 10:
            return "Python Application"
        elif any(ext in file_types for ext in [".js", ".ts", ".jsx", ".tsx"]):
            return "JavaScript/TypeScript Application"
        elif ".java" in file_types:
            return "Java Application"
        elif ".go" in file_types:
            return "Go Application"
        elif ".rs" in file_types:
            return "Rust Application"
        
        return "Software Project"
    
    def _extract_main_purpose(self, readme_content: str, functionality: List[str]) -> str:
        """Extract the main purpose of the repository."""
        if readme_content:
            # Look for description in README
            lines = readme_content.split("\n")
            for i, line in enumerate(lines[:20]):  # Check first 20 lines
                line = line.strip()
                if line and not line.startswith("#") and len(line) > 20:
                    # This might be a description
                    return line[:200] + "..." if len(line) > 200 else line
        
        # Fallback to functionality-based description
        if functionality:
            primary_func = functionality[0].replace("_", " ").title()
            return f"A {primary_func} project"
        
        return "Software development project"
    
    def _identify_key_components(self, file_analysis: Dict[str, Any]) -> List[str]:
        """Identify key components/modules in the repository."""
        components = []
        
        directories = file_analysis.get("directory_structure", [])
        key_files = file_analysis.get("key_files", [])
        
        # Add main directories as components
        for directory in directories:
            if directory not in [".git", ".github", "node_modules", "__pycache__", ".pytest_cache"]:
                components.append(directory)
        
        # Add key files as components
        for file_path in key_files:
            if "/" in file_path:
                component = file_path.split("/")[0]
                if component not in components:
                    components.append(component)
            else:
                # Root level file
                name = Path(file_path).stem
                if name not in ["setup", "requirements", "package"]:
                    components.append(name)
        
        return components[:10]  # Limit to 10 key components
    
    def _generate_ai_summary(
        self, 
        readme_content: str, 
        file_analysis: Dict[str, Any],
        commits: List[CommitInfo]
    ) -> str:
        """Generate AI-powered repository summary."""
        if not self.client:
            return self._generate_rule_based_summary(readme_content, file_analysis, {}, [])
        
        # Prepare context
        recent_commits = [
            f"{commit.timestamp.strftime('%Y-%m-%d')}: {commit.message}"
            for commit in sorted(commits, key=lambda c: c.timestamp, reverse=True)[:10]
        ]
        
        prompt = f"""Analyze this repository and provide a concise summary of its functionality and purpose.

README content:
{readme_content[:2000]}

File structure:
- Total files: {file_analysis.get('total_files', 0)}
- File types: {file_analysis.get('file_types', {})}
- Main directories: {file_analysis.get('directory_structure', [])}
- Key files: {file_analysis.get('key_files', [])}

Recent commits:
{chr(10).join(recent_commits)}

Provide a 2-3 sentence summary that clearly explains:
1. What this repository/project does
2. Its main purpose or use case
3. Key technologies or approach used

Be concise and focus on functionality, not implementation details."""

        try:
            response = self.client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[{"role": "user", "content": prompt}],
                max_tokens=200,
                temperature=0.3
            )
            return response.choices[0].message.content or "Unable to generate summary"
        except Exception:
            return self._generate_rule_based_summary(readme_content, file_analysis, {}, [])
    
    def _generate_rule_based_summary(
        self, 
        readme_content: str, 
        file_analysis: Dict[str, Any],
        technologies: Dict[str, List[str]],
        functionality: List[str]
    ) -> str:
        """Generate rule-based summary when AI is not available."""
        # Extract first meaningful line from README
        purpose = self._extract_main_purpose(readme_content, functionality)
        
        # Determine project type
        project_type = self._determine_project_type(file_analysis, functionality)
        
        # Count files and languages
        total_files = file_analysis.get("total_files", 0)
        file_types = file_analysis.get("file_types", {})
        
        if file_types:
            main_language = max(file_types.items(), key=lambda x: x[1])[0]
            main_language = main_language.replace(".", "").upper()
        else:
            main_language = "Unknown"
        
        # Build summary
        summary = f"{purpose} "
        
        if project_type != "Software Project":
            summary += f"This is a {project_type.lower()} "
        
        summary += f"built primarily in {main_language}"
        
        if total_files > 0:
            summary += f" with {total_files} files"
        
        if file_analysis.get("directory_structure"):
            key_dirs = [d for d in file_analysis["directory_structure"] 
                       if d not in [".git", ".github", "node_modules"]][:3]
            if key_dirs:
                summary += f". Main components include: {', '.join(key_dirs)}"
        
        summary += "."
        
        return summary
    
    def get_technology_stack_summary(self, technologies: Dict[str, List[str]]) -> str:
        """Generate a readable technology stack summary."""
        if not technologies:
            return "Technology stack not clearly identifiable from repository analysis."
        
        stack_parts = []
        
        for category, techs in technologies.items():
            if techs:
                category_name = category.replace("_", " ").title()
                tech_list = ", ".join(techs)
                stack_parts.append(f"**{category_name}**: {tech_list}")
        
        return "\n".join(stack_parts) if stack_parts else "No specific technologies detected."
    
    def get_architecture_insights(self, file_analysis: Dict[str, Any]) -> List[str]:
        """Generate architecture insights from file structure."""
        insights = []
        
        directories = file_analysis.get("directory_structure", [])
        file_types = file_analysis.get("file_types", {})
        
        # Analyze directory structure
        if "src" in directories:
            insights.append("Follows standard source code organization with 'src' directory")
        
        if "tests" in directories or "test" in directories:
            insights.append("Includes dedicated testing infrastructure")
        
        if any(config_dir in directories for config_dir in ["config", "configs", "settings"]):
            insights.append("Uses configuration-driven architecture")
        
        if "docs" in directories or "documentation" in directories:
            insights.append("Well-documented with dedicated documentation")
        
        # Analyze file distribution
        if len(file_types) > 5:
            insights.append("Multi-language codebase with diverse file types")
        elif len(file_types) == 1:
            insights.append("Single-language focused project")
        
        # Check for common patterns
        if ".docker" in "\n".join(directories) or "Dockerfile" in file_analysis.get("key_files", []):
            insights.append("Containerized application ready for deployment")
        
        if any(ci_indicator in directories for ci_indicator in [".github", ".gitlab", ".circleci"]):
            insights.append("Automated CI/CD pipeline configured")
        
        return insights[:5]  # Limit to 5 key insights