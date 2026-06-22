import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
from modules.command_parser import parser

cases = [
    'calculate 234*23 in calculator',
    'calculate 342432*23213/213211-232+1 in calculator'
]
for c in cases:
    print('Input:', c)
    p = parser.parse(c)
    print('Parsed:', p.action, p.params if p else None)
    if p:
        res = parser.execute(p)
        print('Result:', res)
    print('---')
