"""
WhatsApp Desktop automation — search contacts, send messages and files.
"""
import os
import time
from typing import Optional, Dict, Any
from pathlib import Path

from core.logger import logger
from modules.automation import automation


class WhatsAppHandler:
    """Automate WhatsApp Desktop on Windows."""

    WHATSAPP_PATHS = [
        os.path.expandvars(r'%LOCALAPPDATA%\WhatsApp\WhatsApp.exe'),
        os.path.expandvars(r'%LOCALAPPDATA%\Programs\WhatsApp\WhatsApp.exe'),
        r'C:\Program Files\WindowsApps\WhatsAppDesktop_*',
    ]

    def _ensure_whatsapp(self) -> bool:
        """Launch and focus WhatsApp Desktop."""
        apps = automation.find_apps('whatsapp')
        if apps:
            automation.focus_app('whatsapp')
            time.sleep(0.8)
            return True

        for path in self.WHATSAPP_PATHS:
            expanded = os.path.expandvars(path)
            if '*' in expanded:
                import glob
                matches = glob.glob(expanded)
                for m in matches:
                    if os.path.exists(m):
                        os.startfile(m)
                        time.sleep(3)
                        automation.focus_app('whatsapp')
                        return True
            elif os.path.exists(expanded):
                os.startfile(expanded)
                time.sleep(3)
                automation.focus_app('whatsapp')
                return True

        # Fallback: try launching by name
        if automation.launch_app('whatsapp'):
            time.sleep(3)
            automation.focus_app('whatsapp')
            return True

        logger.error("WhatsApp Desktop not found. Install from Microsoft Store.")
        return False

    def search_contact(self, contact_name: str) -> Dict[str, Any]:
        """Search for a contact in WhatsApp."""
        if not self._ensure_whatsapp():
            return {'success': False, 'error': 'WhatsApp not available'}

        try:
            time.sleep(0.5)
            # WhatsApp Desktop: Ctrl+F opens search / new chat search
            automation.hotkey('ctrl', 'f')
            time.sleep(0.8)
            automation.hotkey('ctrl', 'a')
            time.sleep(0.1)
            automation.type_text(contact_name, interval=0.03)
            time.sleep(1.5)
            automation.press_key('enter')
            time.sleep(1)
            return {'success': True, 'contact': contact_name}
        except Exception as e:
            logger.error(f"WhatsApp search failed: {e}")
            return {'success': False, 'error': str(e)}

    def send_message(self, contact_name: str, message: str) -> Dict[str, Any]:
        """Search contact and send a text message."""
        if not automation._confirm("send WhatsApp message to " + contact_name, message):
            return {'success': False, 'error': 'Action cancelled by user safety check'}

        result = self.search_contact(contact_name)
        if not result.get('success'):
            return result

        try:
            time.sleep(0.5)
            automation.type_text(message, interval=0.02)
            time.sleep(0.3)
            automation.press_key('enter')
            logger.info(f"WhatsApp message sent to {contact_name}")
            return {'success': True, 'contact': contact_name, 'message': message}
        except Exception as e:
            logger.error(f"WhatsApp send failed: {e}")
            return {'success': False, 'error': str(e)}

    def send_file(self, contact_name: str, file_path: str, message: str = "") -> Dict[str, Any]:
        """Send a file (and optional caption) to a contact."""
        if not automation._confirm(f"send WhatsApp file '{file_path}' to " + contact_name, message):
            return {'success': False, 'error': 'Action cancelled by user safety check'}

        path = Path(file_path).expanduser().resolve()
        if not path.exists():
            return {'success': False, 'error': f'File not found: {path}'}

        result = self.search_contact(contact_name)
        if not result.get('success'):
            return result

        try:
            time.sleep(0.5)
            # Attach file: click paperclip area or use attach shortcut
            # WhatsApp Desktop attach is usually top-right of chat input
            automation.hotkey('ctrl', 'shift', 'u')
            time.sleep(1)

            # Windows file dialog — type full path
            automation.type_text(str(path), interval=0.02)
            time.sleep(0.3)
            automation.press_key('enter')
            time.sleep(1.5)

            if message:
                automation.type_text(message, interval=0.02)
                time.sleep(0.3)

            automation.press_key('enter')
            logger.info(f"WhatsApp file sent to {contact_name}: {path}")
            return {'success': True, 'contact': contact_name, 'file': str(path)}
        except Exception as e:
            # Fallback: copy file path to clipboard and paste in chat
            try:
                automation.set_clipboard(str(path))
                automation.hotkey('ctrl', 'v')
                time.sleep(0.5)
                if message:
                    automation.press_key('enter')
                    automation.type_text(message)
                automation.press_key('enter')
                return {'success': True, 'contact': contact_name, 'file': str(path), 'method': 'paste'}
            except Exception as e2:
                logger.error(f"WhatsApp file send failed: {e}, fallback: {e2}")
                return {'success': False, 'error': str(e)}


whatsapp_handler = WhatsAppHandler()
