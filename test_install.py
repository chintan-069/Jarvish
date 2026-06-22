#!/usr/bin/env python3
"""
Installation test script for JARVIS.
Run this after installing dependencies to verify everything works.
"""
import sys
import subprocess
from pathlib import Path

def test_import(module_name: str, pip_name: str = None) -> bool:
    """Test if a module can be imported."""
    try:
        __import__(module_name)
        print(f"  ✓ {module_name}")
        return True
    except ImportError as e:
        name = pip_name or module_name
        print(f"  ✗ {module_name} - Run: pip install {name}")
        return False

def test_pyaudio() -> bool:
    """Test PyAudio specifically."""
    try:
        import pyaudio
        pa = pyaudio.PyAudio()
        # Check for input devices
        count = pa.get_device_count()
        input_devices = 0
        for i in range(count):
            info = pa.get_device_info_by_index(i)
            if info['maxInputChannels'] > 0:
                input_devices += 1
        pa.terminate()
        print(f"  ✓ pyaudio ({input_devices} input device(s) found)")
        return True
    except Exception as e:
        print(f"  ✗ pyaudio - {e}")
        return False

def test_windows_apis() -> bool:
    """Test Windows-specific APIs."""
    try:
        import win32gui
        import win32con
        import win32api
        import win32process
        import win32clipboard
        print(f"  ✓ pywin32")
        return True
    except Exception as e:
        print(f"  ✗ pywin32 - {e}")
        return False

def test_automation() -> bool:
    """Test automation modules."""
    try:
        import pyautogui
        import psutil
        print(f"  ✓ pyautogui, psutil")
        return True
    except Exception as e:
        print(f"  ✗ automation - {e}")
        return False

def test_config() -> bool:
    """Test configuration loading."""
    try:
        sys.path.insert(0, str(Path(__file__).parent))
        from core.config import config
        name = config.get('jarvis.name')
        wake = config.get('jarvis.wake_word')
        print(f"  ✓ config (name: {name}, wake_word: {wake})")
        return True
    except Exception as e:
        print(f"  ✗ config - {e}")
        return False

def test_voice() -> bool:
    """Test voice modules (without speaking)."""
    try:
        sys.path.insert(0, str(Path(__file__).parent))
        from modules.voice import TTSEngine, STTEngine
        
        # Test TTS init
        tts = TTSEngine()
        print(f"  ✓ TTS engine initialized")
        
        # Test STT init (may fail without microphone)
        try:
            stt = STTEngine()
            print(f"  ✓ STT engine initialized")
        except Exception as e:
            print(f"  ⚠ STT engine: {e} (may need microphone)")
        
        return True
    except Exception as e:
        print(f"  ✗ voice - {e}")
        return False

def test_ai_brain() -> bool:
    """Test AI brain initialization."""
    try:
        sys.path.insert(0, str(Path(__file__).parent))
        from modules.ai_brain import ai_brain, AIBrain
        print(f"  ✓ AI Brain initialized (provider: {ai_brain.provider})")
        if not ai_brain.client:
            print(f"  ⚠ No LLM client - set API key in .env")
        return True
    except Exception as e:
        print(f"  ✗ ai_brain - {e}")
        return False

def test_automation_engine() -> bool:
    """Test automation engine."""
    try:
        sys.path.insert(0, str(Path(__file__).parent))
        from modules.automation import automation
        
        # Test system info
        info = automation.get_system_info()
        print(f"  ✓ System info: CPU {info.cpu_percent}%, RAM {info.memory_percent}%")
        
        # Test volume
        vol = automation.get_volume()
        print(f"  ✓ Volume: {vol}%")
        
        return True
    except Exception as e:
        print(f"  ✗ automation engine - {e}")
        return False

def test_command_parser() -> bool:
    """Test command parser."""
    try:
        sys.path.insert(0, str(Path(__file__).parent))
        from modules.command_parser import parser
        
        test_commands = [
            "open notepad",
            "volume 50",
            "system info",
            "list files in Documents",
            "snap left",
        ]
        
        for cmd in test_commands:
            parsed = parser.parse(cmd)
            if parsed:
                print(f"  ✓ Parsed: '{cmd}' -> {parsed.action}")
            else:
                print(f"  ✗ Failed to parse: '{cmd}'")
                return False
        return True
    except Exception as e:
        print(f"  ✗ command parser - {e}")
        return False

def main():
    print("=" * 50)
    print("JARVIS Installation Test")
    print("=" * 50)
    
    all_passed = True
    
    print("\n1. Core Dependencies:")
    all_passed &= test_import('yaml', 'pyyaml')
    all_passed &= test_import('dotenv', 'python-dotenv')
    all_passed &= test_import('rich')
    all_passed &= test_import('colorama')
    
    print("\n2. Audio:")
    all_passed &= test_pyaudio()
    all_passed &= test_import('speech_recognition', 'speechrecognition')
    all_passed &= test_import('pyttsx3')
    
    print("\n3. Windows APIs:")
    all_passed &= test_windows_apis()
    
    print("\n4. Automation:")
    all_passed &= test_automation()
    
    print("\n5. JARVIS Modules:")
    all_passed &= test_config()
    all_passed &= test_voice()
    all_passed &= test_ai_brain()
    all_passed &= test_automation_engine()
    all_passed &= test_command_parser()
    
    print("\n" + "=" * 50)
    if all_passed:
        print("✓ All tests passed! JARVIS is ready to run.")
        print("\nRun: python -m jarvis.main")
    else:
        print("✗ Some tests failed. Check errors above.")
        print("\nCommon fixes:")
        print("  - pip install -r requirements.txt")
        print("  - pip install pipwin && pipwin install pyaudio")
        print("  - Copy .env.example to .env and add API key")
        print("  - Copy config/local.yaml.example to config/local.yaml")
    print("=" * 50)
    
    return 0 if all_passed else 1

if __name__ == '__main__':
    sys.exit(main())