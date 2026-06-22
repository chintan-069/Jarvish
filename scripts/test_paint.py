import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
from modules.automation import automation

print('Testing Paint draw...')
ok = automation.draw_in_paint('doremon')
print('Result:', ok)
