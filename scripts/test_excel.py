import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
from modules.automation import automation

print('Testing Excel set formula...')
ok = automation.excel_set_formula(cell='A1', formula='=234*23')
print('Result:', ok)
