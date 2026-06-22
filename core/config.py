"""
Configuration management for JARVIS.
Loads settings from YAML with environment variable substitution.
"""
import os
import yaml
from pathlib import Path
from typing import Any, Dict, Optional
from dotenv import load_dotenv

# Load .env file if exists in the project root and override existing environment vars
dotenv_path = Path(__file__).parent.parent / '.env'
load_dotenv(dotenv_path=dotenv_path, override=True)

class Config:
    _instance: Optional['Config'] = None
    _settings: Dict[str, Any] = {}
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._load_config()
        return cls._instance
    
    def _load_config(self):
        """Load configuration from YAML files."""
        config_dir = Path(__file__).parent.parent / "config"
        
        # Load base settings
        base_path = config_dir / "settings.yaml"
        if base_path.exists():
            with open(base_path, 'r') as f:
                self._settings = yaml.safe_load(f) or {}
        
        # Load local overrides (gitignored)
        local_path = config_dir / "local.yaml"
        if local_path.exists():
            with open(local_path, 'r') as f:
                local_settings = yaml.safe_load(f) or {}
                self._deep_merge(self._settings, local_settings)
        
        # Substitute environment variables
        self._settings = self._substitute_env_vars(self._settings)
    
    def _deep_merge(self, base: dict, override: dict):
        """Recursively merge override into base."""
        for key, value in override.items():
            if key in base and isinstance(base[key], dict) and isinstance(value, dict):
                self._deep_merge(base[key], value)
            else:
                base[key] = value
    
    def _substitute_env_vars(self, obj: Any) -> Any:
        """Recursively substitute ${VAR} or $VAR with environment variables."""
        if isinstance(obj, str):
            # Handle ${VAR} format
            import re
            def replace(match):
                var_name = match.group(1)
                return os.environ.get(var_name, match.group(0))
            return re.sub(r'\$\{([^}]+)\}', replace, obj)
        elif isinstance(obj, dict):
            return {k: self._substitute_env_vars(v) for k, v in obj.items()}
        elif isinstance(obj, list):
            return [self._substitute_env_vars(item) for item in obj]
        return obj
    
    def get(self, key: str, default: Any = None) -> Any:
        """Get config value using dot notation (e.g., 'voice.rate')."""
        keys = key.split('.')
        value = self._settings
        for k in keys:
            if isinstance(value, dict):
                value = value.get(k)
            else:
                return default
            if value is None:
                return default
        return value
    
    def __getattr__(self, name: str) -> Any:
        return self.get(name)


# Global config instance
config = Config()