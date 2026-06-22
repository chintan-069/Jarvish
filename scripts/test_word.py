import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
from modules.automation import automation

print('Testing Word write...')
ok = automation.write_in_word('Hello from Jarvis automation test')
print('Result:', ok)
