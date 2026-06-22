import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
from modules.command_parser import parser

examples = [
    'open pain and draw doremon exactly',
    'open paint and draw doremon exactly',
    'open paint and draw mickymouse',
    'draw mobilephone in paint',
    'draw doremon in paint',
    'open paint and draw blue doremon',
]

for e in examples:
    p = parser.parse(e)
    print('IN>', e)
    if p:
        print('OUT>', p.action, p.params)
    else:
        print('OUT> NONE')
    print('---')
