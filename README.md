# JARVIS - Personal AI Assistant for Windows

A modular, extensible AI assistant inspired by Iron Man's JARVIS. Built with Python for Windows automation, voice control, and LLM integration.

## Features

🎙️ **Voice Control** - Speech recognition (Google/Whisper) + Text-to-Speech (pyttsx3/Edge TTS)  
🤖 **AI Brain** - LLM-powered natural language understanding (OpenAI, Ollama, Anthropic)  
⚡ **System Automation** - App control, file ops, window management, input simulation  
🪟 **Window Management** - Snap, move, resize, focus windows  
📁 **File Operations** - List, read, create, delete, search, move files  
📊 **System Monitoring** - CPU, memory, disk, battery, processes  
🌐 **Web Integration** - Open URLs, search, run shell commands  
📋 **Clipboard** - Read/write clipboard content  
🔊 **Audio Control** - System volume get/set  

## Quick Start

### Prerequisites

- **Windows 10/11** (primary target)
- **Python 3.10+**
- **Microphone** for voice mode
- **OpenAI API key** (or Ollama for local LLM)

### Installation

```bash
# Clone or navigate to the jarvis directory
cd jarvis

# Create virtual environment
python -m venv .venv
.venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Install PyAudio (may need pre-built wheel on Windows)
pip install pipwin
pipwin install pyaudio

# Optional: For better TTS (Edge TTS)
pip install edge-tts

# Optional: For local LLM with Ollama
# Install Ollama from https://ollama.ai
# ollama pull llama3.1:8b
```

### Configuration

```bash
# Copy example configs
copy config\local.yaml.example config\local.yaml
copy .env.example .env

# Interactive provider setup (Groq, Gemini, OpenRouter, etc.)
python scripts\setup_provider.py

# Or manually edit .env with your API key and config\local.yaml
notepad .env
notepad config\local.yaml
```

### Free AI Providers

JARVIS supports many **free-tier** LLM providers. Pick one, get a key, and set `ai.provider` in `config/local.yaml`:

