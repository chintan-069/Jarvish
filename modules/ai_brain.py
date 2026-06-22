"""
AI Brain module for JARVIS - LLM integration and command processing.
"""
import json
import os
from typing import Optional, Dict, Any, List, Callable
from dataclasses import dataclass
from enum import Enum

import openai
import requests

from core.config import config
from core.logger import logger
from modules.automation import automation


# OpenAI-compatible free/paid LLM providers
PROVIDER_PRESETS = {
    'groq': {
        'base_url': 'https://api.groq.com/openai/v1',
        'api_key_env': 'GROQ_API_KEY',
        'config_key': 'ai.groq.api_key',
        'default_model': 'llama-3.1-70b-versatile',
        'supports_json_mode': True,
    },
    'gemini': {
        'base_url': 'https://generativelanguage.googleapis.com/v1beta/openai/',
        'api_key_env': 'GOOGLE_API_KEY',
        'config_key': 'ai.gemini.api_key',
        'default_model': 'gemini-1.5-flash',
        'supports_json_mode': True,
    },
    'openrouter': {
        'base_url': 'https://openrouter.ai/api/v1',
        'api_key_env': 'OPENROUTER_API_KEY',
        'config_key': 'ai.openrouter.api_key',
        'default_model': 'meta-llama/llama-3.1-8b-instruct:free',
        'supports_json_mode': True,
    },
    'together': {
        'base_url': 'https://api.together.xyz/v1',
        'api_key_env': 'TOGETHER_API_KEY',
        'config_key': 'ai.together.api_key',
        'default_model': 'meta-llama/Meta-Llama-3.1-8B-Instruct-Turbo',
        'supports_json_mode': True,
    },
    'deepinfra': {
        'base_url': 'https://api.deepinfra.com/v1/openai',
        'api_key_env': 'DEEPINFRA_API_KEY',
        'config_key': 'ai.deepinfra.api_key',
        'default_model': 'meta-llama/Meta-Llama-3.1-8B-Instruct',
        'supports_json_mode': True,
    },
    'nvidia': {
        'base_url': 'https://integrate.api.nvidia.com/v1',
        'api_key_env': 'NVIDIA_API_KEY',
        'config_key': 'ai.nvidia.api_key',
        'default_model': 'meta/llama-3.1-8b-instruct',
        'supports_json_mode': True,
    },
    'cerebras': {
        'base_url': 'https://api.cerebras.ai/v1',
        'api_key_env': 'CEREBRAS_API_KEY',
        'config_key': 'ai.cerebras.api_key',
        'default_model': 'llama-3.1-70b',
        'supports_json_mode': True,
    },
    'huggingface': {
        'base_url': 'https://router.huggingface.co/v1',
        'api_key_env': 'HF_API_KEY',
        'config_key': 'ai.huggingface.api_key',
        'default_model': 'meta-llama/Meta-Llama-3.1-8B-Instruct',
        'supports_json_mode': False,
    },
}


class ActionType(Enum):
    """Types of actions JARVIS can execute."""
    SPEAK = "speak"
    LAUNCH_APP = "launch_app"
    CLOSE_APP = "close_app"
    FOCUS_APP = "focus_app"
    TYPE_TEXT = "type_text"
    PRESS_KEY = "press_key"
    HOTKEY = "hotkey"
    CLICK = "click"
    LIST_FILES = "list_files"
    READ_FILE = "read_file"
    CREATE_FILE = "create_file"
    DELETE_FILE = "delete_file"
    MOVE_FILE = "move_file"
    SEARCH_FILES = "search_files"
    GET_SYSTEM_INFO = "get_system_info"
    GET_PROCESSES = "get_processes"
    SNAPSHOT_WINDOW = "snapshot_window"
    MOVE_WINDOW = "move_window"
    SNAP_WINDOW = "snap_window"
    TAKE_SCREENSHOT = "take_screenshot"
    GET_CLIPBOARD = "get_clipboard"
    SET_CLIPBOARD = "set_clipboard"
    OPEN_URL = "open_url"
    RUN_COMMAND = "run_command"
    SET_VOLUME = "set_volume"
    GET_VOLUME = "get_volume"
    WAIT_FOR_WAKE = "wait_for_wake"
    WAIT = "wait"
    # Browser automation (Playwright)
    BROWSER_NAVIGATE = "browser_navigate"
    BROWSER_LOGIN = "browser_login"
    BROWSER_FILL = "browser_fill"
    BROWSER_CLICK = "browser_click"
    BROWSER_UPLOAD = "browser_upload"
    # WhatsApp Desktop
    WHATSAPP_SEND = "whatsapp_send"
    WHATSAPP_SEND_FILE = "whatsapp_send_file"
    # VS Code workflows
    VSCODE_OPEN_FOLDER = "vscode_open_folder"
    VSCODE_WRITE_CODE = "vscode_write_code"
    VSCODE_CREATE_FILE = "vscode_create_file"
    VSCODE_SAVE = "vscode_save"
    VSCODE_OPEN_TERMINAL = "vscode_open_terminal"
    SCREEN_ANALYZE = "screen_analyze"
    SCREEN_READ = "screen_read"
    SCREEN_FIND_TEXT = "screen_find_text"
    MOVE_MOUSE = "move_mouse"
    DOUBLE_CLICK = "double_click"
    RIGHT_CLICK = "right_click"
    SCROLL = "scroll"
    DRAG_AND_DROP = "drag_and_drop"
    HOVER = "hover"
    UNKNOWN = "unknown"


