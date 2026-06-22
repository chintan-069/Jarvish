"""
System automation module for JARVIS.
Handles app control, file operations, system info, window management, etc.
"""
import os
import sys
import subprocess
import shutil
import psutil
import platform
import webbrowser
import urllib.parse
import pyautogui
import win32gui
import win32con
import win32api
import win32process
import time
from pathlib import Path
from typing import List, Dict, Optional, Any, Tuple
from dataclasses import dataclass

from core.config import config
from core.logger import logger


# Safety: Disable pyautogui failsafe for controlled automation
pyautogui.FAILSAFE = False


@dataclass
class AppInfo:
    """Information about a running application."""
    pid: int
    name: str
    exe_path: str
    window_title: str
    hwnd: int


@dataclass
class SystemInfo:
    """System information snapshot."""
    cpu_percent: float
    memory_percent: float
    disk_usage: Dict[str, float]
    battery_percent: Optional[float]
    network_io: Dict[str, int]


class AutomationEngine:
    """Core automation engine for system control."""
    
    def __init__(self):
        self.allowed_paths = self._expand_paths(config.get('automation.allowed_paths', []))
        self.blocked_paths = self._expand_paths(config.get('automation.blocked_paths', []))
        self.confirm_destructive = config.get('automation.confirm_destructive', True)
        self.confirm_system_changes = config.get('automation.confirm_system_changes', True)
    
    def _expand_paths(self, paths: List[str]) -> List[Path]:
        """Expand environment variables in paths."""
        expanded = []
        for p in paths:
            expanded_path = Path(os.path.expandvars(p)).resolve()
            expanded.append(expanded_path)
        return expanded
    
    def _is_path_allowed(self, path: Path) -> bool:
        """Check if path is allowed for operations."""
        try:
            path = path.resolve()
            # Check blocked first
            for blocked in self.blocked_paths:
                if path.is_relative_to(blocked):
                    return False
            # Check allowed
            for allowed in self.allowed_paths:
                if path.is_relative_to(allowed):
                    return True
            # If not explicitly allowed, check if it's in a blocked path
            return False
        except Exception:
            return False
    
    def requires_confirmation(self, action: str, target: str) -> bool:
        """Check if action/target combo requires user validation."""
        action_lower = action.lower()
        target_lower = target.lower()
        
        # Explicit triggers
        if action_lower in ("delete", "delete_file", "delete_folder"):
            return True
        if "whatsapp" in action_lower or "whatsapp" in target_lower:
            return True
        if "email" in action_lower or "email" in target_lower:
            return True
        if action_lower in ("run_command", "shell", "cmd", "powershell", "run shell command"):
            return True
            
        # Commands that install software or modify registry
        if action_lower == "run_command" or "command" in action_lower:
            install_cmds = ["pip install", "npm install", "winget", "choco", "setup.exe", "msiexec"]
            if any(cmd in target_lower for cmd in install_cmds):
                return True
            registry_cmds = ["reg add", "reg delete", "regedit", "setx"]
            if any(cmd in target_lower for cmd in registry_cmds):
                return True
                
        return False

    def _confirm(self, action: str, target: str) -> bool:
        """Request confirmation for sensitive actions."""
        if not self.confirm_destructive and not self.confirm_system_changes:
            return True

        if not self.requires_confirmation(action, target):
            return True

        from modules.voice import voice
        
        prompt_msg = f"Confirmation required to {action}: {target}"
        logger.warning(f"SAFETY CONFIRMATION: {prompt_msg}")
        
        # 1. Voice prompt if active session is ongoing or active voice stt is ready
        if voice.active_session:
            voice.say(f"Warning. I need confirmation to {action} {target}. Say confirm to proceed, or cancel to abort.", blocking=True)
            for attempt in range(3):
                spoken = voice.listen(timeout=5)
                if spoken:
                    spoken_lower = spoken.lower().strip()
                    if any(w in spoken_lower for w in ["confirm", "yes", "proceed", "do it"]):
                        logger.info("Safety confirmation approved via voice.")
                        return True
                    if any(w in spoken_lower for w in ["cancel", "no", "stop", "abort"]):
                        logger.info("Safety confirmation rejected via voice.")
                        voice.say("Action cancelled.", blocking=True)
                        return False
                voice.say("I didn't catch that. Say confirm or cancel.", blocking=True)
            voice.say("Timeout. Action cancelled.", blocking=True)
            return False
            
        # 2. Text prompt fallback
        try:
            print(f"\n[SAFETY WARNING] JARVIS wants to {action}: {target}")
            res = input("Do you confirm this action? (y/N): ").strip().lower()
            if res in ('y', 'yes', 'confirm'):
                logger.info("Safety confirmation approved via console.")
                return True
        except Exception as e:
            logger.error(f"Console input fallback failed: {e}")
            
        logger.info("Safety confirmation rejected.")
        return False
    
    # ==================== APP CONTROL ====================
    
    def launch_app(self, app_name: str, args: List[str] = None) -> bool:
        """Launch an application by name or path."""
        try:
            # Common app mappings for Windows
            app_map = {
                'notepad': 'notepad.exe',
                'word': r'C:\Program Files (x86)\Microsoft Office\root\Office16\WINWORD.EXE',
                'paint': 'mspaint.exe',
                'pain': 'mspaint.exe',
                'teams': r'%LOCALAPPDATA%\Microsoft\Teams\current\Teams.exe',
                'files': 'explorer.exe',
                'browser': 'explorer.exe',
                'camera': 'microsoft.windows.camera:',
                'calculator': 'calc.exe',
                'chrome': r'C:\Program Files\Google\Chrome\Application\chrome.exe',
                'firefox': r'C:\Program Files\Mozilla Firefox\firefox.exe',
                'edge': r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe',
                'vscode': r'C:\Users\%USERNAME%\AppData\Local\Programs\Microsoft VS Code\Code.exe',
                'whatsapp': os.path.expandvars(r'%LOCALAPPDATA%\WhatsApp\WhatsApp.exe'),
                'cmd': 'cmd.exe',
                'powershell': 'powershell.exe',
                'explorer': 'explorer.exe',
                'settings': 'ms-settings:',
                'system settings': 'ms-settings:',
                'windows settings': 'ms-settings:',
                'windows update': 'ms-settings:windowsupdate',
                'usb settings': 'ms-settings:privacy-usb',
                'date and time': 'ms-settings:dateandtime',
                'datetime': 'ms-settings:dateandtime',
                'control panel': 'control.exe',
                'task manager': 'taskmgr.exe',
                'control': 'control.exe',
                'antigravity': 'python -m antigravity',
            }
            
            app_name_lower = app_name.lower()
            executable = app_map.get(app_name_lower, app_name)
            executable = os.path.expandvars(executable)
            
            cmd = [executable]
            if args:
                cmd.extend(args)

            # Check if this is a shell command (e.g., "python -m antigravity")
            if ' ' in executable and not os.path.exists(executable):
                # Execute as shell command
                try:
                    subprocess.Popen(executable, shell=True, start_new_session=True)
                    logger.info(f"Launched command: {app_name} -> {executable}")
                    return True
                except Exception as e:
                    logger.warning(f"Shell command failed: {e}, trying as executable")

            # URI scheme or url
            if executable.startswith('ms-') or executable.startswith('http'):
                os.startfile(executable)
                logger.info(f"Launched URI: {executable}")
                return True

            # Expand environment vars and try exact path
            executable = os.path.expandvars(executable)
            # If file exists, run it directly
            if os.path.exists(executable):
                subprocess.Popen([executable] + (args or []), start_new_session=True)
                logger.info(f"Launched: {app_name} -> {executable}")
                return True

            # Try to find executable on PATH
            which_path = shutil.which(executable)
            if which_path:
                subprocess.Popen([which_path] + (args or []), start_new_session=True)
                logger.info(f"Launched from PATH: {app_name} -> {which_path}")
                return True

            # Try os.startfile as a last resort (handles URLs and registered apps)
            try:
                os.startfile(executable)
                logger.info(f"os.startfile launched: {executable}")
                return True
            except Exception:
                pass

            # Nothing worked
            raise FileNotFoundError(f"Executable not found: {executable}")
            
            logger.info(f"Launched: {app_name}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to launch {app_name}: {e}")
            return False
    
    def close_app(self, app_name: str, force: bool = False) -> bool:
        """Close an application by name."""
        try:
            apps = self.find_apps(app_name)
            if not apps:
                logger.warning(f"No running app found: {app_name}")
                return False
            
            for app in apps:
                if force or self._confirm("close", app.name):
                    try:
                        if force:
                            win32api.TerminateProcess(
                                win32api.OpenProcess(win32con.PROCESS_TERMINATE, False, app.pid),
                                0
                            )
                        else:
                            # Send WM_CLOSE message
                            win32gui.PostMessage(app.hwnd, win32con.WM_CLOSE, 0, 0)
                        logger.info(f"Closed: {app.name} (PID: {app.pid})")
                    except Exception as e:
                        logger.error(f"Failed to close {app.name}: {e}")
            return True
            
        except Exception as e:
            logger.error(f"Error closing app {app_name}: {e}")
            return False
    
    def find_apps(self, name_filter: str = "") -> List[AppInfo]:
        """Find running applications matching name filter."""
        apps = []
        name_filter = name_filter.lower()
        
        def enum_windows_callback(hwnd, _):
            if win32gui.IsWindowVisible(hwnd):
                _, pid = win32process.GetWindowThreadProcessId(hwnd)
                try:
                    process = psutil.Process(pid)
                    exe = process.exe()
                    window_title = win32gui.GetWindowText(hwnd)
                    
                    if not name_filter or name_filter in process.name().lower() or name_filter in window_title.lower():
                        apps.append(AppInfo(
                            pid=pid,
                            name=process.name(),
                            exe_path=exe,
                            window_title=window_title,
                            hwnd=hwnd
                        ))
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    pass
            return True
        
        win32gui.EnumWindows(enum_windows_callback, None)
        return apps
    
    def focus_app(self, app_name: str) -> bool:
        """Bring application window to front."""
        apps = self.find_apps(app_name)
        if not apps:
            return False
        
        try:
            # Focus the first matching window
            hwnd = apps[0].hwnd
            win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
            win32gui.SetForegroundWindow(hwnd)
            return True
        except Exception as e:
            logger.error(f"Failed to focus {app_name}: {e}")
            return False
    
    # ==================== FILE OPERATIONS ====================
    
    def list_files(self, path: str, pattern: str = "*") -> List[Dict[str, Any]]:
        """List files in directory."""
        try:
            target = Path(path).expanduser().resolve()
            if not self._is_path_allowed(target):
                logger.warning(f"Path not allowed: {target}")
                return []
            
            files = []
            for item in target.glob(pattern):
                stat = item.stat()
                files.append({
                    'name': item.name,
                    'path': str(item),
                    'size': stat.st_size,
                    'modified': stat.st_mtime,
                    'is_dir': item.is_dir(),
                    'extension': item.suffix if item.is_file() else ''
                })
            return sorted(files, key=lambda x: (not x['is_dir'], x['name'].lower()))
        except Exception as e:
            logger.error(f"List files error: {e}")
            return []
    
    def create_file(self, path: str, content: str = "") -> bool:
        """Create a file with content."""
        try:
            target = Path(path).expanduser().resolve()
            if not self._is_path_allowed(target):
                return False
            
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding='utf-8')
            logger.info(f"Created file: {target}")
            return True
        except Exception as e:
            logger.error(f"Create file error: {e}")
            return False
    
    def read_file(self, path: str) -> Optional[str]:
        """Read file content."""
        try:
            target = Path(path).expanduser().resolve()
            if not self._is_path_allowed(target):
                return None
            return target.read_text(encoding='utf-8')
        except Exception as e:
            logger.error(f"Read file error: {e}")
            return None
    
    def delete_file(self, path: str) -> bool:
        """Delete a file or directory."""
        try:
            target = Path(path).expanduser().resolve()
            if not self._is_path_allowed(target):
                return False
            
            if not self._confirm("delete", str(target)):
                return False
            
            if target.is_dir():
                shutil.rmtree(target)
            else:
                target.unlink()
            logger.info(f"Deleted: {target}")
            return True
        except Exception as e:
            logger.error(f"Delete error: {e}")
            return False
    
    def move_file(self, src: str, dst: str) -> bool:
        """Move/rename file or directory."""
        try:
            src_path = Path(src).expanduser().resolve()
            dst_path = Path(dst).expanduser().resolve()
            
            if not self._is_path_allowed(src_path) or not self._is_path_allowed(dst_path):
                return False
            
            dst_path.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(src_path), str(dst_path))
            logger.info(f"Moved: {src_path} -> {dst_path}")
            return True
        except Exception as e:
            logger.error(f"Move error: {e}")
            return False
    
    def search_files(self, query: str, path: str = None, max_results: int = 20) -> List[Dict]:
        """Search for files by name."""
        try:
            search_path = Path(path).expanduser().resolve() if path else Path.home()
            if not self._is_path_allowed(search_path):
                return []
            
            results = []
            for item in search_path.rglob(f"*{query}*"):
                if len(results) >= max_results:
                    break
                if self._is_path_allowed(item):
                    stat = item.stat()
                    results.append({
                        'name': item.name,
                        'path': str(item),
                        'size': stat.st_size,
                        'is_dir': item.is_dir()
                    })
            return results
        except Exception as e:
            logger.error(f"Search error: {e}")
            return []
    
    # ==================== SYSTEM INFO ====================
    
    def get_system_info(self) -> SystemInfo:
        """Get current system information."""
        cpu = psutil.cpu_percent(interval=0.5)
        memory = psutil.virtual_memory()
        
        disk_usage = {}
        for partition in psutil.disk_partitions():
            try:
                usage = psutil.disk_usage(partition.mountpoint)
                disk_usage[partition.device] = round(usage.percent, 1)
            except Exception:
                pass
        
        battery = None
        try:
            bat = psutil.sensors_battery()
            if bat:
                battery = bat.percent
        except Exception:
            pass
        
        net = psutil.net_io_counters()
        network_io = {
            'bytes_sent': net.bytes_sent,
            'bytes_recv': net.bytes_recv
        }
        
        return SystemInfo(
            cpu_percent=cpu,
            memory_percent=memory.percent,
            disk_usage=disk_usage,
            battery_percent=battery,
            network_io=network_io
        )
    
    def get_running_processes(self, limit: int = 20) -> List[Dict]:
        """Get top processes by CPU/memory."""
        processes = []
        for proc in psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_percent']):
            try:
                info = proc.info
                if info['cpu_percent'] > 0.1 or info['memory_percent'] > 0.1:
                    processes.append(info)
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass
        
        # Sort by CPU + memory
        processes.sort(key=lambda x: x['cpu_percent'] + x['memory_percent'], reverse=True)
        return processes[:limit]
    
    # ==================== WINDOW MANAGEMENT ====================
    
    def get_active_window(self) -> Optional[Dict]:
        """Get info about currently active window."""
        try:
            hwnd = win32gui.GetForegroundWindow()
            if hwnd:
                _, pid = win32process.GetWindowThreadProcessId(hwnd)
                title = win32gui.GetWindowText(hwnd)
                rect = win32gui.GetWindowRect(hwnd)
                process = psutil.Process(pid)
                return {
                    'hwnd': hwnd,
                    'pid': pid,
                    'title': title,
                    'process': process.name(),
                    'rect': rect  # (left, top, right, bottom)
                }
        except Exception:
            pass
        return None
    
    def list_windows(self) -> List[Dict]:
        """List all visible windows."""
        windows = []
        
        def enum_callback(hwnd, _):
            if win32gui.IsWindowVisible(hwnd):
                title = win32gui.GetWindowText(hwnd)
                if title:
                    _, pid = win32process.GetWindowThreadProcessId(hwnd)
                    try:
                        process = psutil.Process(pid)
                        rect = win32gui.GetWindowRect(hwnd)
                        windows.append({
                            'hwnd': hwnd,
                            'pid': pid,
                            'title': title,
                            'process': process.name(),
                            'rect': rect
                        })
                    except Exception:
                        pass
            return True
        
        win32gui.EnumWindows(enum_callback, None)
        return windows
    
    def move_window(self, hwnd: int, x: int, y: int, width: int = None, height: int = None) -> bool:
        """Move and optionally resize window."""
        try:
            if width is None or height is None:
                rect = win32gui.GetWindowRect(hwnd)
                width = width or (rect[2] - rect[0])
                height = height or (rect[3] - rect[1])
            
            win32gui.MoveWindow(hwnd, x, y, width, height, True)
            return True
        except Exception as e:
            logger.error(f"Move window error: {e}")
            return False
    
    def snap_window(self, hwnd: int, position: str) -> bool:
        """Snap window to screen position (left, right, top, bottom, maximize, minimize)."""
        try:
            # Get screen dimensions
            screen_width = win32api.GetSystemMetrics(win32con.SM_CXSCREEN)
            screen_height = win32api.GetSystemMetrics(win32con.SM_CYSCREEN)
            
            if position == "left":
                return self.move_window(hwnd, 0, 0, screen_width // 2, screen_height)
            elif position == "right":
                return self.move_window(hwnd, screen_width // 2, 0, screen_width // 2, screen_height)
            elif position == "maximize":
                win32gui.ShowWindow(hwnd, win32con.SW_MAXIMIZE)
                return True
            elif position == "minimize":
                win32gui.ShowWindow(hwnd, win32con.SW_MINIMIZE)
                return True
            elif position == "restore":
                win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
                return True
            return False
        except Exception as e:
            logger.error(f"Snap window error: {e}")
            return False
    
    # ==================== INPUT AUTOMATION ====================
    
    def type_text(self, text: str, interval: float = 0.02) -> bool:
        """Type text at current cursor position."""
        try:
            pyautogui.write(text, interval=interval)
            return True
        except Exception as e:
            logger.error(f"Type text error: {e}")
            return False

    def ensure_window_foreground(self, app_name: str) -> bool:
        """Find and focus an application window by name."""
        try:
            success = self.focus_app(app_name)
            if not success:
                # Try launching then focusing
                self.launch_app(app_name)
                time.sleep(1)
                success = self.focus_app(app_name)
            return success
        except Exception as e:
            logger.error(f"ensure_window_foreground error: {e}")
            return False

    def draw_in_paint(self, instructions: str = '') -> bool:
        """Open MS Paint and perform a drawing based on instructions."""
        try:
            if not self.launch_app('paint'):
                return False
            time.sleep(1.2)

            self.focus_app('mspaint')
            time.sleep(0.4)

            screen_w, screen_h = pyautogui.size()
            cx, cy = screen_w // 2, screen_h // 2

            instr = (instructions or '').lower().strip()
            for prefix in ('draw ', 'sketch ', 'doodle '):
                if instr.startswith(prefix):
                    instr = instr[len(prefix):].strip()
                    break

            if 'doremon' in instr or 'doraemon' in instr:
                self._draw_doraemon(cx, cy)
            elif 'mickey' in instr or 'mouse' in instr:
                self._draw_mickey(cx, cy)
            elif 'phone' in instr or 'mobile' in instr or 'cell' in instr:
                self._draw_phone(cx, cy)
            elif 'circle' in instr or 'dot' in instr:
                self._draw_circle(cx, cy, 100)
            elif 'square' in instr or 'rectangle' in instr:
                self._draw_rectangle(cx, cy, 200, 140)
            else:
                self._draw_doodle(cx, cy)

            return True
        except Exception as e:
            logger.error(f"draw_in_paint error: {e}")
            return False

    def _draw_circle(self, x: int, y: int, radius: int, steps: int = 50) -> None:
        import math
        pyautogui.moveTo(x + radius, y)
        pyautogui.mouseDown()
        for i in range(steps + 1):
            angle = (i / steps) * 2 * math.pi
            px = x + int(radius * math.cos(angle))
            py = y + int(radius * math.sin(angle))
            pyautogui.moveTo(px, py, duration=0.008)
        pyautogui.mouseUp()

    def _draw_rectangle(self, x: int, y: int, width: int, height: int) -> None:
        left = x - width // 2
        top = y - height // 2
        pyautogui.moveTo(left, top)
        pyautogui.mouseDown()
        pyautogui.moveTo(left + width, top, duration=0.15)
        pyautogui.moveTo(left + width, top + height, duration=0.15)
        pyautogui.moveTo(left, top + height, duration=0.15)
        pyautogui.moveTo(left, top, duration=0.15)
        pyautogui.mouseUp()

    def _draw_doodle(self, cx: int, cy: int) -> None:
        import random
        for _ in range(4):
            sx = cx + random.randint(-200, 200)
            sy = cy + random.randint(-150, 150)
            ex = cx + random.randint(-200, 200)
            ey = cy + random.randint(-150, 150)
            pyautogui.moveTo(sx, sy)
            pyautogui.dragTo(ex, ey, duration=0.6)

    def _draw_doraemon(self, cx: int, cy: int) -> None:
        import math
        # Head
        self._draw_circle(cx, cy, 120)
        # Eyes and pupils
        self._draw_circle(cx - 45, cy - 35, 18)
        self._draw_circle(cx + 45, cy - 35, 18)
        self._draw_circle(cx - 45, cy - 35, 6)
        self._draw_circle(cx + 45, cy - 35, 6)
        # Nose
        self._draw_circle(cx, cy - 10, 12)
        # Whiskers
        self._draw_whiskers(cx, cy)
        # Smile
        pyautogui.moveTo(cx - 50, cy + 20)
        pyautogui.mouseDown()
        for angle in range(210, 331, 10):
            rad = math.radians(angle)
            px = cx + int(70 * math.cos(rad))
            py = cy + int(70 * math.sin(rad))
            pyautogui.moveTo(px, py, duration=0.01)
        pyautogui.mouseUp()
        # Collar
        pyautogui.moveTo(cx - 75, cy + 110)
        pyautogui.dragTo(cx + 75, cy + 110, duration=0.2)
        # Pocket
        self._draw_circle(cx, cy + 170, 35)

    def _draw_mickey(self, cx: int, cy: int) -> None:
        self._draw_circle(cx, cy, 120)
        self._draw_circle(cx - 90, cy - 90, 60)
        self._draw_circle(cx + 90, cy - 90, 60)

    def _draw_phone(self, cx: int, cy: int) -> None:
        width, height = 140, 260
        left = cx - width // 2
        top = cy - height // 2
        pyautogui.moveTo(left, top)
        pyautogui.mouseDown()
        pyautogui.moveTo(left + width, top, duration=0.15)
        pyautogui.moveTo(left + width, top + height, duration=0.15)
        pyautogui.moveTo(left, top + height, duration=0.15)
        pyautogui.moveTo(left, top, duration=0.15)
        pyautogui.mouseUp()
        # Screen
        self._draw_rectangle(cx, cy, 100, 200)
        # Home button
        self._draw_circle(cx, cy + height // 2 - 20, 8)

    def _draw_whiskers(self, cx: int, cy: int) -> None:
        offsets = [(-20, -5), (-20, 0), (-20, 5)]
        for dy in offsets:
            pyautogui.moveTo(cx - 60, cy + dy[1])
            pyautogui.dragTo(cx - 120, cy + dy[1], duration=0.15)
        for dy in offsets:
            pyautogui.moveTo(cx + 60, cy + dy[1])
            pyautogui.dragTo(cx + 120, cy + dy[1], duration=0.15)

    def search_image(self, query: str) -> bool:
        try:
            url = f"https://www.google.com/search?tbm=isch&q={urllib.parse.quote_plus(query)}"
            return self.open_url(url)
        except Exception as e:
            logger.error(f"search_image error: {e}")
            return False

    def write_in_word(self, text: str, new_doc: bool = True) -> bool:
        """Open Word and write text into a document using COM automation."""
        try:
            try:
                from win32com.client import Dispatch
            except Exception:
                logger.error('pywin32 not available; cannot automate Word')
                return False

            word = Dispatch('Word.Application')
            word.Visible = True
            if new_doc:
                doc = word.Documents.Add()
            else:
                if word.Documents.Count > 0:
                    doc = word.ActiveDocument
                else:
                    doc = word.Documents.Add()

            doc.Content.Text = text
            # Try to save; if save fails, leave document open
            try:
                save_path = str(Path.home() / 'Documents' / 'jarvis_written.docx')
                # Use SaveAs2 when available
                if hasattr(doc, 'SaveAs2'):
                    doc.SaveAs2(save_path)
                else:
                    doc.SaveAs(save_path)
            except Exception:
                logger.warning('Could not save Word document; leaving unsaved document open')
            return True
        except Exception as e:
            logger.error(f"write_in_word error: {e}")
            return False

    def excel_set_formula(self, cell: str = 'A1', formula: str = '=1+1') -> bool:
        """Open Excel and set a formula/value in a cell via COM automation."""
        try:
            try:
                from win32com.client import Dispatch
            except Exception:
                logger.error('pywin32 not available; cannot automate Excel')
                return False

            xl = Dispatch('Excel.Application')
            xl.Visible = True
            wb = xl.Workbooks.Add()
            ws = wb.Worksheets(1)

            # If formula doesn't start with '=' assume it's a plain expression
            if not formula.startswith('='):
                formula = '=' + formula

            ws.Range(cell).Formula = formula
            return True
        except Exception as e:
            logger.error(f"excel_set_formula error: {e}")
            return False

    def calc_in_calculator(self, expression: str) -> bool:
        """Open Windows Calculator and type an expression, then press Enter."""
        try:
            if not self.launch_app('calculator'):
                return False
            time.sleep(0.8)
            # Focus calculator
            self.focus_app('calculator')
            time.sleep(0.2)
            # Type expression and press enter
            # Replace multiply sign if spoken as 'x'
            expr = expression.replace('x', '*')
            pyautogui.write(expr, interval=0.01)
            pyautogui.press('enter')
            return True
        except Exception as e:
            logger.error(f"calc_in_calculator error: {e}")
            return False
    
    def press_key(self, key: str, presses: int = 1, interval: float = 0.1) -> bool:
        """Press a key or key combination."""
        try:
            pyautogui.press(key, presses=presses, interval=interval)
            return True
        except Exception as e:
            logger.error(f"Press key error: {e}")
            return False
    
    def hotkey(self, *keys) -> bool:
        """Press key combination (e.g., 'ctrl', 'c')."""
        try:
            pyautogui.hotkey(*keys)
            return True
        except Exception as e:
            logger.error(f"Hotkey error: {e}")
            return False
    
    def click(self, x: int = None, y: int = None, button: str = 'left') -> bool:
        """Click at position or current mouse position."""
        try:
            pyautogui.click(x, y, button=button)
            return True
        except Exception as e:
            logger.error(f"Click error: {e}")
            return False
    
    def screenshot(self, path: str = None) -> Optional[str]:
        """Take screenshot."""
        try:
            if path is None:
                path = Path.home() / "Pictures" / f"jarvis_screenshot_{int(__import__('time').time())}.png"
            path = Path(path).expanduser().resolve()
            path.parent.mkdir(parents=True, exist_ok=True)
            
            img = pyautogui.screenshot()
            img.save(str(path))
            logger.info(f"Screenshot saved: {path}")
            return str(path)
        except Exception as e:
            logger.error(f"Screenshot error: {e}")
            return None
    
    # ==================== CLIPBOARD ====================
    
    def get_clipboard(self) -> str:
        """Get clipboard text."""
        try:
            import win32clipboard
            win32clipboard.OpenClipboard()
            data = win32clipboard.GetClipboardData(win32con.CF_UNICODETEXT)
            win32clipboard.CloseClipboard()
            return data
        except Exception:
            return ""
    
    def set_clipboard(self, text: str) -> bool:
        """Set clipboard text."""
        try:
            import win32clipboard
            win32clipboard.OpenClipboard()
            win32clipboard.EmptyClipboard()
            win32clipboard.SetClipboardData(win32con.CF_UNICODETEXT, text)
            win32clipboard.CloseClipboard()
            return True
        except Exception as e:
            logger.error(f"Set clipboard error: {e}")
            return False
    
    # ==================== WEB / SYSTEM ====================
    
    def open_url(self, url: str) -> bool:
        """Open URL in default browser."""
        try:
            webbrowser.open(url)
            return True
        except Exception as e:
            logger.error(f"Open URL error: {e}")
            return False
    
    def run_command(self, command: str, shell: bool = True, capture: bool = True) -> Dict:
        """Run shell command."""
        if not self._confirm("run shell command", command):
            return {'success': False, 'error': 'Action cancelled by user safety check'}
        try:
            result = subprocess.run(
                command,
                shell=shell,
                capture_output=capture,
                text=True,
                timeout=30
            )
            return {
                'success': result.returncode == 0,
                'stdout': result.stdout,
                'stderr': result.stderr,
                'returncode': result.returncode
            }
        except subprocess.TimeoutExpired:
            return {'success': False, 'error': 'Command timed out'}
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def set_volume(self, level: int) -> bool:
        """Set system volume (0-100)."""
        try:
            from ctypes import cast, POINTER
            from comtypes import CLSCTX_ALL
            from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
            
            devices = AudioUtilities.GetSpeakers()
            interface = devices.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
            volume = cast(interface, POINTER(IAudioEndpointVolume))
            volume.SetMasterVolumeLevelScalar(level / 100.0, None)
            return True
        except Exception as e:
            logger.error(f"Set volume error: {e}")
            # Fallback: use nircmd if available
            return self.run_command(f"nircmd.exe setsysvolume {int(level * 655.35)}")['success']
    
    def get_volume(self) -> int:
        """Get current system volume (0-100)."""
        try:
            from ctypes import cast, POINTER
            from comtypes import CLSCTX_ALL
            from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
            
            devices = AudioUtilities.GetSpeakers()
            interface = devices.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
            volume = cast(interface, POINTER(IAudioEndpointVolume))
            return int(volume.GetMasterVolumeLevelScalar() * 100)
        except Exception:
            return 50  # Default

    def move_mouse(self, x: int, y: int, duration: float = 0.2) -> bool:
        """Move mouse to coordinates x, y."""
        try:
            pyautogui.moveTo(x, y, duration=duration)
            return True
        except Exception as e:
            logger.error(f"Move mouse error: {e}")
            return False

    def double_click(self, x: int = None, y: int = None, button: str = 'left') -> bool:
        """Double click at coordinates x, y."""
        try:
            pyautogui.doubleClick(x, y, button=button)
            return True
        except Exception as e:
            logger.error(f"Double click error: {e}")
            return False

    def right_click(self, x: int = None, y: int = None) -> bool:
        """Right click at coordinates x, y."""
        try:
            pyautogui.rightClick(x, y)
            return True
        except Exception as e:
            logger.error(f"Right click error: {e}")
            return False

    def scroll(self, clicks: int, x: int = None, y: int = None) -> bool:
        """Scroll mouse. positive clicks for up, negative for down."""
        try:
            if x is not None and y is not None:
                pyautogui.moveTo(x, y)
            pyautogui.scroll(clicks)
            return True
        except Exception as e:
            logger.error(f"Scroll error: {e}")
            return False

    def drag_and_drop(self, x1: int, y1: int, x2: int, y2: int, duration: float = 0.5) -> bool:
        """Drag from x1, y1 and drop at x2, y2."""
        try:
            pyautogui.moveTo(x1, y1)
            pyautogui.dragTo(x2, y2, duration=duration, button='left')
            return True
        except Exception as e:
            logger.error(f"Drag and drop error: {e}")
            return False

    def hover(self, x: int, y: int, duration: float = 0.2) -> bool:
        """Hover mouse at x, y."""
        try:
            pyautogui.moveTo(x, y, duration=duration)
            return True
        except Exception as e:
            logger.error(f"Hover error: {e}")
            return False


# Global automation instance
automation = AutomationEngine()