"""
Planner module for JARVIS.
Converts user requests into structured, executable plans.
"""
from typing import Dict, Any, List, Optional
import json
from core.logger import logger
from core.config import config


class Planner:
    """Planner class - translates user commands into structured lists of execution steps."""

    def __init__(self):
        pass

    def create_plan(self, user_request: str) -> List[Dict[str, Any]]:
        """Convert a user request into a structured list of plan steps."""
        logger.info(f"Generating plan for: {user_request}")
        
        # 1. Try LLM first if available
        from modules.ai_brain import ai_brain
        if ai_brain.client:
            try:
                prompt = f"""
Convert the following user request into a structured, step-by-step execution plan for an automation agent.
Each step should specify a clear description and map to one of our available actions if possible.

Request: "{user_request}"

Response format must be valid JSON:
{{
  "plan": [
    {{
      "step": 1,
      "description": "Step description",
      "suggested_action": "action_type_name",
      "params": {{ ... }}
    }}
  ]
}}
"""
                messages = [
                    {"role": "system", "content": "You are JARVIS Planner. Decompose requests into clear, ordered execution steps. Respond in JSON mode."},
                    {"role": "user", "content": prompt}
                ]
                raw_text, _ = ai_brain._call_llm(messages)
                data = json.loads(raw_text)
                if "plan" in data:
                    return data["plan"]
            except Exception as e:
                logger.warning(f"LLM planner failed: {e}. Falling back to rule-based planner.")
                
        # 2. Heuristic fallback
        return self._generate_rule_based_plan(user_request)

    def _generate_rule_based_plan(self, user_request: str) -> List[Dict[str, Any]]:
        """Decompose common patterns via rule-based heuristic fallback."""
        text = user_request.lower().strip()
        plan = []
        
        # Pattern: Login to X
        if "login to" in text:
            site = user_request.replace("Login to", "").replace("login to", "").strip()
            plan = [
                {"step": 1, "description": "Open browser", "suggested_action": "open_url", "params": {}},
                {"step": 2, "description": f"Navigate to {site}", "suggested_action": "browser_navigate", "params": {"url": site}},
                {"step": 3, "description": "Detect login fields on page", "suggested_action": "screen_analyze", "params": {}},
                {"step": 4, "description": "Enter username credentials", "suggested_action": "browser_fill", "params": {"selector": "input[type='email']", "text": "username"}},
                {"step": 5, "description": "Enter password credentials", "suggested_action": "browser_fill", "params": {"selector": "input[type='password']", "text": "password"}},
                {"step": 6, "description": "Click submit / login button", "suggested_action": "browser_click", "params": {"selector": "button[type='submit']"}},
                {"step": 7, "description": "Verify successful login status", "suggested_action": "screen_read", "params": {}}
            ]
        # Pattern: Send WhatsApp message
        elif "whatsapp" in text or "send message" in text:
            plan = [
                {"step": 1, "description": "Launch WhatsApp Desktop client", "suggested_action": "launch_app", "params": {"app_name": "whatsapp"}},
                {"step": 2, "description": "Locate and focus search bar", "suggested_action": "press_key", "params": {"key": "ctrl+f"}},
                {"step": 3, "description": "Search for contact name", "suggested_action": "type_text", "params": {"text": "Contact"}},
                {"step": 4, "description": "Select chat thread", "suggested_action": "press_key", "params": {"key": "enter"}},
                {"step": 5, "description": "Type message content", "suggested_action": "type_text", "params": {"text": "Hello"}},
                {"step": 6, "description": "Send message", "suggested_action": "press_key", "params": {"key": "enter"}}
            ]
        # Pattern: VS Code python coding
        elif "vscode" in text or "vs code" in text or "write code" in text:
            plan = [
                {"step": 1, "description": "Launch VS Code editor", "suggested_action": "launch_app", "params": {"app_name": "vscode"}},
                {"step": 2, "description": "Create new blank file", "suggested_action": "vscode_create_file", "params": {"filename": "app.py"}},
                {"step": 3, "description": "Generate and write code instructions", "suggested_action": "vscode_write_code", "params": {"description": "pyramid code", "language": "python"}},
                {"step": 4, "description": "Save code changes", "suggested_action": "vscode_save", "params": {}}
            ]
        else:
            plan = [
                {"step": 1, "description": f"Process request: {user_request}", "suggested_action": "unknown", "params": {}}
            ]
            
        return plan


planner = Planner()
