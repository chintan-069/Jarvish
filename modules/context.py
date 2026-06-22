"""
Session context — tracks active app, last task, and conversation state.
Used to give the AI awareness of what the user is doing.
"""
import time
from typing import Optional, Dict, Any

from core.logger import logger


class SessionContext:
    """Tracks runtime context for smarter command handling."""

    def __init__(self):
        self.active_app: Optional[str] = None
        self.active_window_title: Optional[str] = None
        self.last_command: Optional[str] = None
        self.last_action: Optional[str] = None
        self.in_conversation: bool = False
        self.task_in_progress: bool = False
        self._history: list = []

    def refresh_active_window(self):
        """Update context from the currently focused window."""
        try:
            from modules.automation import automation
            window = automation.get_active_window()
            if window:
                title = (window.get('title') or '').lower()
                self.active_window_title = window.get('title', '')

                if 'visual studio code' in title or title.endswith(' - code'):
                    self.active_app = 'vscode'
                elif 'whatsapp' in title:
                    self.active_app = 'whatsapp'
                elif 'chrome' in title or 'edge' in title or 'firefox' in title:
                    self.active_app = 'browser'
                elif 'notepad' in title:
                    self.active_app = 'notepad'
                elif 'word' in title:
                    self.active_app = 'word'
                elif 'excel' in title:
                    self.active_app = 'excel'
                else:
                    self.active_app = title.split(' - ')[-1] if ' - ' in title else title or 'desktop'
        except Exception as e:
            logger.debug(f"Context refresh failed: {e}")

    def set_app(self, app_name: str):
        self.active_app = app_name.lower()
        self._history.append({'app': app_name, 'time': time.time()})

    def set_last_command(self, command: str):
        self.last_command = command
        self._history.append({'command': command[:200], 'time': time.time()})

    def set_last_action(self, action: str):
        self.last_action = action

    def start_task(self):
        self.task_in_progress = True

    def end_task(self):
        self.task_in_progress = False
        self.refresh_active_window()

    def get_context_for_prompt(self) -> str:
        """Build context string for AI system prompt."""
        self.refresh_active_window()
        parts = []
        if self.active_app:
            parts.append(f"Active application: {self.active_app}")
        if self.active_window_title:
            parts.append(f"Active window: {self.active_window_title}")
        if self.last_command:
            parts.append(f"Last user command: {self.last_command}")
        if self.in_conversation:
            parts.append("Voice session: ACTIVE (user may give follow-up commands without wake word)")

        hints = []
        if self.active_app == 'vscode':
            hints.append(
                "User is in VS Code — prefer vscode_* actions for coding tasks "
                "(open folder, write code, save, terminal)."
            )
        elif self.active_app == 'whatsapp':
            hints.append(
                "User is in WhatsApp — prefer whatsapp_send / whatsapp_send_file for messaging."
            )
        elif self.active_app == 'browser':
            hints.append(
                "User is in a browser — prefer browser_* actions for web tasks."
            )

        context = "\n".join(parts)
        if hints:
            context += "\nHints: " + " ".join(hints)
        return context or "No active context."

    def to_dict(self) -> Dict[str, Any]:
        return {
            'active_app': self.active_app,
            'active_window': self.active_window_title,
            'last_command': self.last_command,
            'in_conversation': self.in_conversation,
            'task_in_progress': self.task_in_progress,
        }


session_context = SessionContext()
