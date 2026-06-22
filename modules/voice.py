"""
Voice module for JARVIS - Text-to-Speech and Speech-to-Text.
"""
import threading
import queue
import time
from typing import Optional, Callable
from pathlib import Path

import pyttsx3
import speech_recognition as sr

from core.config import config
from core.logger import logger


class TTSEngine:
    """Text-to-Speech engine wrapper."""
    
    def __init__(self):
        self.engine = None
        self._init_engine()
        self._speech_queue = queue.Queue()
        self._speaking = False
        self._worker_thread = None
        self._stop_event = threading.Event()
    
    def _init_engine(self):
        """Initialize the TTS engine."""
        engine_type = config.get('voice.tts_engine', 'pyttsx3')
        
        if engine_type == 'pyttsx3':
            self.engine = pyttsx3.init()
            self._configure_pyttsx3()
        else:
            logger.warning(f"Unknown TTS engine: {engine_type}, falling back to pyttsx3")
            self.engine = pyttsx3.init()
            self._configure_pyttsx3()
    
    def _configure_pyttsx3(self):
        """Configure pyttsx3 settings."""
        rate = config.get('voice.rate', 180)
        volume = config.get('voice.volume', 0.9)
        voice_id = config.get('voice.voice_id')
        
        self.engine.setProperty('rate', rate)
        self.engine.setProperty('volume', volume)
        
        if voice_id:
            voices = self.engine.getProperty('voices')
            for voice in voices:
                if voice_id in voice.id:
                    self.engine.setProperty('voice', voice.id)
                    break
        
        logger.info(f"TTS configured: rate={rate}, volume={volume}")
    
    def speak(self, text: str, blocking: bool = False):
        """Speak text. If blocking=False, runs in background."""
        if not text or not text.strip():
            return
        
        logger.debug(f"TTS: {text[:100]}...")
        
        if blocking:
            self._speak_blocking(text)
        else:
            self._speech_queue.put(text)
            if not self._worker_thread or not self._worker_thread.is_alive():
                self._start_worker()
    
    def _speak_blocking(self, text: str):
        """Speak text synchronously."""
        try:
            self.engine.say(text)
            self.engine.runAndWait()
        except Exception as e:
            logger.error(f"TTS error: {e}")
    
    def _start_worker(self):
        """Start background speech worker."""
        self._stop_event.clear()
        self._worker_thread = threading.Thread(target=self._worker, daemon=True)
        self._worker_thread.start()
    
    def _worker(self):
        """Background worker to process speech queue."""
        while not self._stop_event.is_set():
            try:
                text = self._speech_queue.get(timeout=0.5)
                self._speaking = True
                self._speak_blocking(text)
                self._speaking = False
                self._speech_queue.task_done()
            except queue.Empty:
                continue
            except Exception as e:
                logger.error(f"TTS worker error: {e}")
                self._speaking = False
    
    def stop(self):
        """Stop current speech and clear queue."""
        self._stop_event.set()
        try:
            self.engine.stop()
        except Exception:
            pass
        # Clear queue
        while not self._speech_queue.empty():
            try:
                self._speech_queue.get_nowait()
                self._speech_queue.task_done()
            except queue.Empty:
                break
        self._speaking = False
    
    def is_speaking(self) -> bool:
        return self._speaking
    
    def wait_until_done(self, timeout: float = 30.0):
        """Wait for all queued speech to complete."""
        start = time.time()
        while self._speaking or not self._speech_queue.empty():
            if time.time() - start > timeout:
                break
            time.sleep(0.1)


class STTEngine:
    """Speech-to-Text engine wrapper."""
    
    def __init__(self):
        self.recognizer = sr.Recognizer()
        self.microphone = None
        self._configure_recognizer()
        self._init_microphone()
    
    def _configure_recognizer(self):
        """Configure speech recognizer settings."""
        self.recognizer.energy_threshold = config.get('voice.energy_threshold', 300)
        self.recognizer.pause_threshold = config.get('voice.pause_threshold', 0.8)
        self.recognizer.dynamic_energy_threshold = True
    
    def _init_microphone(self):
        """Initialize microphone."""
        try:
            self.microphone = sr.Microphone()
            with self.microphone as source:
                logger.info("Calibrating microphone for ambient noise...")
                self.recognizer.adjust_for_ambient_noise(source, duration=1)
            logger.info("Microphone ready")
        except Exception as e:
            logger.error(f"Microphone initialization failed: {e}")
            self.microphone = None
    
    def listen(self, timeout: float = 5, phrase_time_limit: float = 10) -> Optional[str]:
        """Listen for speech and return recognized text."""
        if not self.microphone:
            logger.error("Microphone not available")
            return None
        
        try:
            with self.microphone as source:
                logger.debug("Listening...")
                audio = self.recognizer.listen(
                    source,
                    timeout=timeout,
                    phrase_time_limit=phrase_time_limit
                )
            
            logger.debug("Processing speech...")
            text = self._recognize(audio)
            if text:
                logger.info(f"Recognized: {text}")
            return text
            
        except sr.WaitTimeoutError:
            logger.debug("Listening timeout")
            return None
        except Exception as e:
            logger.error(f"STT error: {e}")
            return None
    
    def _recognize(self, audio: sr.AudioData) -> Optional[str]:
        """Recognize speech using configured engine."""
        engine = config.get('voice.stt_engine', 'google')
        
        try:
            if engine == 'google':
                return self.recognizer.recognize_google(
                    audio,
                    language=config.get('voice.language', 'en-US')
                )
            elif engine == 'whisper':
                # Requires whisper.cpp or openai-whisper installed
                return self.recognizer.recognize_whisper(
                    audio,
                    language=config.get('voice.language', 'en').split('-')[0]
                )
            else:
                logger.warning(f"Unknown STT engine: {engine}")
                return None
        except sr.UnknownValueError:
            logger.debug("Could not understand audio")
            return None
        except sr.RequestError as e:
            logger.error(f"STT service error: {e}")
            return None
        except Exception as e:
            logger.error(f"Recognition error: {e}")
            return None
    
    def listen_for_wake_word(self, wake_word: str = "jarvis", timeout: float = None) -> bool:
        """Listen continuously for wake word. Returns True when heard."""
        if not self.microphone:
            return False
        
        wake_word = wake_word.lower()
        logger.info(f"Listening for wake word: '{wake_word}'...")
        
        while True:
            try:
                with self.microphone as source:
                    audio = self.recognizer.listen(source, timeout=1, phrase_time_limit=3)
                
                text = self._recognize(audio)
                if text and wake_word in text.lower():
                    logger.info(f"Wake word detected: {text}")
                    return True
                    
                    
            except sr.WaitTimeoutError:
                continue
            except Exception as e:
                logger.error(f"Wake word detection error: {e}")
                time.sleep(0.5)


