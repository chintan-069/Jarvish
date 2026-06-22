"""
Logging configuration for JARVIS.
"""
import logging
import logging.handlers
from pathlib import Path
from typing import Optional

from .config import config


def setup_logger(name: str = "jarvis") -> logging.Logger:
    """Set up and return a configured logger."""
    logger = logging.getLogger(name)
    
    if logger.handlers:
        return logger  # Already configured
    
    log_level = getattr(logging, config.get('logging.level', 'INFO'))
    logger.setLevel(log_level)
    
    # Console handler with color support
    console_handler = logging.StreamHandler()
    console_handler.setLevel(log_level)
    
    # File handler with rotation
    log_file = config.get('logging.file', 'jarvis.log')
    log_path = Path(__file__).parent.parent / log_file
    log_path.parent.mkdir(parents=True, exist_ok=True)
    
    file_handler = logging.handlers.RotatingFileHandler(
        log_path,
        maxBytes=config.get('logging.max_size_mb', 10) * 1024 * 1024,
        backupCount=config.get('logging.backup_count', 3),
        encoding='utf-8'
    )
    file_handler.setLevel(log_level)
    
    # Formatters
    console_format = logging.Formatter(
        '%(asctime)s | %(levelname)-8s | %(name)s | %(message)s',
        datefmt='%H:%M:%S'
    )
    file_format = logging.Formatter(
        '%(asctime)s | %(levelname)-8s | %(name)s | %(funcName)s:%(lineno)d | %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    console_handler.setFormatter(console_format)
    file_handler.setFormatter(file_format)
    
    logger.addHandler(console_handler)
    logger.addHandler(file_handler)
    
    return logger


# Global logger
logger = setup_logger()