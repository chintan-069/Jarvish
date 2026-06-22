"""
Persistent Memory system for JARVIS.
Saves user preferences, project paths, credential references, and task history.
"""
import os
import json
from pathlib import Path
from typing import Any, Dict, List, Optional
from core.logger import logger


class MemorySystem:
    """MemorySystem class - reads, writes, searches, and deletes JSON memories."""

    def __init__(self, memory_file_path: Optional[str] = None):
        if memory_file_path is None:
            # Default to jarvis/data/memory.json
            self.memory_dir = Path(__file__).parent.parent / "data"
            self.memory_file = self.memory_dir / "memory.json"
        else:
            self.memory_file = Path(memory_file_path)
            self.memory_dir = self.memory_file.parent
            
        self._ensure_memory_file()

    def _ensure_memory_file(self):
        """Make sure the memory folder and JSON file exist."""
        try:
            self.memory_dir.mkdir(parents=True, exist_ok=True)
            if not self.memory_file.exists():
                with open(self.memory_file, 'w', encoding='utf-8') as f:
                    json.dump({
                        "user_preferences": {},
                        "project_paths": {},
                        "credentials_references": {},
                        "previous_tasks": [],
                        "general": {}
                    }, f, indent=4)
                logger.info(f"Initialized new memory file: {self.memory_file}")
        except Exception as e:
            logger.error(f"Failed to initialize memory file: {e}")

    def _read_memory(self) -> Dict[str, Any]:
        """Read all memories from file."""
        try:
            if not self.memory_file.exists():
                self._ensure_memory_file()
            with open(self.memory_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"Failed to read memory file: {e}")
            return {}

    def _write_memory(self, data: Dict[str, Any]) -> bool:
        """Write all memories back to file."""
        try:
            self.memory_dir.mkdir(parents=True, exist_ok=True)
            with open(self.memory_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=4)
            return True
        except Exception as e:
            logger.error(f"Failed to write memory file: {e}")
            return False

    def save_memory(self, key: str, value: Any, category: str = "general") -> bool:
        """Save a key-value pair under a specific category."""
        data = self._read_memory()
        if category not in data:
            data[category] = {}
            
        # If category is previous_tasks, keep it as a list and append
        if category == "previous_tasks":
            if not isinstance(data[category], list):
                data[category] = []
            data[category].append(value)
            # Limit history to last 50 tasks
            data[category] = data[category][-50:]
        else:
            if not isinstance(data[category], dict):
                data[category] = {}
            data[category][key] = value

        logger.info(f"Saved memory: Category={category}, Key={key}")
        return self._write_memory(data)

    def load_memory(self, key: str, category: str = "general", default: Any = None) -> Any:
        """Load value by key and category."""
        data = self._read_memory()
        cat_data = data.get(category, {})
        if isinstance(cat_data, dict):
            return cat_data.get(key, default)
        elif isinstance(cat_data, list) and category == "previous_tasks":
            # For tasks list, search matching keyword or return list
            if key:
                matches = [item for item in cat_data if key.lower() in str(item).lower()]
                return matches
            return cat_data
        return default

    def search_memory(self, query: str) -> Dict[str, Any]:
        """Search all memories matching query string."""
        data = self._read_memory()
        results = {}
        query = query.lower()

        for category, cat_content in data.items():
            if isinstance(cat_content, dict):
                for k, v in cat_content.items():
                    if query in k.lower() or query in str(v).lower():
                        if category not in results:
                            results[category] = {}
                        results[category][k] = v
            elif isinstance(cat_content, list):
                matched_items = []
                for item in cat_content:
                    if query in str(item).lower():
                        matched_items.append(item)
                if matched_items:
                    results[category] = matched_items
        return results

    def delete_memory(self, key: str, category: str = "general") -> bool:
        """Delete memory key from a category."""
        data = self._read_memory()
        if category in data:
            if isinstance(data[category], dict) and key in data[category]:
                del data[category][key]
                logger.info(f"Deleted memory: Category={category}, Key={key}")
                return self._write_memory(data)
            elif isinstance(data[category], list) and category == "previous_tasks":
                # Filter out matching items
                before_len = len(data[category])
                data[category] = [item for item in data[category] if key.lower() not in str(item).lower()]
                if len(data[category]) != before_len:
                    logger.info(f"Deleted task memory matching: {key}")
                    return self._write_memory(data)
        return False

    def get_all_context_summary(self) -> str:
        """Generate a text summary of memories for LLM system prompt context inclusion."""
        data = self._read_memory()
        parts = []
        
        pref = data.get("user_preferences", {})
        if pref:
            parts.append(f"User Preferences: {json.dumps(pref)}")
            
        paths = data.get("project_paths", {})
        if paths:
            parts.append(f"Project Paths: {json.dumps(paths)}")
            
        creds = data.get("credentials_references", {})
        if creds:
            parts.append(f"Credentials References: {json.dumps(creds)}")
            
        tasks = data.get("previous_tasks", [])
        if tasks:
            parts.append(f"Recent Previous Tasks: {', '.join(tasks[-5:])}")
            
        general = data.get("general", {})
        if general:
            parts.append(f"General Memories: {json.dumps(general)}")
            
        return "\n".join(parts) if parts else "No persistent memories saved yet."


# Global instance
memory_system = MemorySystem()