class VoiceAssistant:
    """High-level voice interface combining TTS and STT."""
    
    SLEEP_PHRASES = (
        'go to sleep', 'sleep jarvis', 'stop listening', 'jarvis sleep',
        'goodbye jarvis', 'bye jarvis', 'stand down', 'stop jarvis',
    )
    
    def __init__(self):
        self.tts = TTSEngine()
        self.stt = STTEngine()
        self._listening = False
        self._active_session = False
    
    def say(self, text: str, blocking: bool = False):
        """Speak text."""
        self.tts.speak(text, blocking)
    
    def listen(self, timeout: float = 5, phrase_time_limit: float = None) -> Optional[str]:
        """Listen for a command."""
        if phrase_time_limit is None:
            phrase_time_limit = config.get('voice.phrase_time_limit', 20)
        return self.stt.listen(timeout=timeout, phrase_time_limit=phrase_time_limit)
    
    def wait_for_wake_word(self, wake_word: str = None) -> bool:
        """Wait for wake word."""
        wake_word = wake_word or config.get('jarvis.wake_word', 'jarvis')
        return self.stt.listen_for_wake_word(wake_word)
    
    def is_sleep_phrase(self, text: str) -> bool:
        """Check if user wants to end continuous listening."""
        if not text:
            return False
        lower = text.lower().strip()
        sleep_phrases = config.get('jarvis.sleep_phrases', list(self.SLEEP_PHRASES))
        return any(phrase in lower for phrase in sleep_phrases)
    
    def is_wake_in_text(self, text: str, wake_word: str = None) -> bool:
        """Check if wake word appears in recognized text."""
        if not text:
            return False
        wake_word = (wake_word or config.get('jarvis.wake_word', 'jarvis')).lower()
        return wake_word in text.lower()
    
    def strip_wake_word(self, text: str, wake_word: str = None) -> str:
        """Remove wake word prefix from command text."""
        if not text:
            return text
        wake_word = (wake_word or config.get('jarvis.wake_word', 'jarvis')).lower()
        lower = text.lower()
        if wake_word in lower:
            idx = lower.index(wake_word)
            return (text[:idx] + text[idx + len(wake_word):]).strip(' ,.')
        return text.strip()
    
    def listen_for_command(self, active_session: bool = False) -> Optional[str]:
        """
        Listen for a voice command. In active session, accepts speech without wake word.
        Returns None on timeout; returns '__SLEEP__' on sleep phrase.
        """
        wake_word = config.get('jarvis.wake_word', 'jarvis')
        timeout = config.get('jarvis.response_timeout', 15)
        phrase_limit = config.get('voice.phrase_time_limit', 25)

        # Don't listen while Jarvis is speaking
        self.tts.wait_until_done(timeout=5)

        text = self.listen(timeout=timeout, phrase_time_limit=phrase_limit)
        if not text:
            return None

        if self.is_sleep_phrase(text):
            return '__SLEEP__'

        if active_session:
            return self.strip_wake_word(text, wake_word) or text

        if self.is_wake_in_text(text, wake_word):
            command = self.strip_wake_word(text, wake_word)
            if command:
                return command
            # Wake word only — listen again for the actual command
            self.say("Yes?", blocking=True)
            return self.listen(timeout=timeout, phrase_time_limit=phrase_limit)

        return None
    
    def converse(self, prompt: str = None, timeout: float = 10) -> Optional[str]:
        """Speak prompt and listen for response."""
        if prompt:
            self.say(prompt, blocking=True)
        return self.listen(timeout=timeout)
    
    def stop_speaking(self):
        """Stop current speech."""
        self.tts.stop()
    
    @property
    def active_session(self) -> bool:
        return self._active_session
    
    @active_session.setter
    def active_session(self, value: bool):
        self._active_session = value


# Global voice instance
voice = VoiceAssistant()