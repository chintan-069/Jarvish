import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
from modules.command_parser import parser

tests = [
    "open chrome",
    "open chrome and search todays weather",
    "open browser and search latest news",
    "open chrome and open youtube channel",
    "open paint",
    "open teams",
]

for t in tests:
    print('---')
    print('Input:', t)
    p = parser.parse(t)
    print('Parsed:', p.action, p.params if p else None)
    if p:
        res = parser.execute(p)
        print('Execute result:', res)
    else:
        print('No parse')