@dataclass
class Action:
    """Represents an action to execute."""
    type: ActionType
    params: Dict[str, Any]
    description: str = ""
    requires_confirmation: bool = False


@dataclass
class AIResponse:
    """Response from AI brain."""
    text: str
    actions: List[Action]
    metadata: Dict[str, Any] = None


class AIBrain:
    """AI Brain - processes natural language and executes actions."""
    
    def __init__(self):
        self.provider = config.get('ai.provider', 'openai')
        self.client = None
        self._supports_json_mode = True
        self._default_model = None
        self._init_client()
        self.conversation_history: List[Dict[str, str]] = []
        self.max_history = 20
        
        # Action registry
        self.actions: Dict[ActionType, Callable] = {
            ActionType.SPEAK: self._action_speak,
            ActionType.LAUNCH_APP: self._action_launch_app,
            ActionType.CLOSE_APP: self._action_close_app,
            ActionType.FOCUS_APP: self._action_focus_app,
            ActionType.TYPE_TEXT: self._action_type_text,
            ActionType.PRESS_KEY: self._action_press_key,
            ActionType.HOTKEY: self._action_hotkey,
            ActionType.CLICK: self._action_click,
            ActionType.LIST_FILES: self._action_list_files,
            ActionType.READ_FILE: self._action_read_file,
            ActionType.CREATE_FILE: self._action_create_file,
            ActionType.DELETE_FILE: self._action_delete_file,
            ActionType.MOVE_FILE: self._action_move_file,
            ActionType.SEARCH_FILES: self._action_search_files,
            ActionType.GET_SYSTEM_INFO: self._action_get_system_info,
            ActionType.GET_PROCESSES: self._action_get_processes,
            ActionType.SNAPSHOT_WINDOW: self._action_snapshot_window,
            ActionType.MOVE_WINDOW: self._action_move_window,
            ActionType.SNAP_WINDOW: self._action_snap_window,
            ActionType.TAKE_SCREENSHOT: self._action_take_screenshot,
            ActionType.GET_CLIPBOARD: self._action_get_clipboard,
            ActionType.SET_CLIPBOARD: self._action_set_clipboard,
            ActionType.OPEN_URL: self._action_open_url,
            ActionType.RUN_COMMAND: self._action_run_command,
            ActionType.SET_VOLUME: self._action_set_volume,
            ActionType.GET_VOLUME: self._action_get_volume,
            ActionType.WAIT: self._action_wait,
            ActionType.BROWSER_NAVIGATE: self._action_browser_navigate,
            ActionType.BROWSER_LOGIN: self._action_browser_login,
            ActionType.BROWSER_FILL: self._action_browser_fill,
            ActionType.BROWSER_CLICK: self._action_browser_click,
            ActionType.BROWSER_UPLOAD: self._action_browser_upload,
            ActionType.WHATSAPP_SEND: self._action_whatsapp_send,
            ActionType.WHATSAPP_SEND_FILE: self._action_whatsapp_send_file,
            ActionType.VSCODE_OPEN_FOLDER: self._action_vscode_open_folder,
            ActionType.VSCODE_WRITE_CODE: self._action_vscode_write_code,
            ActionType.VSCODE_CREATE_FILE: self._action_vscode_create_file,
            ActionType.VSCODE_SAVE: self._action_vscode_save,
            ActionType.VSCODE_OPEN_TERMINAL: self._action_vscode_open_terminal,
            ActionType.SCREEN_ANALYZE: self._action_screen_analyze,
            ActionType.SCREEN_READ: self._action_screen_read,
            ActionType.SCREEN_FIND_TEXT: self._action_screen_find_text,
            ActionType.MOVE_MOUSE: self._action_move_mouse,
            ActionType.DOUBLE_CLICK: self._action_double_click,
            ActionType.RIGHT_CLICK: self._action_right_click,
            ActionType.SCROLL: self._action_scroll,
            ActionType.DRAG_AND_DROP: self._action_drag_and_drop,
            ActionType.HOVER: self._action_hover,
        }
    
    def _init_client(self):
        """Initialize LLM client based on provider."""
        if self.provider == 'openai':
            api_key = config.get('ai.openai.api_key') or os.environ.get('OPENAI_API_KEY')
            if api_key:
                self.client = openai.OpenAI(
                    api_key=api_key,
                    base_url=config.get('ai.openai.base_url', 'https://api.openai.com/v1')
                )
                self._supports_json_mode = True
            else:
                logger.warning("OpenAI API key not set. Set OPENAI_API_KEY in .env")
        elif self.provider == 'ollama':
            host = config.get('ai.ollama.host', 'http://localhost:11434')
            self.client = openai.OpenAI(
                base_url=f"{host}/v1",
                api_key="ollama"
            )
            self._supports_json_mode = True
        elif self.provider in PROVIDER_PRESETS:
            preset = PROVIDER_PRESETS[self.provider]
            api_key = config.get(preset['config_key']) or os.environ.get(preset['api_key_env'])
            base_url = config.get(f'ai.{self.provider}.base_url', preset['base_url'])
            if api_key:
                self.client = openai.OpenAI(api_key=api_key, base_url=base_url)
                self._supports_json_mode = preset['supports_json_mode']
                if not config.get('ai.model'):
                    self._default_model = preset['default_model']
            else:
                logger.warning(
                    f"{self.provider} API key not set. Set {preset['api_key_env']} in .env"
                )
        elif self.provider == 'grok':
            api_key = config.get('ai.grok.api_key') or os.environ.get('GROK_API_KEY')
            base = config.get('ai.grok.base_url', 'https://api.grok.ai/v1')
            if api_key:
                session = requests.Session()
                session.headers.update({
                    'Authorization': f'Bearer {api_key}',
                    'Content-Type': 'application/json'
                })
                self.client = session
                self.client_base = base.rstrip('/')
                self._supports_json_mode = False
            else:
                logger.warning('Grok API key not set. Set GROK_API_KEY in .env')
        else:
            logger.warning(f"Unknown AI provider: {self.provider}")
    
    def _get_system_prompt(self) -> str:
        """Get the system prompt with available actions."""
        base_prompt = config.get('ai.system_prompt', '')

        try:
            from modules.context import session_context
            ctx = session_context.get_context_for_prompt()
            base_prompt += f"\n\nCurrent Context:\n{ctx}\n"
        except Exception:
            pass

        try:
            from modules.memory import memory_system
            mem_summary = memory_system.get_all_context_summary()
            base_prompt += f"\nPersistent Memory/Context:\n{mem_summary}\n"
        except Exception as mem_err:
            logger.error(f"Failed to load memory context: {mem_err}")
        
        # Add action documentation
        action_docs = """
You are a Windows PC automation agent. Break complex requests into step-by-step actions.
Examples you can handle:
- "login to example.com with user X password Y" → browser_login
- "open whatsapp search John and send hello" → launch_app whatsapp, whatsapp_send
- "open vscode open folder C:\\Projects\\abc write pyramid code" → launch_app vscode, vscode_open_folder, vscode_write_code
- "share file report.pdf with Sarah on whatsapp" → whatsapp_send_file

Available Actions (return as JSON in 'actions' field):
"""
        for action_type in ActionType:
            if action_type == ActionType.UNKNOWN:
                continue
            action_docs += f"\n- {action_type.value}: {self._get_action_description(action_type)}"
        
        action_docs += """

Response Format:
{
  "text": "Natural language response to user",
  "actions": [
    {"type": "action_type", "params": {...}, "description": "What this does", "requires_confirmation": false}
  ]
}

Only include actions that are needed. Empty actions array if just responding.
"""
        return base_prompt + action_docs
    
    def _get_action_description(self, action_type: ActionType) -> str:
        """Get description for action type."""
        descriptions = {
            ActionType.SPEAK: "Speak text to user. params: {text: str, blocking?: bool}",
            ActionType.LAUNCH_APP: "Launch application. params: {app_name: str, args?: list}",
            ActionType.CLOSE_APP: "Close application. params: {app_name: str, force?: bool}",
            ActionType.FOCUS_APP: "Focus application window. params: {app_name: str}",
            ActionType.TYPE_TEXT: "Type text at cursor. params: {text: str, interval?: float}",
            ActionType.PRESS_KEY: "Press key. params: {key: str, presses?: int, interval?: float}",
            ActionType.HOTKEY: "Press key combo. params: {keys: list}",
            ActionType.CLICK: "Click mouse. params: {x?: int, y?: int, button?: str}",
            ActionType.LIST_FILES: "List directory. params: {path: str, pattern?: str}",
            ActionType.READ_FILE: "Read file. params: {path: str}",
            ActionType.CREATE_FILE: "Create file. params: {path: str, content?: str}",
            ActionType.DELETE_FILE: "Delete file/folder. params: {path: str}",
            ActionType.MOVE_FILE: "Move/rename. params: {src: str, dst: str}",
            ActionType.SEARCH_FILES: "Search files. params: {query: str, path?: str, max_results?: int}",
            ActionType.GET_SYSTEM_INFO: "Get system stats. params: {}",
            ActionType.GET_PROCESSES: "Get running processes. params: {limit?: int}",
            ActionType.SNAPSHOT_WINDOW: "Get active window info. params: {}",
            ActionType.MOVE_WINDOW: "Move/resize window. params: {hwnd: int, x: int, y: int, width?: int, height?: int}",
            ActionType.SNAP_WINDOW: "Snap window. params: {hwnd: int, position: str}",
            ActionType.TAKE_SCREENSHOT: "Take screenshot. params: {path?: str}",
            ActionType.GET_CLIPBOARD: "Get clipboard text. params: {}",
            ActionType.SET_CLIPBOARD: "Set clipboard text. params: {text: str}",
            ActionType.OPEN_URL: "Open URL in browser. params: {url: str}",
            ActionType.RUN_COMMAND: "Run shell command. params: {command: str, shell?: bool}",
            ActionType.SET_VOLUME: "Set system volume. params: {level: int}",
            ActionType.GET_VOLUME: "Get system volume. params: {}",
            ActionType.WAIT: "Wait seconds between steps. params: {seconds: float}",
            ActionType.BROWSER_NAVIGATE: "Open URL in Playwright browser. params: {url: str}",
            ActionType.BROWSER_LOGIN: "Login to website. params: {url, username, password, username_selector?, password_selector?, submit_selector?}",
            ActionType.BROWSER_FILL: "Fill form field. params: {selector: str, text: str}",
            ActionType.BROWSER_CLICK: "Click element. params: {selector: str}",
            ActionType.BROWSER_UPLOAD: "Upload file in browser. params: {selector: str, file_path: str}",
            ActionType.WHATSAPP_SEND: "Send WhatsApp message. params: {contact: str, message: str}",
            ActionType.WHATSAPP_SEND_FILE: "Send file on WhatsApp. params: {contact: str, file_path: str, message?: str}",
            ActionType.VSCODE_OPEN_FOLDER: "Open folder in VS Code. params: {folder_path: str}",
            ActionType.VSCODE_WRITE_CODE: "Write/generate code in VS Code. params: {description: str, language?: str}",
            ActionType.VSCODE_CREATE_FILE: "Create new file in VS Code. params: {filename: str}",
            ActionType.VSCODE_SAVE: "Save current file in VS Code. params: {}",
            ActionType.VSCODE_OPEN_TERMINAL: "Open terminal in VS Code. params: {}",
            ActionType.SCREEN_ANALYZE: "Analyze screen structure and layout. params: {path?: str}",
            ActionType.SCREEN_READ: "Read text visible on the screen via OCR. params: {path?: str}",
            ActionType.SCREEN_FIND_TEXT: "Find coordinate bounding boxes of a specific text on screen. params: {text: str, path?: str}",
            ActionType.MOVE_MOUSE: "Move mouse cursor to coordinates. params: {x: int, y: int, duration?: float}",
            ActionType.DOUBLE_CLICK: "Double click mouse. params: {x?: int, y?: int, button?: str}",
            ActionType.RIGHT_CLICK: "Right click mouse. params: {x?: int, y?: int}",
            ActionType.SCROLL: "Scroll wheel clicks. positive up, negative down. params: {clicks: int, x?: int, y?: int}",
            ActionType.DRAG_AND_DROP: "Drag from x1, y1 to x2, y2. params: {x1: int, y1: int, x2: int, y2: int, duration?: float}",
            ActionType.HOVER: "Hover mouse cursor at coordinates. params: {x: int, y: int, duration?: float}",
        }
        return descriptions.get(action_type, "No description")
    
    def _get_model(self) -> str:
        """Resolve model name from config or provider preset."""
        model = config.get('ai.model')
        if model:
            return model
        if self.provider == 'ollama':
            return config.get('ai.ollama.model', 'llama3.1:8b')
        if self.provider in PROVIDER_PRESETS:
            return getattr(self, '_default_model', PROVIDER_PRESETS[self.provider]['default_model'])
        if self.provider == 'grok':
            return 'grok-1'
        return 'gpt-4o-mini'
    
    def _call_llm(self, messages: List[Dict[str, str]]) -> tuple[str, Dict[str, Any]]:
        """Call the configured LLM and return raw text + metadata."""
        model = self._get_model()
        temperature = config.get('ai.temperature', 0.3)
        max_tokens = config.get('ai.max_tokens', 2000)

        if self.provider == 'grok':
            payload = {
                'model': model,
                'messages': messages,
                'temperature': temperature,
                'max_tokens': max_tokens
            }
            url = f"{getattr(self, 'client_base', '').rstrip('/')}/chat/completions"
            resp = self.client.post(url, json=payload, timeout=60)
            resp.raise_for_status()
            data = resp.json()
            try:
                result_text = data['choices'][0]['message']['content']
            except Exception:
                result_text = json.dumps(data)
            return result_text, {'model': data.get('model'), 'usage': data.get('usage')}

        kwargs = {
            'model': model,
            'messages': messages,
            'temperature': temperature,
            'max_tokens': max_tokens,
        }
        if getattr(self, '_supports_json_mode', True):
            kwargs['response_format'] = {"type": "json_object"}

        response = self.client.chat.completions.create(**kwargs)
        result_text = response.choices[0].message.content
        return result_text, {
            'model': getattr(response, 'model', None),
            'usage': getattr(response, 'usage', None)
        }
    
    def _parse_llm_response(self, result_text: str) -> AIResponse:
        """Parse LLM JSON/text into AIResponse with actions."""
        try:
            result = json.loads(result_text)
        except Exception:
            result = {
                'text': result_text if isinstance(result_text, str) else str(result_text),
                'actions': []
            }

        actions = []
        for action_data in result.get('actions', []):
            action_type_str = action_data.get('type', '').upper()
            try:
                action_type = ActionType(action_type_str.lower())
            except ValueError:
                logger.warning(f"Unknown action type: {action_type_str}")
                continue

            actions.append(Action(
                type=action_type,
                params=action_data.get('params', {}),
                description=action_data.get('description', ''),
                requires_confirmation=action_data.get('requires_confirmation', False)
            ))

        return AIResponse(
            text=result.get('text', ''),
            actions=actions,
            metadata={}
        )
    
    def process(self, user_input: str) -> AIResponse:
        """Process user input and return response with actions."""
        if not self.client:
            # Try local parse-and-execute fallback when AI client is not configured
            try:
                from modules.command_parser import parser
                parsed = parser.parse(user_input)
                if parsed:
                    parser.execute(parsed)
                    return AIResponse(text=f"Executed local command: {parsed.action}", actions=[])
            except Exception:
                pass

            return AIResponse(
                text="AI brain not configured. Please set up API key.",
                actions=[]
            )
        
        # Build messages
        messages = [
            {"role": "system", "content": self._get_system_prompt()}
        ]
        
        # Add conversation history
        for msg in self.conversation_history[-self.max_history:]:
            messages.append(msg)
        
        # Add current input
        messages.append({"role": "user", "content": user_input})
        
        try:
            result_text, metadata = self._call_llm(messages)
            ai_response = self._parse_llm_response(result_text)
            ai_response.metadata = metadata

            # Update history
            self.conversation_history.append({"role": "user", "content": user_input})
            self.conversation_history.append({"role": "assistant", "content": ai_response.text})

            return ai_response
            
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse AI response: {e}")
            return AIResponse(text="I had trouble understanding that. Could you rephrase?", actions=[])
        
        except (ConnectionError, TimeoutError, OSError) as e:
            logger.warning(f"AI connection error (will retry with local fallback): {e}")
            # Network error - try local command parser fallback
            try:
                from modules.command_parser import parser
                parsed = parser.parse(user_input)
                if parsed:
                    parser.execute(parsed)
                    return AIResponse(text=f"AI connection lost. Executed local command: {parsed.action}", actions=[])
            except Exception as fb_e:
                logger.warning(f"Local fallback also failed: {fb_e}")
            
            return AIResponse(
                text="AI service temporarily unavailable. Please try again or use direct commands like 'open vscode', 'create file test.py'.",
                actions=[]
            )
        
        except Exception as e:
            logger.error(f"AI processing error: {type(e).__name__}: {e}")
            # Attempt local fallback for any other error
            try:
                from modules.command_parser import parser
                parsed = parser.parse(user_input)
                if parsed:
                    parser.execute(parsed)
                    return AIResponse(text=f"Executed local command: {parsed.action}", actions=[])
            except Exception as fb_e:
                logger.debug(f"Local command fallback failed: {fb_e}")
                pass

            return AIResponse(text="Error processing request. Try a simpler command.", actions=[])
    
    def execute_actions(self, actions: List[Action], voice_callback: Callable[[str], None] = None) -> List[Dict]:
        """Execute a list of actions."""
        results = []
        
        for action in actions:
            logger.info(f"Executing: {action.type.value} - {action.description}")
            
            # Speak description if voice callback provided
            if voice_callback and action.description:
                voice_callback(action.description)
            
            # Execute action
            handler = self.actions.get(action.type)
            if handler:
                try:
                    result = handler(**action.params)
                    results.append({
                        'action': action.type.value,
                        'success': True,
                        'result': result
                    })
                except Exception as e:
                    logger.error(f"Action {action.type.value} failed: {e}")
                    results.append({
                        'action': action.type.value,
                        'success': False,
                        'error': str(e)
                    })
            else:
                logger.warning(f"No handler for action: {action.type.value}")
                results.append({
                    'action': action.type.value,
                    'success': False,
                    'error': 'No handler'
                })
        
        return results
    
    def process_and_execute(self, user_input: str, voice_callback: Callable[[str], None] = None) -> AIResponse:
        """Process input and execute actions, with optional multi-step agent loop."""
        agent_mode = config.get('ai.agent_mode', True)
        max_iterations = config.get('ai.max_agent_iterations', 15)

        if not agent_mode:
            response = self.process(user_input)
            if response.actions:
                self.execute_actions(response.actions, voice_callback)
            return response

        return self._process_agent_loop(user_input, voice_callback, max_iterations)

    def _process_agent_loop(
        self,
        user_input: str,
        voice_callback: Callable[[str], None] = None,
        max_iterations: int = 5
    ) -> AIResponse:
        """Run multi-step agent: plan → execute → observe → replan until done."""
        if not self.client:
            return self.process(user_input)

        messages = [{"role": "system", "content": self._get_system_prompt()}]
        for msg in self.conversation_history[-self.max_history:]:
            messages.append(msg)
        messages.append({"role": "user", "content": user_input})

        final_response = AIResponse(text="", actions=[])
        all_results = []

        for iteration in range(max_iterations):
            try:
                result_text, metadata = self._call_llm(messages)
                response = self._parse_llm_response(result_text)
                response.metadata = metadata
                final_response = response
            except Exception as e:
                logger.error(f"Agent loop iteration {iteration + 1} failed: {e}")
                if iteration == 0:
                    return self.process(user_input)
                break

            if not response.actions:
                break

            results = self.execute_actions(response.actions, voice_callback)
            all_results.extend(results)

            # Take screenshot and analyze screen (Observation Loop)
            try:
                from modules.screen_vision import screen_vision
                screenshot_path = screen_vision.take_screenshot()
                screenshot_text = screen_vision.extract_text(screenshot_path)
                screen_summary = screen_vision.describe_screen(screenshot_path)
            except Exception as vision_err:
                logger.error(f"Vision observation failed in agent loop: {vision_err}")
                screenshot_path = None
                screenshot_text = f"Failed to perform OCR: {vision_err}"
                screen_summary = {}

            # Feed action results + screen observation back so the LLM can continue or finish
            results_summary = json.dumps(results, default=str)[:3000]
            screen_summary_str = json.dumps(screen_summary, default=str)[:2000]
            
            messages.append({
                "role": "assistant",
                "content": json.dumps({
                    "text": response.text,
                    "actions_taken": [a.type.value for a in response.actions]
                })
            })
            messages.append({
                "role": "user",
                "content": (
                    f"Action results (step {iteration + 1}): {results_summary}\n\n"
                    f"Screen Observation - Screenshot Path: {screenshot_path}\n"
                    f"Screen OCR Text:\n{screenshot_text[:3000]}\n\n"
                    f"Screen Structural Summary: {screen_summary_str}\n\n"
                    "Please analyze these results and the visual screen state to check if you achieved the goal. "
                    "If the task is complete, respond with your final answer and an empty actions array. "
                    "If more steps are needed, return the next actions."
                )
            })

        # Update conversation history with the full exchange
        self.conversation_history.append({"role": "user", "content": user_input})
        summary = final_response.text or f"Completed {len(all_results)} action(s)."
        if all_results and not final_response.text:
            summary = self._summarize_results(all_results)
        self.conversation_history.append({"role": "assistant", "content": summary})
        final_response.text = summary

        # Log task to memory system
        try:
            from modules.memory import memory_system
            memory_system.save_memory(key=None, value=user_input, category="previous_tasks")
        except Exception as e:
            logger.error(f"Failed to log task to memory: {e}")

        return final_response

    def _summarize_results(self, results: List[Dict]) -> str:
        """Build a short spoken summary from action results."""
        parts = []
        for r in results:
            if r.get('success'):
                action = r.get('action', 'action')
                result = r.get('result', {})
                if isinstance(result, dict):
                    if 'content' in result and result['content']:
                        parts.append(f"Read file: {result['content'][:200]}")
                    elif 'files' in result:
                        parts.append(f"Found {result.get('count', len(result['files']))} files")
                    elif 'stdout' in result:
                        parts.append(result['stdout'][:300])
                    elif 'level' in result:
                        parts.append(f"Volume is {result['level']}%")
                    else:
                        parts.append(f"Done: {action}")
                else:
                    parts.append(f"Done: {action}")
            else:
                parts.append(f"Failed: {r.get('action')} - {r.get('error', 'unknown error')}")
        return ". ".join(parts[:5]) if parts else "Task completed."
    
    # ==================== ACTION HANDLERS ====================
    
    def _action_speak(self, text: str, blocking: bool = False) -> Dict:
        from modules.voice import voice
        voice.say(text, blocking)
        return {'spoken': text}
    
    def _action_launch_app(self, app_name: str, args: List[str] = None) -> Dict:
        success = automation.launch_app(app_name, args)
        try:
            from modules.context import session_context
            if success:
                session_context.set_app(app_name)
        except Exception:
            pass
        return {'launched': app_name, 'success': success}
    
    def _action_close_app(self, app_name: str, force: bool = False) -> Dict:
        success = automation.close_app(app_name, force)
        return {'closed': app_name, 'success': success}
    
    def _action_focus_app(self, app_name: str) -> Dict:
        success = automation.focus_app(app_name)
        return {'focused': app_name, 'success': success}
    
    def _action_type_text(self, text: str, interval: float = 0.02) -> Dict:
        success = automation.type_text(text, interval)
        return {'typed': len(text), 'success': success}
    
    def _action_press_key(self, key: str, presses: int = 1, interval: float = 0.1) -> Dict:
        success = automation.press_key(key, presses, interval)
        return {'key': key, 'presses': presses, 'success': success}
    
    def _action_hotkey(self, keys: List[str]) -> Dict:
        success = automation.hotkey(*keys)
        return {'keys': keys, 'success': success}
    
    def _action_click(self, x: int = None, y: int = None, button: str = 'left') -> Dict:
        success = automation.click(x, y, button)
        return {'x': x, 'y': y, 'button': button, 'success': success}
    
    def _action_list_files(self, path: str, pattern: str = "*") -> Dict:
        files = automation.list_files(path, pattern)
        return {'path': path, 'count': len(files), 'files': files[:50]}
    
    def _action_read_file(self, path: str) -> Dict:
        content = automation.read_file(path)
        return {'path': path, 'content': content[:5000] if content else None}
    
    def _action_create_file(self, path: str, content: str = "") -> Dict:
        success = automation.create_file(path, content)
        return {'path': path, 'success': success}
    
    def _action_delete_file(self, path: str) -> Dict:
        success = automation.delete_file(path)
        return {'path': path, 'success': success}
    
    def _action_move_file(self, src: str, dst: str) -> Dict:
        success = automation.move_file(src, dst)
        return {'src': src, 'dst': dst, 'success': success}
    
    def _action_search_files(self, query: str, path: str = None, max_results: int = 20) -> Dict:
        files = automation.search_files(query, path, max_results)
        return {'query': query, 'count': len(files), 'files': files}
    
    def _action_get_system_info(self) -> Dict:
        info = automation.get_system_info()
        return {
            'cpu_percent': info.cpu_percent,
            'memory_percent': info.memory_percent,
            'disk_usage': info.disk_usage,
            'battery_percent': info.battery_percent
        }
    
    def _action_get_processes(self, limit: int = 20) -> Dict:
        processes = automation.get_running_processes(limit)
        return {'processes': processes}
    
    def _action_snapshot_window(self) -> Dict:
        window = automation.get_active_window()
        return {'window': window}
    
    def _action_move_window(self, hwnd: int, x: int, y: int, width: int = None, height: int = None) -> Dict:
        success = automation.move_window(hwnd, x, y, width, height)
        return {'hwnd': hwnd, 'success': success}
    
    def _action_snap_window(self, hwnd: int, position: str) -> Dict:
        success = automation.snap_window(hwnd, position)
        return {'hwnd': hwnd, 'position': position, 'success': success}
    
    def _action_take_screenshot(self, path: str = None) -> Dict:
        filepath = automation.screenshot(path)
        return {'path': filepath, 'success': filepath is not None}
    
    def _action_get_clipboard(self) -> Dict:
        text = automation.get_clipboard()
        return {'text': text}
    
    def _action_set_clipboard(self, text: str) -> Dict:
        success = automation.set_clipboard(text)
        return {'success': success}
    
    def _action_open_url(self, url: str) -> Dict:
        success = automation.open_url(url)
        return {'url': url, 'success': success}
    
    def _action_run_command(self, command: str, shell: bool = True) -> Dict:
        result = automation.run_command(command, shell)
        return result
    
    def _action_set_volume(self, level: int) -> Dict:
        success = automation.set_volume(level)
        return {'level': level, 'success': success}
    
    def _action_get_volume(self) -> Dict:
        level = automation.get_volume()
        return {'level': level}

    def _action_wait(self, seconds: float = 1.0) -> Dict:
        import time
        time.sleep(seconds)
        return {'waited': seconds}

    def _action_browser_navigate(self, url: str) -> Dict:
        from modules.browser_automation import browser
        return browser.navigate(url)

    def _action_browser_login(self, url: str, username: str, password: str, **kwargs) -> Dict:
        from modules.browser_automation import browser
        return browser.login(url, username, password, **kwargs)

    def _action_browser_fill(self, selector: str, text: str) -> Dict:
        from modules.browser_automation import browser
        return browser.fill(selector, text)

    def _action_browser_click(self, selector: str) -> Dict:
        from modules.browser_automation import browser
        return browser.click(selector)

    def _action_browser_upload(self, selector: str, file_path: str) -> Dict:
        from modules.browser_automation import browser
        return browser.upload_file(selector, file_path)

    def _action_whatsapp_send(self, contact: str, message: str) -> Dict:
        from modules.whatsapp_handler import whatsapp_handler
        from modules.context import session_context
        session_context.set_app('whatsapp')
        return whatsapp_handler.send_message(contact, message)

    def _action_whatsapp_send_file(self, contact: str, file_path: str, message: str = "") -> Dict:
        from modules.whatsapp_handler import whatsapp_handler
        from modules.context import session_context
        session_context.set_app('whatsapp')
        return whatsapp_handler.send_file(contact, file_path, message)

    def _action_vscode_open_folder(self, folder_path: str) -> Dict:
        from modules.vscode_handler import vscode_handler
        from modules.context import session_context
        automation.launch_app('vscode')
        import time
        time.sleep(1.5)
        result = vscode_handler.execute('open_folder', (folder_path,))
        session_context.set_app('vscode')
        return result

    def _action_vscode_write_code(self, description: str, language: str = 'python') -> Dict:
        from modules.vscode_handler import vscode_handler
        from modules.context import session_context
        result = vscode_handler.execute('write_code', (description, language))
        session_context.set_app('vscode')
        return result

    def _action_vscode_create_file(self, filename: str, folder: str = None) -> Dict:
        from modules.vscode_handler import vscode_handler
        from modules.context import session_context
        result = vscode_handler.execute('create_file_in_vscode', (filename, folder))
        session_context.set_app('vscode')
        return result

    def _action_vscode_save(self) -> Dict:
        from modules.vscode_handler import vscode_handler
        return vscode_handler.execute('save_file', ())

    def _action_vscode_open_terminal(self) -> Dict:
        from modules.vscode_handler import vscode_handler
        return vscode_handler.execute('open_terminal', (None,))

    def _action_screen_analyze(self, path: str = None) -> Dict:
        from modules.screen_vision import screen_vision
        result = screen_vision.describe_screen(path)
        return result

    def _action_screen_read(self, path: str = None) -> Dict:
        from modules.screen_vision import screen_vision
        text = screen_vision.extract_text(path)
        return {'text': text}

    def _action_screen_find_text(self, text: str, path: str = None) -> Dict:
        from modules.screen_vision import screen_vision
        matches = screen_vision.find_text_on_screen(text, path)
        return {'query': text, 'matches': matches, 'count': len(matches)}

    def _action_move_mouse(self, x: int, y: int, duration: float = 0.2) -> Dict:
        success = automation.move_mouse(x, y, duration)
        return {'x': x, 'y': y, 'success': success}

    def _action_double_click(self, x: int = None, y: int = None, button: str = 'left') -> Dict:
        success = automation.double_click(x, y, button)
        return {'x': x, 'y': y, 'button': button, 'success': success}

    def _action_right_click(self, x: int = None, y: int = None) -> Dict:
        success = automation.right_click(x, y)
        return {'x': x, 'y': y, 'success': success}

    def _action_scroll(self, clicks: int, x: int = None, y: int = None) -> Dict:
        success = automation.scroll(clicks, x, y)
        return {'clicks': clicks, 'x': x, 'y': y, 'success': success}

    def _action_drag_and_drop(self, x1: int, y1: int, x2: int, y2: int, duration: float = 0.5) -> Dict:
        success = automation.drag_and_drop(x1, y1, x2, y2, duration)
        return {'x1': x1, 'y1': y1, 'x2': x2, 'y2': y2, 'success': success}

    def _action_hover(self, x: int, y: int, duration: float = 0.2) -> Dict:
        success = automation.hover(x, y, duration)
        return {'x': x, 'y': y, 'success': success}
    
    def clear_history(self):
        """Clear conversation history."""
        self.conversation_history.clear()


# Global AI brain instance
ai_brain = AIBrain()