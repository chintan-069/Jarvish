"""
Tool Router module for JARVIS.
Maps user intent to specific modules (WhatsApp, VS Code, Browser, or Desktop Automation)
and handles executing them.
"""
from typing import Dict, Any, Tuple, Optional
from core.logger import logger


class ToolRouter:
    """ToolRouter - determines the target module for user inputs and runs the correct actions."""

    def __init__(self):
        pass

    def match_module(self, user_input: str) -> str:
        """Map user intent to module name: 'whatsapp', 'vscode', 'browser', or 'desktop'."""
        text = user_input.lower().strip()
        
        # WhatsApp intent
        whatsapp_keywords = ["whatsapp", "send message", "send text", "message sarah", "whatsapp send"]
        if any(kw in text for kw in whatsapp_keywords):
            return "whatsapp"
            
        # VS Code intent
        vscode_keywords = ["vscode", "vs code", "write code", "create file in vscode", "save file", "open folder"]
        if any(kw in text for kw in vscode_keywords):
            return "vscode"
            
        # Browser intent
        browser_keywords = ["browser", "chrome", "firefox", "edge", "login to", "navigate", "open url", "http"]
        if any(kw in text for kw in browser_keywords):
            return "browser"
            
        # Default system automation
        return "desktop"

    def execute_route(self, module: str, action: str, params: tuple) -> Dict[str, Any]:
        """Execute a matched module action with params."""
        logger.info(f"Routing intent: Module={module}, Action={action}")
        try:
            if module == "whatsapp":
                from modules.whatsapp_handler import whatsapp_handler
                method = getattr(whatsapp_handler, action, None)
                if method:
                    return method(*params)
                return {"success": False, "error": f"Action {action} not found on whatsapp_handler"}
                
            elif module == "vscode":
                from modules.vscode_handler import vscode_handler
                return vscode_handler.execute(action, params)
                
            elif module == "browser":
                from modules.browser_automation import browser
                method = getattr(browser, action, None)
                if method:
                    return method(*params)
                return {"success": False, "error": f"Action {action} not found on browser_automation"}
                
            elif module == "desktop":
                from modules.automation import automation
                method = getattr(automation, action, None)
                if method:
                    return method(*params)
                return {"success": False, "error": f"Action {action} not found on automation"}
                
            else:
                return {"success": False, "error": f"Unknown module: {module}"}
        except Exception as e:
            logger.error(f"Routing execution failed: {e}")
            return {"success": False, "error": str(e)}


tool_router = ToolRouter()