| Provider | Free Tier | Get Key | Config value |
|----------|-----------|---------|--------------|
| **Groq** (recommended) | 14,400 req/day | [console.groq.com](https://console.groq.com) | `groq` |
| **Google AI Studio** | 1,500 req/day | [aistudio.google.com](https://aistudio.google.com) | `gemini` |
| **OpenRouter** | Many free models | [openrouter.ai](https://openrouter.ai) | `openrouter` |
| **Together.ai** | $1 credit | [api.together.xyz](https://api.together.xyz) | `together` |
| **DeepInfra** | $1 credit | [deepinfra.com](https://deepinfra.com) | `deepinfra` |
| **NVIDIA** | Free tier | [build.nvidia.com](https://build.nvidia.com) | `nvidia` |
| **Cerebras** | Free inference | [cerebras.ai](https://cerebras.ai) | `cerebras` |
| **Hugging Face** | 30k req/month | [hf.co/settings/tokens](https://hf.co/settings/tokens) | `huggingface` |
| **Ollama** | Local (no key) | [ollama.ai](https://ollama.ai) | `ollama` |

Example `config/local.yaml` for Groq:
```yaml
ai:
  provider: "groq"
  model: "llama-3.1-70b-versatile"
  agent_mode: true   # multi-step tasks (open app → type → save)
```

Example `.env`:
```
GROQ_API_KEY=gsk_your_key_here
```

### Running

```bash
# Voice mode (default) - say "jarvis" to activate
python main.py

# Text interactive mode (easiest to test)
python main.py --mode text

# Single command
python main.py --mode single -c "open notepad"
python main.py --mode single -c "what's the cpu usage"
python main.py --mode single -c "open chrome and go to github.com"

# Debug mode
python main.py --debug
```

## Usage Examples

### Voice Commands (after saying "jarvis")

| Command | Action |
|---------|--------|
| "open chrome" | Launch Chrome |
| "close notepad" | Close Notepad |
| "switch to vscode" | Focus VS Code |
| "volume 50" | Set volume to 50% |
| "mute" / "unmute" | Toggle mute |
| "system status" | Show CPU, RAM, battery |
| "list files in Downloads" | List directory |
| "read file TODO.txt" | Read file content |
| "create file notes.txt with hello world" | Create file |
| "delete file old.txt" | Delete file |
| "search for python files" | Search files |
| "snap left" | Snap active window left |
| "screenshot" | Take screenshot |
| "copy hello world" | Set clipboard |
| "paste" | Read clipboard |
| "google python tutorials" | Web search |
| "run command dir" | Run shell command |
| "type hello world" | Type at cursor |
| "press enter" | Press key |
| "hotkey ctrl c" | Press Ctrl+C |

### Natural Language (AI Brain)

With an API key configured, you can speak or type naturally. **Agent mode** (enabled by default) lets JARVIS chain multiple steps:

- *"Open Notepad, type hello world, and save it as test.txt on Desktop"*
- *"JARVIS, open Chrome and go to github.com"*
- *"Find all PDF files in my Documents folder and tell me how many there are"*
- *"Take a screenshot and save it to my Pictures folder"*
- *"What's using the most CPU right now?"*
- *"Create a Python file that prints hello world"*
- *"Snap my browser to the left and Notepad to the right"*
- *"Run dir in Downloads and tell me the biggest files"*

### What JARVIS Can Do on Your PC

| Category | Examples |
|----------|----------|
| **Apps** | Open/close/focus Chrome, VS Code, Word, Paint, Calculator, etc. |
| **Files** | List, read, create, delete, search, move files in allowed folders |
| **Input** | Type text, press keys, hotkeys (Ctrl+C), click mouse |
| **Windows** | Snap left/right, move/resize windows, screenshots |
| **System** | CPU/RAM/disk/battery, running processes, volume control |
| **Shell** | Run PowerShell/CMD commands (`run_command`) |
| **Web** | Open URLs, Google search |
| **Office** | Word/Excel via COM (direct commands) |
| **VS Code** | Create files, terminal, format, save (when VS Code is focused) |

### Current Limits (honest)

JARVIS is **not** full "do literally anything" yet. It cannot:
- See your screen (no vision/UI understanding)
- Click buttons by name in arbitrary apps
- Access blocked folders (`C:\Windows`, Program Files)
- Run unlimited agent steps (default max: 5 per command)

For most daily tasks — open apps, files, typing, shell commands, window control — it works well today.

## Architecture

```
jarvis/
├── main.py                 # Entry point
├── requirements.txt        # Dependencies
├── config/
│   ├── settings.yaml       # Base configuration
│   ├── local.yaml          # Your overrides (gitignored)
│   └── local.yaml.example  # Template
├── core/
│   ├── config.py           # Configuration loader
│   └── logger.py           # Logging setup
├── modules/
│   ├── voice.py            # TTS + STT
│   ├── automation.py       # System automation
│   ├── ai_brain.py         # LLM integration
│   └── command_parser.py   # Direct command parsing
├── .env.example            # Environment template
└── README.md
```

## Extending JARVIS

### Adding New Commands

1. Add action to `ActionType` enum in `modules/ai_brain.py`
2. Add description in `_get_action_description()`
3. Add handler method `_action_your_action()`
4. Register in `self.actions` dict
5. Add pattern to `CommandParser._build_patterns()` for direct commands

### Adding New Modules

Create `modules/your_module.py`:
```python
from ..core.config import config
from ..core.logger import logger

class YourModule:
    def __init__(self):
        pass
    
    def your_function(self):
        pass

your_module = YourModule()
```

Import and use in `ai_brain.py` or `main.py`.

### Custom Wake Word

For production wake word detection, install Porcupine:
```bash
pip install pvporcupine
```
Then update `voice.py` to use `pvporcupine` instead of simple keyword matching.

## Configuration Reference

### Voice Settings
```yaml
voice:
  tts_engine: "pyttsx3"  # or "edge"
  rate: 180              # Words per minute
  volume: 0.9            # 0.0 - 1.0
  voice_id: null         # Specific voice ID
  
  stt_engine: "google"   # "google" or "whisper"
  language: "en-US"
  energy_threshold: 300  # Mic sensitivity
  pause_threshold: 0.8   # Silence timeout
```

### AI Settings
```yaml
ai:
  provider: "openai"     # "openai", "ollama"
  model: "gpt-4o-mini"
  temperature: 0.3
  max_tokens: 2000
```

### Automation Safety
```yaml
automation:
  confirm_destructive: true
  confirm_system_changes: true
  allowed_paths: [...]   # Paths JARVIS can access
  blocked_paths: [...]   # Paths JARVIS cannot access
```

## Troubleshooting

### Microphone not working
- Check Windows Privacy Settings → Microphone access
- Try `python -m speech_recognition` to test
- Adjust `energy_threshold` in config

### PyAudio install fails
```bash
pip install pipwin
pipwin install pyaudio
```

### TTS sounds robotic
- Use Edge TTS: `pip install edge-tts` and set `tts_engine: "edge"`
- Or install Windows Speech Platform voices

### AI not responding
- Check API key in `.env`
- Verify internet connection (for OpenAI)
- Check logs: `jarvis.log`

### Permission errors
- Run as Administrator for system-level operations
- Check `allowed_paths` / `blocked_paths` in config

## Security Considerations

⚠️ **Important**: JARVIS can execute system commands and access files.  
- Review `allowed_paths` and `blocked_paths` carefully
- Enable `confirm_destructive` for safety
- Don't run with untrusted input
- Consider running in a sandboxed environment

## Roadmap

- [ ] Porcupine wake word integration
- [ ] Local Whisper STT (offline)
- [ ] Edge TTS integration
- [ ] GUI dashboard (Flask/FastAPI + React)
- [ ] Plugin system
- [ ] Scheduled tasks / routines
- [ ] Home Assistant integration
- [ ] Mobile companion app

## License

MIT License - Feel free to modify and distribute.

## Contributing

Pull requests welcome! Please:
1. Fork the repo
2. Create feature branch
3. Add tests
4. Submit PR

---

**Built with ❤️ for Windows automation enthusiasts**