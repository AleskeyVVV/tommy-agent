import logging
import os
import re
from datetime import datetime


def sanitize_log_message(message: str) -> str:
    """
    Remove sensitive information from log messages.

    Args:
        message: Original log message

    Returns:
        Sanitized message with sensitive data redacted
    """
    if not isinstance(message, str):
        return str(message)

    # Redact potential API tokens (long alphanumeric strings with special chars)
    message = re.sub(r'ATATT3[A-Za-z0-9_=-]{50,}', '[REDACTED_TOKEN]', message)

    # Redact potential Telegram bot tokens (numbers:letters format)
    message = re.sub(r'\d+:[A-Za-z0-9_-]{35}', '[REDACTED_BOT_TOKEN]', message)

    # Redact email addresses
    message = re.sub(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b', '[REDACTED_EMAIL]', message)

    # Redact passwords
    message = re.sub(r'password["\s:=]+[^\s"\',}]+', 'password=[REDACTED]', message, flags=re.IGNORECASE)

    # Redact API keys (common patterns)
    message = re.sub(r'["\']?(api[_-]?key|token|secret)["\']?\s*[:=]\s*["\']?([^\s"\',}]{10,})["\']?',
                     r'\1=[REDACTED]', message, flags=re.IGNORECASE)

    return message


def setup_logger():
    """Setup application logger."""
    log_level = os.getenv('LOG_LEVEL', 'INFO').upper()

    # Create logs directory if it doesn't exist
    log_dir = os.path.join(os.path.dirname(__file__), 'logs')
    os.makedirs(log_dir, exist_ok=True)

    # Setup logging format
    log_format = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    date_format = '%Y-%m-%d %H:%M:%S'

    # Create logger
    logger = logging.getLogger('telegram_jira_bot')
    logger.setLevel(getattr(logging, log_level, logging.INFO))

    # Clear existing handlers
    logger.handlers.clear()

    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setLevel(getattr(logging, log_level, logging.INFO))
    console_formatter = logging.Formatter(log_format, datefmt=date_format)
    console_handler.setFormatter(console_formatter)
    logger.addHandler(console_handler)

    # File handler (with date in filename)
    log_file = os.path.join(log_dir, f'bot_{datetime.now().strftime("%Y%m%d")}.log')
    file_handler = logging.FileHandler(log_file, encoding='utf-8')
    file_handler.setLevel(logging.DEBUG)
    file_formatter = logging.Formatter(log_format, datefmt=date_format)
    file_handler.setFormatter(file_formatter)
    logger.addHandler(file_handler)

    return logger


logger = setup_logger()


class SecureLogger:
    """Wrapper to sanitize all log messages."""

    def __init__(self, logger_instance):
        self.logger = logger_instance

    def _sanitize_and_log(self, level, message, *args, **kwargs):
        """Sanitize message before logging."""
        sanitized_msg = sanitize_log_message(str(message))
        if args:
            sanitized_args = [sanitize_log_message(str(arg)) for arg in args]
            getattr(self.logger, level)(sanitized_msg, *sanitized_args, **kwargs)
        else:
            getattr(self.logger, level)(sanitized_msg, **kwargs)

    def debug(self, message, *args, **kwargs):
        self._sanitize_and_log('debug', message, *args, **kwargs)

    def info(self, message, *args, **kwargs):
        self._sanitize_and_log('info', message, *args, **kwargs)

    def warning(self, message, *args, **kwargs):
        self._sanitize_and_log('warning', message, *args, **kwargs)

    def error(self, message, *args, **kwargs):
        self._sanitize_and_log('error', message, *args, **kwargs)

    def critical(self, message, *args, **kwargs):
        self._sanitize_and_log('critical', message, *args, **kwargs)

    def exception(self, message, *args, **kwargs):
        sanitized_msg = sanitize_log_message(str(message))
        self.logger.exception(sanitized_msg, *args, **kwargs)

    def setLevel(self, level):
        self.logger.setLevel(level)


# Replace logger with secure wrapper
logger = SecureLogger(logger)
