#!/usr/bin/env python3
"""
JARVIS - Personal AI Assistant for Windows
Main entry point.
"""
import sys
import time
import signal
import argparse
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from core.config import config
from core.logger import logger, setup_logger
from modules.voice import voice
from modules.automation import automation
from modules.ai_brain import ai_brain
from modules.command_parser import parser
from modules.context import session_context


class Jarvis:
    """Main JARVIS application class."""
    
    def __init__(self, args):
        self.args = args
        self.running = False
        self.mode = args.mode  # 'voice', 'text', 'single'
        self.single_command = args.command
        
        # Setup signal handlers
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
    
    def _signal_handler(self, signum, frame):
        """Handle shutdown signals."""
        logger.info("Shutdown signal received")
        self.running = False
        voice.stop_speaking()
        print("\nJARVIS shutting down...")
        sys.exit(0)
    
    def run(self):
        """Run JARVIS in selected mode."""
        logger.info(f"Starting JARVIS in {self.mode} mode")
        
        # Greeting only for voice mode
        if self.mode == 'voice':
            voice.say("JARVIS online. How can I help you?", blocking=True)
        
        if self.mode == 'single':
            self._run_single_command()
        elif self.mode == 'text':
            self._run_text_mode()
        elif self.mode == 'voice':
            self._run_voice_mode()
        else:
            logger.error(f"Unknown mode: {self.mode}")
            sys.exit(1)
    
    def _run_single_command(self):
        """Execute a single command and exit."""
        if not self.single_command:
            logger.error("No command provided for single mode")
            return
        
        logger.info(f"Executing single command: {self.single_command}")
        self._process_input(self.single_command)
    
    def _run_text_mode(self):
        """Run interactive text mode."""
        self.running = True
        session_context.in_conversation = True
        print("\n" + "="*50)
        print("JARVIS Text Mode - Type 'exit' or 'quit' to quit")
        print("="*50 + "\n")
        
        while self.running:
            try:
                print("You: ", end='', flush=True)
                user_input = input().strip()
                if not user_input:
                    continue
                
                if user_input.lower() in ('exit', 'quit', 'bye'):
                    voice.say("Goodbye!", blocking=True)
                    break
                
                self._process_input(user_input)
                
            except KeyboardInterrupt:
                print()
                break
            except EOFError:
                print("\nInput stream closed. Exiting text mode.")
                break
            except Exception as e:
                logger.error(f"Text mode error: {e}")
                print(f"Error: {e}")
    
    def _run_voice_mode(self):
        """Run continuous voice mode — keeps listening after each task."""
        self.running = True
        wake_word = config.get('jarvis.wake_word', 'jarvis')
        continuous = config.get('jarvis.continuous_mode', True)
        always_listen = config.get('jarvis.always_listen', False)

        if always_listen:
            voice.active_session = True
            session_context.in_conversation = True
            print("\nJARVIS Always-Listen Mode — speak your commands anytime")
        elif continuous:
            print(f"\nJARVIS Continuous Mode — say '{wake_word}' once, then keep giving commands")
            print(f"Say 'go to sleep' to pause. Press Ctrl+C to exit\n")
        else:
            print(f"\nJARVIS Voice Mode — Say '{wake_word}' to activate")
            print("Press Ctrl+C to exit\n")

        while self.running:
            try:
                if not voice.active_session and not always_listen:
                    print(f"[Waiting for '{wake_word}'...]")
                    if voice.wait_for_wake_word(wake_word):
                        voice.active_session = True
                        session_context.in_conversation = True
                        voice.say("I'm listening.", blocking=True)
                    else:
                        continue

                print("[Listening...]")
                command = voice.listen_for_command(active_session=voice.active_session or always_listen)

                if command == '__SLEEP__':
                    voice.active_session = False
                    session_context.in_conversation = False
                    voice.say("Going to sleep. Say jarvis when you need me.", blocking=True)
                    continue

                if not command:
                    if voice.active_session or always_listen:
                        # Stay in session — just keep listening
                        continue
                    voice.say("I didn't catch that.")
                    continue

                # Wake word detected inline without active session yet
                if not voice.active_session and voice.is_wake_in_text(command, wake_word):
                    voice.active_session = True
                    session_context.in_conversation = True
                    command = voice.strip_wake_word(command, wake_word)
                    if not command:
                        voice.say("Yes?", blocking=True)
                        command = voice.listen(
                            timeout=config.get('jarvis.response_timeout', 15),
                            phrase_time_limit=config.get('voice.phrase_time_limit', 25),
                        )
                        if not command:
                            continue

                print(f"You: {command}")
                self._process_input(command)

                # After task: stay active, listen again immediately
                if continuous and not always_listen:
                    voice.active_session = True
                    session_context.in_conversation = True

            except KeyboardInterrupt:
                break
            except Exception as e:
                logger.error(f"Voice mode error: {e}")
                time.sleep(1)
    
    def _process_input(self, user_input: str):
        """Process user input through command parser or AI brain."""
        logger.info(f"Processing: {user_input}")
        session_context.set_last_command(user_input)
        session_context.start_task()

        try:
            self._process_input_inner(user_input)
        finally:
            session_context.end_task()
    
    def _process_input_inner(self, user_input: str):
        """Inner processing logic."""
        # VS Code context: try vscode handler when active or mentioned
        try:
            from modules.vscode_handler import vscode_handler
            vscode_mentioned = 'vscode' in user_input.lower() or 'vs code' in user_input.lower()
            if vscode_handler.is_vscode_active() or vscode_mentioned:
                parsed_vscode = vscode_handler.parse_command(user_input)
                if parsed_vscode:
                    action, params = parsed_vscode
                    logger.info(f"VS Code command: {action}")
                    result = vscode_handler.execute(action, params)
                    if result.get('success'):
                        session_context.set_app('vscode')
                        return
        except Exception as e:
            logger.debug(f"VS Code handler skip: {e}")

        # Direct command parser
        parsed = parser.parse(user_input)
        if parsed:
            logger.info(f"Parsed as direct command: {parsed.action}")
            result = parser.execute(parsed)
            
            if result.get('wait_for_wake'):
                return
            
            if not result.get('success'):
                if getattr(ai_brain, 'client', None):
                    logger.info("Direct command failed, trying AI brain")
                    self._process_with_ai(user_input)
            return
        
        # AI brain
        if getattr(ai_brain, 'client', None):
            self._process_with_ai(user_input)
        else:
            voice.say("AI is not configured. Please set up an API key.", blocking=True)
    
    def _process_with_ai(self, user_input: str):
        """Process input using AI brain."""
        def voice_callback(text: str):
            voice.say(text, blocking=False)
        
        response = ai_brain.process_and_execute(user_input, voice_callback)
        
        if response.text:
            voice.say(response.text, blocking=True)
        
        if response.actions:
            logger.info(f"Executed {len(response.actions)} actions")


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="JARVIS - Personal AI Assistant for Windows",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py                           # Voice mode (continuous listening)
  python main.py --mode text               # Text interactive mode
  python main.py --mode single -c "open notepad"
  python main.py --mode single -c "open vscode and write pyramid code in python"
        """
    )
    
    parser.add_argument(
        '--mode', '-m',
        choices=['voice', 'text', 'single'],
        default='voice',
        help='Operating mode (default: voice)'
    )
    parser.add_argument(
        '--command', '-c',
        type=str,
        help='Command to execute in single mode'
    )
    parser.add_argument(
        '--config', '-f',
        type=str,
        help='Path to config file'
    )
    parser.add_argument(
        '--debug', '-d',
        action='store_true',
        help='Enable debug logging'
    )
    
    args = parser.parse_args()
    
    if args.debug:
        import logging
        logging.getLogger('jarvis').setLevel(logging.DEBUG)
        logger.setLevel(logging.DEBUG)
    
    app = Jarvis(args)
    app.run()


if __name__ == '__main__':
    main()
