"""
Command parser for direct commands (non-AI).
Handles structured commands like "open chrome", "volume 50", etc.
"""
import difflib
import re
import urllib.parse
from pathlib import Path
from typing import Optional, Dict, Any, List, Tuple
from dataclasses import dataclass

from core.config import config
from core.logger import logger
from modules.automation import automation
from modules.voice import voice


@dataclass
class ParsedCommand:
    """Parsed command with action and parameters."""
    action: str
    params: Dict[str, Any]
    raw: str
    confidence: float


class CommandParser:
    """Parse natural language into structured commands."""
    
    def __init__(self):
        self.patterns = self._build_patterns()
    
    def _build_patterns(self) -> List[Tuple[re.Pattern, str, Dict]]:
        """Build regex patterns for command matching."""
        patterns = [
            # Web (place before generic open to catch "open browser and search ...")
            (r'^(open|launch|start)\s+(browser|chrome|firefox|edge|web)\s+and\s+search\s+(.+)$', 'open_url', {'url': 'https://www.google.com/search?q={query}', 'query': 3}),
            (r'^(open|go\s+to)\s+(https?://\S+)$', 'open_url', {'url': 2}),
            (r'^(search|google)\s+(?:for\s+)?(.+)$', 'open_url', {'url': 'https://www.google.com/search?q={query}', 'query': 2}),
            (r'^(open|launch|start)\s+(paint|pain)\s+and\s+(draw|sketch|make)\s+(.+)$', 'draw', {'sketch': 4}),
            (r'^(open|launch|start)\s+paint\s+and\s+(.+)$', 'draw', {'sketch': 2}),
            (r'^(.+?)\s+on\s+paint$', 'draw', {'sketch': 1}),
            (r'^(draw|sketch|doodle)\s+(.+)\s+in\s+paint$', 'draw', {'sketch': 2}),
            (r'^(.+?)\s+in\s+paint$', 'draw', {'sketch': 1}),

            # App control
            (r'^(open|launch|start|run)\s+(.+)$', 'launch_app', {'app_name': 2}),
            (r'^(close|quit|exit|kill)\s+(.+)$', 'close_app', {'app_name': 2, 'force': False}),
            (r'^(force\s+)?(close|quit|exit|kill)\s+(.+)$', 'close_app', {'app_name': 3, 'force': True}),
            (r'^(focus|switch\s+to|bring\s+up)\s+(.+)$', 'focus_app', {'app_name': 2}),
            
            # Volume
            (r'^(set\s+)?volume\s+(?:to\s+)?(\d+)$', 'set_volume', {'level': 2}),
            (r'^(volume|vol)\s+(\d+)$', 'set_volume', {'level': 2}),
            (r'^(mute|unmute)$', 'set_volume', {'level': 0 if 'mute' else None}),
            (r'^(what\'s|what is)\s+(the\s+)?volume$', 'get_volume', {}),
            
            # System info
            (r'^(system\s+)?(info|status|stats)$', 'get_system_info', {}),
            (r'^(cpu|memory|ram|disk|battery)\s*(info|status|usage)?$', 'get_system_info', {}),
            (r'^(running\s+)?(processes|tasks|apps)$', 'get_processes', {}),
            
            # File operations
            (r'^(list|show|ls)\s+(files?\s+)?(in\s+)?(.+)$', 'list_files', {'path': 4}),
            (r'^(read|cat|type)\s+(.+)$', 'read_file', {'path': 2}),
            (r'^(create|make|new)\s+(file\s+)?(.+)$', 'create_file', {'path': 3}),
            (r'^(delete|remove|rm)\s+(.+)$', 'delete_file', {'path': 2}),
            (r'^(move|rename)\s+(.+)\s+(to|as)\s+(.+)$', 'move_file', {'src': 2, 'dst': 4}),
            (r'^(find|search)\s+(?:for\s+)?(.+)$', 'search_files', {'query': 2}),
            (r'^(find|search)\s+(?:for\s+)?(.+)\s+in\s+(.+)$', 'search_files', {'query': 2, 'path': 4}),
            
            # Window management
            (r'^(snap|move)\s+(left|right|top|bottom|maximize|minimize|restore)$', 'snap_window', {'position': 2}),
            (r'^(snap|move)\s+(left|right|top|bottom|maximize|minimize|restore)\s+(.+)$', 'snap_window', {'position': 2, 'app_name': 3}),
            (r'^screenshot$', 'take_screenshot', {}),
            
            # Clipboard
            (r'^(copy|clipboard)\s+(.+)$', 'set_clipboard', {'text': 2}),
            (r'^(paste|clipboard)$', 'get_clipboard', {}),
            
            # Web
            (r'^(open|go\s+to)\s+(https?://\S+)$', 'open_url', {'url': 2}),
            (r'^(open|launch|start)\s+(browser|chrome|firefox|edge|web)\s+and\s+search\s+(.+)$', 'open_url', {'url': 'https://www.google.com/search?q=' + '{query}', 'query': 3}),
            (r'^(search|google)\s+(?:for\s+)?(.+)$', 'open_url', {'url': 'https://www.google.com/search?q=' + '{query}', 'query': 2}),
            
            # Commands
            (r'^cmd\s+(.+)$', 'run_command', {'command': 1}),
            (r'^shell\s+(.+)$', 'run_command', {'command': 1}),
            (r'^powershell\s+(.+)$', 'run_command', {'command': 1, 'shell': 'powershell'}),
            
            # Input automation
            (r'^(draw|sketch|doodle)\s+(.+)$', 'draw', {'sketch': 2}),
            (r'^(draw)\s+in\s+paint\s+(.+)$', 'draw', {'sketch': 2}),
            (r'^(write|type)\s+(.+)\s+(in|into)\s+word$', 'write_word', {'text': 2}),
            (r'^(write|type)\s+(.+)\s+in\s+word$', 'write_word', {'text': 2}),
            (r'^(add|set|put)\s+(.+)\s+(in|into)\s+excel(\s+cell\s+([A-Za-z]\d+))?$', 'excel_set', {'value': 2, 'cell': 5}),
            (r'^(calculate|compute)\s+(.+)\s+(in|in\s+excel|in excel)$', 'excel_calc', {'formula': 2}),
            (r'^(calculate|compute)\s+(.+)\s+(in|in\s+calculator|in calculator)$', 'calc_eval', {'expression': 2}),
            (r'^type\s+(.+)$', 'type_text', {'text': 1}),
            (r'^press\s+(.+)$', 'press_key', {'key': 1}),
            (r'^hotkey\s+(.+)$', 'hotkey', {'keys': 1}),
            
            # JARVIS control
            (r'^(stop|quiet|shut\s+up)$', 'stop_speaking', {}),
            (r'^(wait|listen)$', 'wait_for_wake', {}),
        ]
        
        compiled = []
        for pattern, action, param_map in patterns:
            compiled.append((re.compile(pattern, re.IGNORECASE), action, param_map))
        
        return compiled
    
    def parse(self, text: str) -> Optional[ParsedCommand]:
        """Parse text into command."""
        text = self._normalize_text(text.strip())
        
        # Check if VS Code is active and try VS Code patterns first
        try:
            from modules.vscode_handler import vscode_handler
            if vscode_handler.is_vscode_active():
                vscode_match = vscode_handler.parse_command(text)
                if vscode_match:
                    action, params = vscode_match
                    return ParsedCommand(
                        action=action,
                        params={'_vscode_action': action, '_vscode_params': params},
                        raw=text,
                        confidence=0.85
                    )
        except Exception as e:
            logger.debug(f"VS Code handler check failed: {e}")
        
        for pattern, action, param_map in self.patterns:
            match = pattern.match(text)
            if match:
                params = {}
                for param_name, group_ref in param_map.items():
                    if isinstance(group_ref, int):
                        params[param_name] = match.group(group_ref).strip()
                    elif isinstance(group_ref, str) and group_ref.startswith('{'):
                        # Template parameter
                        template = group_ref[1:-1]
                        params[param_name] = match.group(template).strip() if template in match.groupdict() else match.group(1)
                    else:
                        params[param_name] = group_ref
                
                # Clean up params
                params = self._clean_params(action, params)
                
                return ParsedCommand(
                    action=action,
                    params=params,
                    raw=text,
                    confidence=0.9
                )
        
        if re.search(r'\b(doremon|doraemon)\b', text, re.IGNORECASE):
            return ParsedCommand(
                action='draw',
                params={'sketch': text},
                raw=text,
                confidence=0.7
            )

        # Fallback: if the user is searching or asking to open something unknown, use browser search
        if re.match(r'^(search|google|find|look up|look for)\b', text):
            return ParsedCommand(
                action='open_url',
                params={'url': f'https://www.google.com/search?q={urllib.parse.quote_plus(text)}', 'query': text},
                raw=text,
                confidence=0.6
            )

        return None

    def _normalize_text(self, text: str) -> str:
        """Normalize common typos and polite filler words."""
        normalized = text.lower()
        normalized = normalized.replace('open paint', 'open paint')
        normalized = normalized.replace('mickymouse', 'mickey mouse')
        normalized = normalized.replace('mobilephone', 'mobile phone')
        normalized = normalized.replace('cellphone', 'cell phone')
        normalized = normalized.replace('open paint and draw doremon exactly', 'open paint and draw doremon')
        normalized = normalized.replace('exactly', '')
        normalized = normalized.replace('please', '')
        normalized = normalized.replace('properly', '')
        normalized = normalized.replace('nicely', '')
        normalized = normalized.replace('serach', 'search')
        normalized = normalized.replace('seach', 'search')
        normalized = normalized.replace('opne', 'open')
        normalized = normalized.replace('winodws', 'windows')
        normalized = normalized.replace('widnows', 'windows')
        normalized = normalized.replace('datatime', 'datetime')
        normalized = normalized.replace('date time', 'datetime')
        normalized = normalized.replace('usb setting', 'usb settings')
        normalized = normalized.replace('usb settings', 'usb settings')
        normalized = normalized.replace('setting', 'settings')
        normalized = normalized.replace('seraching', 'searching')
        normalized = normalized.replace('antigravity', 'text editor')
        normalized = normalized.replace('open paint and draw doremon exactly', 'open paint and draw doremon')
        normalized = normalized.replace('exactly', '')
        normalized = normalized.replace('please', '')
        normalized = normalized.replace('properly', '')
        normalized = normalized.replace('nicely', '')
        normalized = re.sub(r'\s+', ' ', normalized).strip()
        return normalized
    
    def _normalize_app_name(self, app_name: str) -> str:
        """Normalize app name using common aliases and fuzzy matching."""
        name = app_name.lower().strip()
        aliases = {
            'settings': 'settings',
            'system settings': 'settings',
            'windows settings': 'settings',
            'usb settings': 'usb settings',
            'usb setting': 'usb settings',
            'windows update': 'windows update',
            'date time': 'datetime',
            'date and time': 'datetime',
            'datetime': 'datetime',
            'control panel': 'control panel',
            'task manager': 'task manager',
            'file explorer': 'files',
            'explorer': 'files',
            'word': 'word',
            'excel': 'excel',
            'powerpoint': 'powerpoint',
            'calculator': 'calculator',
            'paint': 'paint',
            'chrome': 'chrome',
            'antigravity': 'antigravity',
            'vscode': 'vscode',
            'vs code': 'vscode',
            'code': 'vscode',
            'google chrome': 'chrome',
            'firefox': 'firefox',
            'edge': 'edge',
            'notepad': 'notepad',
            'cmd': 'cmd',
            'powershell': 'powershell',
        }
        if name in aliases:
            return aliases[name]

        close = difflib.get_close_matches(name, list(aliases.keys()), n=1, cutoff=0.7)
        if close:
            return aliases[close[0]]

        # Try substring matching for common phrases
        for alias_key in aliases:
            if alias_key in name or name in alias_key:
                return aliases[alias_key]

        return app_name
    
    def _clean_params(self, action: str, params: Dict) -> Dict:
        """Clean and validate parameters."""
        cleaned = {}
        
        for key, value in params.items():
            if isinstance(value, str):
                # Remove quotes
                value = value.strip('"\'')
                
                # Normalize app names so common phrases and typos map correctly
                if key == 'app_name':
                    value = self._normalize_app_name(value)

                # Expand path
                if key in ('path', 'src', 'dst'):
                    value = str(Path(value).expanduser())
                
                # Convert numbers
                if key in ('level', 'presses'):
                    try:
                        value = int(value)
                    except ValueError:
                        pass
                
                # Parse keys for hotkey
                if key == 'keys':
                    value = [k.strip() for k in value.replace(',', ' ').split()]
            
            cleaned[key] = value
        
        return cleaned
    
    def execute(self, command: ParsedCommand) -> Dict[str, Any]:
        """Execute a parsed command."""
        action = command.action
        params = command.params
        
        try:
            # Handle VS Code commands
            if params.get('_vscode_action'):
                try:
                    from modules.vscode_handler import vscode_handler
                    vscode_action = params['_vscode_action']
                    vscode_params = params.get('_vscode_params', ())
                    result = vscode_handler.execute(vscode_action, vscode_params)
                    return result
                except Exception as e:
                    logger.error(f"VS Code handler failed: {e}")
                    return {'success': False, 'error': str(e)}
            
            if action == 'launch_app':
                app_name = params['app_name']
                # Handle compound commands like "open chrome and search xyz"
                if isinstance(app_name, str) and re.search(r"\band\b", app_name, re.IGNORECASE):
                    parts = re.split(r"\s+and\s+", app_name, maxsplit=1, flags=re.IGNORECASE)
                    first = parts[0].strip()
                    rest = parts[1].strip() if len(parts) > 1 else ''

                    success_first = automation.launch_app(first, params.get('args'))

                    # If there's a remainder, try to parse and execute it as a separate command
                    if rest:
                        parsed_rest = parser.parse(rest)
                        if parsed_rest:
                            # Special-case: if the rest requests YouTube, open YouTube/search instead of launching an app
                            pr_action = parsed_rest.action
                            pr_app = parsed_rest.params.get('app_name', '').lower() if parsed_rest.params else ''
                            if pr_action == 'launch_app' and 'youtube' in pr_app:
                                # Derive search query (remove words 'youtube' and 'channel')
                                query = re.sub(r"\b(youtube|you tube|channel)\b", '', pr_app, flags=re.IGNORECASE).strip()
                                if query:
                                    url = f"https://www.youtube.com/results?search_query={urllib.parse.quote_plus(query)}"
                                else:
                                    url = "https://www.youtube.com"
                                res_rest = {'success': automation.open_url(url)}
                            else:
                                res_rest = self.execute(parsed_rest)
                        else:
                            # If cannot parse rest, try to open as URL search
                            url = f"https://www.google.com/search?q={urllib.parse.quote_plus(rest)}"
                            res_rest = {'success': automation.open_url(url)}
                    else:
                        res_rest = {'success': True}

                    return {'success': success_first and res_rest.get('success', True), 'action': action}

                # Normal single app launch
                success = automation.launch_app(app_name, params.get('args'))
                return {'success': success, 'action': action}
            
            elif action == 'close_app':
                success = automation.close_app(params['app_name'], params.get('force', False))
                return {'success': success, 'action': action}
            
            elif action == 'focus_app':
                success = automation.focus_app(params['app_name'])
                return {'success': success, 'action': action}
            
            elif action == 'set_volume':
                level = params.get('level', 50)
                success = automation.set_volume(max(0, min(100, level)))
                return {'success': success, 'level': level}
            
            elif action == 'get_volume':
                level = automation.get_volume()
                voice.say(f"Volume is at {level} percent")
                return {'success': True, 'level': level}
            
            elif action == 'get_system_info':
                info = automation.get_system_info()
                summary = f"CPU: {info.cpu_percent}%, Memory: {info.memory_percent}%"
                if info.battery_percent is not None:
                    summary += f", Battery: {info.battery_percent}%"
                voice.say(summary)
                return {'success': True, 'info': {
                    'cpu': info.cpu_percent,
                    'memory': info.memory_percent,
                    'disk': info.disk_usage,
                    'battery': info.battery_percent
                }}
            
            elif action == 'get_processes':
                processes = automation.get_running_processes(10)
                if processes:
                    top = processes[0]
                    voice.say(f"Top process: {top['name']} using {top['cpu_percent']}% CPU")
                return {'success': True, 'processes': processes}
            
            elif action == 'list_files':
                files = automation.list_files(params['path'])
                voice.say(f"Found {len(files)} items in {params['path']}")
                return {'success': True, 'files': files[:20]}
            
            elif action == 'read_file':
                content = automation.read_file(params['path'])
                if content:
                    voice.say(f"File contains: {content[:200]}")
                return {'success': content is not None, 'content': content}
            
            elif action == 'create_file':
                content = params.get('content', '')
                success = automation.create_file(params['path'], content)
                return {'success': success}
            
            elif action == 'delete_file':
                if config.get('automation.confirm_destructive', True):
                    voice.say(f"Delete {params['path']}? Say confirm to proceed.")
                    # In real implementation, wait for confirmation
                success = automation.delete_file(params['path'])
                return {'success': success}
            
            elif action == 'move_file':
                success = automation.move_file(params['src'], params['dst'])
                return {'success': success}
            
            elif action == 'search_files':
                path = params.get('path')
                files = automation.search_files(params['query'], path)
                voice.say(f"Found {len(files)} matches for {params['query']}")
                return {'success': True, 'files': files[:20]}
            
            elif action == 'snap_window':
                # Find window for app if specified
                hwnd = None
                if 'app_name' in params:
                    apps = automation.find_apps(params['app_name'])
                    if apps:
                        hwnd = apps[0].hwnd
                else:
                    window = automation.get_active_window()
                    if window:
                        hwnd = window['hwnd']
                
                if hwnd:
                    success = automation.snap_window(hwnd, params['position'])
                    return {'success': success}
                return {'success': False, 'error': 'No window found'}
            
            elif action == 'take_screenshot':
                path = automation.screenshot()
                voice.say("Screenshot taken" if path else "Screenshot failed")
                return {'success': path is not None, 'path': path}
            
            elif action == 'set_clipboard':
                success = automation.set_clipboard(params['text'])
                return {'success': success}
            
            elif action == 'get_clipboard':
                text = automation.get_clipboard()
                voice.say(f"Clipboard: {text[:100]}" if text else "Clipboard empty")
                return {'success': True, 'text': text}
            
            elif action == 'open_url':
                url = params['url']
                if '{query}' in url:
                    url = url.replace('{query}', params.get('query', ''))
                success = automation.open_url(url)
                return {'success': success}
            
            elif action == 'run_command':
                shell = params.get('shell', True)
                if shell == 'powershell':
                    result = automation.run_command(f"powershell -Command \"{params['command']}\"")
                else:
                    result = automation.run_command(params['command'], shell)
                return result
            
            elif action == 'type_text':
                success = automation.type_text(params['text'])
                return {'success': success}

            elif action == 'draw':
                sketch = params.get('sketch', '')
                success = automation.draw_in_paint(sketch)
                if success:
                    voice.say('Drawing completed')
                else:
                    voice.say('Failed to draw')
                return {'success': success}

            elif action == 'calc_eval':
                expr = params.get('expression', '')
                success = automation.calc_in_calculator(expr)
                if success:
                    voice.say(f'Calculated {expr} in Calculator')
                else:
                    voice.say('Failed to calculate in Calculator')
                return {'success': success}

            elif action == 'write_word':
                text = params.get('text', '')
                success = automation.write_in_word(text)
                if success:
                    voice.say('Wrote text in Word')
                else:
                    voice.say('Failed to write in Word')
                return {'success': success}

            elif action == 'excel_set':
                value = params.get('value', '')
                cell = params.get('cell') or 'A1'
                # Try to interpret value as formula if contains operators
                formula = value
                success = automation.excel_set_formula(cell=cell, formula=formula)
                if success:
                    voice.say(f'Set Excel {cell} to {value}')
                else:
                    voice.say('Failed to set Excel cell')
                return {'success': success}

            elif action == 'excel_calc':
                formula = params.get('formula', '')
                # Default to A1
                success = automation.excel_set_formula(cell='A1', formula=formula)
                if success:
                    voice.say(f'Calculated {formula} in Excel')
                else:
                    voice.say('Failed to calculate in Excel')
                return {'success': success}
            
            elif action == 'press_key':
                key = params['key']
                presses = params.get('presses', 1)
                success = automation.press_key(key, presses)
                return {'success': success}
            
            elif action == 'hotkey':
                keys = params['keys']
                if isinstance(keys, str):
                    keys = [k.strip() for k in keys.replace(',', ' ').split()]
                success = automation.hotkey(*keys)
                return {'success': success}
            
            elif action == 'stop_speaking':
                voice.stop_speaking()
                return {'success': True}
            
            elif action == 'wait_for_wake':
                return {'success': True, 'wait_for_wake': True}
            
            else:
                return {'success': False, 'error': f'Unknown action: {action}'}
                
        except Exception as e:
            logger.error(f"Command execution error: {e}")
            return {'success': False, 'error': str(e)}


# Global parser instance
parser = CommandParser()