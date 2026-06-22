"""
VS Code voice automation handler.
Provides voice commands for VS Code operations: create files, open folders,
open terminals, and generate code via AI.
"""
import re
import time
import os
import subprocess
import shutil
from typing import Optional, Dict, Any, List
from pathlib import Path

from core.config import config
from core.logger import logger
from modules.automation import automation
from modules.voice import voice


class VSCodeHandler:
    """Handle VS Code-specific voice commands."""
    
    def __init__(self):
        self.vscode_patterns = self._build_vscode_patterns()
        self.code_templates = self._build_code_templates()
    
    def _build_vscode_patterns(self) -> List[tuple]:
        """Build regex patterns for VS Code commands."""
        patterns = [
            # File operations
            (r'^(?:make|create|new)\s+(?:file|document)\s+(?:named\s+)?(.+?)(?:\s+in\s+(.+))?$', 'create_file_in_vscode'),
            (r'^(?:open|load)\s+(?:folder|directory|project)\s+(.+)$', 'open_folder'),
            (r'^(?:in\s+)?vscode\s+open\s+(?:folder|directory|project)\s+(.+)$', 'open_folder'),
            (r'^(?:open\s+)?(?:folder|directory|project)\s+(.+)\s+in\s+vscode$', 'open_folder'),
            (r'^(?:open)\s+(?:file|document)\s+(.+)$', 'open_file'),
            
            # Terminal & workspace
            (r'^(?:open|show)\s+terminal$', 'open_terminal'),
            (r'^(?:open|show)\s+(?:new\s+)?terminal\s+in\s+(.+)$', 'open_terminal_in_path'),
            (r'^(?:open|expand)\s+(?:sidebar|explorer)$', 'open_sidebar'),
            (r'^(?:close|hide)\s+(?:sidebar|explorer)$', 'close_sidebar'),
            
            # Code generation
            (r'^write\s+(?:code|function|class|script)\s+(?:for\s+)?(.+?)(?:\s+in\s+([a-z]+))?$', 'write_code'),
            (r'^generate\s+(?:code\s+)?(?:for\s+)?(.+?)(?:\s+language\s+([a-z]+))?$', 'generate_code'),
            (r'^(?:add|insert)\s+code\s+(?:for\s+)?(.+)$', 'write_code'),
            
            # Editing
            (r'^format(?:\s+code)?$', 'format_code'),
            (r'^(?:save|commit)\s+(?:file|document)$', 'save_file'),
            (r'^(?:undo|redo)$', 'undo_redo'),
            
            # Navigation
            (r'^(?:go\s+to|navigate\s+to)\s+line\s+(\d+)$', 'go_to_line'),
            (r'^(?:search|find)\s+(.+)$', 'search_in_files'),
            (r'^(?:replace)\s+(.+)\s+with\s+(.+)$', 'replace_in_files'),
        ]
        
        compiled = []
        for pattern, action in patterns:
            compiled.append((re.compile(pattern, re.IGNORECASE), action))
        
        return compiled
    
    def _build_code_templates(self) -> Dict[str, Dict[str, str]]:
        """Build code generation templates."""
        return {
            'pyramid': {
                'python': '''# Pyramid pattern
rows = 5
for i in range(1, rows + 1):
    print(' ' * (rows - i) + '*' * i)''',
                'javascript': '''// Pyramid pattern
const rows = 5;
for (let i = 1; i <= rows; i++) {
    console.log(' '.repeat(rows - i) + '*'.repeat(i));
}''',
                'java': '''// Pyramid pattern
int rows = 5;
for (int i = 1; i <= rows; i++) {
    for (int j = 0; j < rows - i; j++) System.out.print(" ");
    for (int j = 0; j < i; j++) System.out.print("*");
    System.out.println();
}''',
            },
            'fibonacci': {
                'python': '''# Fibonacci sequence
def fibonacci(n):
    a, b = 0, 1
    for _ in range(n):
        print(a, end=' ')
        a, b = b, a + b

fibonacci(10)''',
                'javascript': '''// Fibonacci sequence
function fibonacci(n) {
    let a = 0, b = 1;
    for (let i = 0; i < n; i++) {
        console.log(a);
        [a, b] = [b, a + b];
    }
}
fibonacci(10);''',
            },
            'sorting': {
                'python': '''# Bubble sort
def bubble_sort(arr):
    n = len(arr)
    for i in range(n):
        for j in range(0, n - i - 1):
            if arr[j] > arr[j + 1]:
                arr[j], arr[j + 1] = arr[j + 1], arr[j]
    return arr

arr = [64, 34, 25, 12, 22, 11, 90]
print(bubble_sort(arr))''',
                'javascript': '''// Bubble sort
function bubbleSort(arr) {
    const n = arr.length;
    for (let i = 0; i < n; i++) {
        for (let j = 0; j < n - i - 1; j++) {
            if (arr[j] > arr[j + 1]) {
                [arr[j], arr[j + 1]] = [arr[j + 1], arr[j]];
            }
        }
    }
    return arr;
}
console.log(bubbleSort([64, 34, 25, 12, 22, 11, 90]));''',
            },
            'hello_world': {
                'python': 'print("Hello, World!")',
                'javascript': 'console.log("Hello, World!");',
                'java': 'System.out.println("Hello, World!");',
                'cpp': '#include <iostream>\nint main() {\n    std::cout << "Hello, World!" << std::endl;\n    return 0;\n}',
                'c': '#include <stdio.h>\nint main() {\n    printf("Hello, World!");\\n");\n    return 0;\n}',
            },
        }
    
    def is_vscode_active(self) -> bool:
        """Check if VS Code is the active window."""
        try:
            apps = automation.find_apps('vscode')
            if not apps:
                return False
            # Check if first match is active (has focus)
            active = automation.get_active_window()
            if active and 'code' in active.get('title', '').lower():
                return True
            return False
        except Exception as e:
            logger.warning(f"Error checking VS Code active: {e}")
            return False
    
    def parse_command(self, text: str) -> Optional[tuple]:
        """Parse VS Code-specific command."""
        for pattern, action in self.vscode_patterns:
            match = pattern.match(text)
            if match:
                return (action, match.groups())
        return None
    
    def execute(self, action: str, params: tuple) -> Dict[str, Any]:
        """Execute VS Code command."""
        try:
            # Ensure VS Code is active
            if not self.is_vscode_active():
                automation.launch_app('vscode')
                time.sleep(1)
                automation.focus_app('vscode')
                time.sleep(0.5)
            
            if action == 'create_file_in_vscode':
                return self._create_file(params[0], params[1] if len(params) > 1 else None)
            
            elif action == 'open_folder':
                return self._open_folder(params[0] if params else None)
            
            elif action == 'open_file':
                return self._open_file(params[0] if params else None)
            
            elif action == 'open_terminal':
                return self._open_terminal(params[0] if params else None)
            
            elif action == 'open_terminal_in_path':
                return self._open_terminal(params[0] if params else None)
            
            elif action == 'open_sidebar':
                return self._toggle_sidebar(True)
            
            elif action == 'close_sidebar':
                return self._toggle_sidebar(False)
            
            elif action == 'write_code' or action == 'generate_code':
                description = params[0] if params else 'hello world'
                language = params[1] if len(params) > 1 and params[1] else 'python'
                return self._generate_and_insert_code(description, language)
            
            elif action == 'format_code':
                return self._format_code()
            
            elif action == 'save_file':
                return self._save_file()
            
            elif action == 'go_to_line':
                line_num = int(params[0]) if params else 1
                return self._go_to_line(line_num)
            
            elif action == 'search_in_files':
                return self._search_in_files(params[0] if params else '')
            
            else:
                return {'success': False, 'error': f'Unknown action: {action}'}
        
        except Exception as e:
            logger.error(f"VS Code handler error: {e}")
            return {'success': False, 'error': str(e)}
    
    def _create_file(self, filename: str, folder: Optional[str] = None) -> Dict[str, Any]:
        """Create a new file in VS Code."""
        try:
            # Use Ctrl+N for new file
            automation.hotkey('ctrl', 'n')
            time.sleep(0.3)
            
            # Type filename
            automation.type_text(filename)
            time.sleep(0.2)
            
            voice.say(f"Created file {filename}", blocking=False)
            logger.info(f"Created file in VS Code: {filename}")
            return {'success': True, 'file': filename}
        
        except Exception as e:
            logger.error(f"Failed to create file: {e}")
            return {'success': False, 'error': str(e)}
    
    def _open_folder(self, folder_path: str) -> Dict[str, Any]:
        """Open a folder in VS Code."""
        try:
            if not folder_path:
                return {'success': False, 'error': 'No folder specified'}

            folder_path = os.path.expandvars(folder_path.strip())
            if not os.path.isabs(folder_path):
                folder_path = str(Path.home() / folder_path)

            # Prefer CLI — most reliable
            code_cli = shutil.which('code')
            if code_cli:
                subprocess.Popen([code_cli, folder_path], start_new_session=True)
            else:
                vscode_exe = os.path.expandvars(
                    r'C:\Users\%USERNAME%\AppData\Local\Programs\Microsoft VS Code\Code.exe'
                )
                if os.path.exists(vscode_exe):
                    subprocess.Popen([vscode_exe, folder_path], start_new_session=True)
                else:
                    automation.hotkey('ctrl', 'k')
                    time.sleep(0.2)
                    automation.hotkey('ctrl', 'o')
                    time.sleep(0.5)
                    automation.type_text(folder_path)
                    time.sleep(0.3)
                    automation.press_key('enter')

            time.sleep(1.5)
            automation.focus_app('vscode')
            voice.say(f"Opened folder {folder_path}", blocking=False)
            logger.info(f"Opened folder in VS Code: {folder_path}")
            return {'success': True, 'folder': folder_path}

        except Exception as e:
            logger.error(f"Failed to open folder: {e}")
            return {'success': False, 'error': str(e)}
    
    def _open_file(self, file_path: str) -> Dict[str, Any]:
        """Open a file in VS Code."""
        try:
            if not file_path:
                return {'success': False, 'error': 'No file specified'}
            
            file_path = os.path.expandvars(file_path)
            
            # Ctrl+P opens quick file picker
            automation.hotkey('ctrl', 'p')
            time.sleep(0.3)
            
            # Type filename (relative path works in quick picker)
            automation.type_text(file_path)
            time.sleep(0.3)
            automation.press_key('enter')
            
            voice.say(f"Opened {file_path}", blocking=False)
            logger.info(f"Opened file: {file_path}")
            return {'success': True, 'file': file_path}
        
        except Exception as e:
            logger.error(f"Failed to open file: {e}")
            return {'success': False, 'error': str(e)}
    
    def _open_terminal(self, path: Optional[str] = None) -> Dict[str, Any]:
        """Open terminal in VS Code."""
        try:
            # Ctrl+` toggles integrated terminal
            automation.hotkey('ctrl', 'grave')
            time.sleep(0.5)
            
            voice.say("Opened terminal", blocking=False)
            logger.info("Opened VS Code terminal")
            return {'success': True}
        
        except Exception as e:
            logger.error(f"Failed to open terminal: {e}")
            return {'success': False, 'error': str(e)}
    
    def _toggle_sidebar(self, show: bool) -> Dict[str, Any]:
        """Toggle VS Code sidebar."""
        try:
            # Ctrl+B toggles sidebar
            automation.hotkey('ctrl', 'b')
            time.sleep(0.3)
            
            action = "Opened" if show else "Closed"
            voice.say(f"{action} sidebar", blocking=False)
            return {'success': True}
        
        except Exception as e:
            logger.error(f"Failed to toggle sidebar: {e}")
            return {'success': False, 'error': str(e)}
    
    def _generate_and_insert_code(self, description: str, language: str = 'python') -> Dict[str, Any]:
        """Generate code via AI and insert into VS Code."""
        try:
            # First try to match template
            code = self._get_code_template(description, language)
            
            if not code:
                # Fall back to AI generation
                from modules.ai_brain import ai_brain
                
                if not getattr(ai_brain, 'client', None):
                    logger.warning("AI not configured, using template fallback")
                    voice.say("AI is not configured. Using code template.", blocking=False)
                    code = self.code_templates.get('hello_world', {}).get(language, '')
                else:
                    try:
                        prompt = f"Generate a single, complete {language} code snippet for: {description}. Return only the code, no explanations."
                        response = ai_brain.process(prompt)
                        code = response.text if response.text else ''
                        
                        if not code or len(code) < 5:
                            logger.warning("AI returned empty code, using template")
                            code = self.code_templates.get('hello_world', {}).get(language, '')
                    
                    except Exception as ai_err:
                        logger.warning(f"AI generation failed: {ai_err}, using template")
                        voice.say("AI connection failed. Using code template.", blocking=False)
                        code = self.code_templates.get('hello_world', {}).get(language, '')
            
            if not code:
                logger.error("No code available to insert")
                return {'success': False, 'error': 'No code generated'}
            
            # Insert code at cursor
            automation.type_text(code)
            time.sleep(0.3)
            
            voice.say(f"Inserted {language} code for {description}", blocking=False)
            logger.info(f"Generated and inserted {language} code: {description}")
            return {'success': True, 'code': code, 'description': description}
        
        except Exception as e:
            logger.error(f"Failed to generate/insert code: {e}")
            return {'success': False, 'error': str(e)}
    
    def _get_code_template(self, description: str, language: str) -> Optional[str]:
        """Get matching code template by description."""
        description_lower = description.lower()
        language_lower = language.lower()
        
        for template_name, templates in self.code_templates.items():
            if template_name in description_lower:
                return templates.get(language_lower, templates.get('python', ''))
        
        return None
    
    def _format_code(self) -> Dict[str, Any]:
        """Format code using VS Code formatter."""
        try:
            # Alt+Shift+F formats document
            automation.hotkey('alt', 'shift', 'f')
            time.sleep(0.5)
            
            voice.say("Formatted code", blocking=False)
            logger.info("Formatted code in VS Code")
            return {'success': True}
        
        except Exception as e:
            logger.error(f"Failed to format code: {e}")
            return {'success': False, 'error': str(e)}
    
    def _save_file(self) -> Dict[str, Any]:
        """Save file."""
        try:
            automation.hotkey('ctrl', 's')
            time.sleep(0.3)
            
            voice.say("File saved", blocking=False)
            logger.info("Saved file in VS Code")
            return {'success': True}
        
        except Exception as e:
            logger.error(f"Failed to save file: {e}")
            return {'success': False, 'error': str(e)}
    
    def _go_to_line(self, line_num: int) -> Dict[str, Any]:
        """Go to specific line number."""
        try:
            # Ctrl+G opens "Go to Line" dialog
            automation.hotkey('ctrl', 'g')
            time.sleep(0.3)
            
            automation.type_text(str(line_num))
            time.sleep(0.2)
            automation.press_key('enter')
            
            voice.say(f"Went to line {line_num}", blocking=False)
            logger.info(f"Went to line {line_num}")
            return {'success': True}
        
        except Exception as e:
            logger.error(f"Failed to go to line: {e}")
            return {'success': False, 'error': str(e)}
    
    def _search_in_files(self, query: str) -> Dict[str, Any]:
        """Search in files across project."""
        try:
            # Ctrl+Shift+F opens find across files
            automation.hotkey('ctrl', 'shift', 'f')
            time.sleep(0.3)
            
            automation.type_text(query)
            time.sleep(0.3)
            
            voice.say(f"Searching for {query}", blocking=False)
            logger.info(f"Searched for: {query}")
            return {'success': True}
        
        except Exception as e:
            logger.error(f"Failed to search: {e}")
            return {'success': False, 'error': str(e)}


# Global VS Code handler instance
vscode_handler = VSCodeHandler()
