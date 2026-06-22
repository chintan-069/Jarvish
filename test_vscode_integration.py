#!/usr/bin/env python3
"""
Quick test script to verify VS Code integration is working.
"""
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from core.config import config
from core.logger import logger, setup_logger
from modules.command_parser import parser
from modules.vscode_handler import vscode_handler

def test_vs_code_patterns():
    """Test VS Code command pattern recognition."""
    print("\n" + "="*60)
    print("Testing VS Code Pattern Recognition")
    print("="*60)
    
    test_commands = [
        "make file test.py",
        "create file pyramid.py",
        "open folder c:/projects/myproject",
        "open terminal",
        "write code for fibonacci in python",
        "generate code for sorting algorithm",
        "format code",
        "save file",
        "go to line 42",
        "search for function_name",
    ]
    
    print("\nTesting VS Code patterns:")
    for cmd in test_commands:
        match = vscode_handler.parse_command(cmd)
        if match:
            action, params = match
            print(f"✓ '{cmd}' → Action: {action}, Params: {params}")
        else:
            print(f"✗ '{cmd}' → No match")

def test_code_templates():
    """Test code template availability."""
    print("\n" + "="*60)
    print("Testing Code Templates")
    print("="*60)
    
    templates = vscode_handler.code_templates
    print(f"\nAvailable templates: {list(templates.keys())}")
    
    for template_name in templates:
        languages = list(templates[template_name].keys())
        print(f"  {template_name}: {', '.join(languages)}")

def test_command_parser_integration():
    """Test that parser integrates with VS Code handler."""
    print("\n" + "="*60)
    print("Testing Parser Integration with VS Code")
    print("="*60)
    
    test_input = "make file hello.py"
    print(f"\nParsing: '{test_input}'")
    
    parsed = parser.parse(test_input)
    if parsed:
        print(f"✓ Parsed successfully")
        print(f"  Action: {parsed.action}")
        print(f"  Params: {parsed.params}")
        print(f"  Raw: {parsed.raw}")
        print(f"  Confidence: {parsed.confidence}")
    else:
        print(f"✗ Failed to parse")

def test_ai_fallback():
    """Test AI error handling."""
    print("\n" + "="*60)
    print("Testing AI Error Handling & Fallback")
    print("="*60)
    
    from modules.ai_brain import ai_brain
    
    if not getattr(ai_brain, 'client', None):
        print("\n⚠ AI client not configured (expected for this test)")
        print("  Testing error recovery...")
        
        # Try to process a command that should fall back to parser
        response = ai_brain.process("open vscode")
        print(f"\n✓ AI fallback response: {response.text}")
        print(f"  Actions: {len(response.actions)}")
    else:
        print("\n✓ AI client is configured and ready")

if __name__ == '__main__':
    setup_logger()
    
    print("\n" + "█"*60)
    print("█" + " "*58 + "█")
    print("█" + "  VS Code Integration Test Suite".center(58) + "█")
    print("█" + " "*58 + "█")
    print("█"*60)
    
    try:
        test_vs_code_patterns()
        test_code_templates()
        test_command_parser_integration()
        test_ai_fallback()
        
        print("\n" + "█"*60)
        print("█ All tests completed!".ljust(59) + "█")
        print("█"*60 + "\n")
        
    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
