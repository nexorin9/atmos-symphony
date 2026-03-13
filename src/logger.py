"""
Error logging and telemetry module for Atmos Symphony.

Provides structured logging for debugging and usage analytics.
"""

import logging
import os
import sys
import json
from datetime import datetime
from functools import wraps
from typing import Dict, Any, Optional
from dataclasses import dataclass, asdict
from collections import defaultdict


@dataclass
class LogEntry:
    """A single log entry for error tracking and analytics."""
    timestamp: str
    level: str
    module: str
    message: str
    error_type: Optional[str] = None
    user_agent: Optional[str] = None
    endpoint: Optional[str] = None
    extra: Optional[Dict[str, Any]] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert log entry to dictionary."""
        return asdict(self)

    def to_json(self) -> str:
        """Convert log entry to JSON string."""
        return json.dumps(self.to_dict())


class TelemetryLogger:
    """Logger for tracking errors and usage analytics."""

    def __init__(self, log_dir: Optional[str] = None, log_level: str = "INFO"):
        """Initialize the telemetry logger.

        Args:
            log_dir: Directory to store log files. Defaults to 'logs/'.
            log_level: Minimum log level (DEBUG, INFO, WARNING, ERROR, CRITICAL).
        """
        self.log_dir = log_dir or "logs"
        os.makedirs(self.log_dir, exist_ok=True)

        # Setup logging
        self.logger = logging.getLogger("atmos_symphony")

        # Convert string log level to logging constant
        level_map = {
            "DEBUG": logging.DEBUG,
            "INFO": logging.INFO,
            "WARNING": logging.WARNING,
            "ERROR": logging.ERROR,
            "CRITICAL": logging.CRITICAL
        }
        self.logger.setLevel(level_map.get(log_level.upper(), logging.INFO))

        # Avoid duplicate handlers
        if not self.logger.handlers:
            # File handler for detailed logs
            log_file = os.path.join(self.log_dir, "app.log")
            file_handler = logging.FileHandler(log_file, encoding='utf-8')
            file_handler.setLevel(logging.DEBUG)
            file_format = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            file_handler.setFormatter(file_format)
            self.logger.addHandler(file_handler)

            # Console handler for errors
            console_handler = logging.StreamHandler(sys.stdout)
            console_handler.setLevel(logging.INFO)
            console_format = logging.Formatter(
                '%(asctime)s - %(levelname)s - %(message)s'
            )
            console_handler.setFormatter(console_format)
            self.logger.addHandler(console_handler)

        self.error_count = 0
        self.request_count = 0
        self.error_patterns = defaultdict(int)  # Track common error patterns

    def log(
        self,
        level: str,
        module: str,
        message: str,
        error_type: Optional[str] = None,
        user_agent: Optional[str] = None,
        endpoint: Optional[str] = None,
        extra: Optional[Dict[str, Any]] = None
    ):
        """
        Log a message with optional telemetry data.

        Args:
            level: Log level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
            module: Source module name
            message: Log message
            error_type: Type/类别 of error (if applicable)
            user_agent: Client user agent string
            endpoint: API endpoint accessed
            extra: Additional context data
        """
        entry = LogEntry(
            timestamp=datetime.now().isoformat(),
            level=level.upper(),
            module=module,
            message=message,
            error_type=error_type,
            user_agent=user_agent,
            endpoint=endpoint,
            extra=extra
        )

        # Log to Python logger
        log_method = getattr(self.logger, level.lower(), self.logger.info)
        log_method(f"[{module}] {message}")

        # Write to error log file if level is ERROR or higher
        if level.upper() in ('ERROR', 'CRITICAL'):
            self._write_entry(entry)
            self.error_count += 1

        self.request_count += 1

    def _write_entry(self, entry: LogEntry):
        """Write error entry to error log file."""
        error_log = os.path.join(self.log_dir, "errors.jsonl")
        with open(error_log, 'a', encoding='utf-8') as f:
            f.write(entry.to_json() + '\n')

    def debug(self, message: str, module: str = "", **kwargs):
        """Log a debug message."""
        self.log('DEBUG', module, message, **kwargs)

    def info(self, message: str, module: str = "", **kwargs):
        """Log an info message."""
        self.log('INFO', module, message, **kwargs)

    def warning(self, message: str, module: str = "", **kwargs):
        """Log a warning message."""
        self.log('WARNING', module, message, **kwargs)

    def error(
        self,
        message: str,
        module: str = "",
        error_type: Optional[str] = None,
        exception: Optional[Exception] = None,
        **kwargs
    ):
        """
        Log an error message.

        Args:
            message: Error message
            module: Source module name
            error_type: Type/category of error
            exception: The exception object (optional)
            **kwargs: Additional data
        """
        extra = kwargs.get('extra', {})
        if exception:
            extra['exception_type'] = type(exception).__name__
            extra['exception_message'] = str(exception)
            kwargs['extra'] = extra

        self.log('ERROR', module, message, error_type=error_type, **kwargs)

    def get_stats(self) -> Dict[str, Any]:
        """Get logging statistics."""
        return {
            "total_requests": self.request_count,
            "total_errors": self.error_count,
            "log_dir": self.log_dir,
            "error_patterns": dict(self.error_patterns)
        }

    def track_error_pattern(self, pattern: str, count: int = 1):
        """
        Track a specific error pattern for analytics.

        Args:
            pattern: Description of the error pattern
            count: Number of occurrences to add
        """
        self.error_patterns[pattern] += count

    def get_error_patterns(self, limit: int = 10) -> Dict[str, int]:
        """
        Get the most common error patterns.

        Args:
            limit: Maximum number of patterns to return

        Returns:
            Dictionary of pattern names to occurrence counts
        """
        return dict(sorted(self.error_patterns.items(), key=lambda x: x[1], reverse=True)[:limit])


# Global logger instance
_logger: Optional[TelemetryLogger] = None


def get_logger(log_dir: Optional[str] = None, log_level: str = "INFO") -> TelemetryLogger:
    """
    Get or create the global logger instance.

    Args:
        log_dir: Directory for log files (only used for first call)
        log_level: Minimum log level (only used for first call)

    Returns:
        TelemetryLogger instance
    """
    global _logger
    if _logger is None:
        _logger = TelemetryLogger(log_dir, log_level)
    return _logger


def reset_logger():
    """Reset the global logger (for testing)."""
    global _logger
    _logger = None


def log_endpoint(endpoint_name: str):
    """
    Decorator to log API endpoint calls.

    Args:
        endpoint_name: Name of the endpoint to log
    """
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            logger = get_logger()

            # Try to get user agent from request context
            user_agent = None
            for arg in args:
                if hasattr(arg, 'headers'):
                    user_agent = arg.headers.get('user-agent')
                    break

            logger.info(
                module="api",
                message="endpoint_called",
                endpoint=endpoint_name,
                user_agent=user_agent
            )

            return func(*args, **kwargs)

        return wrapper
    return decorator


def track_errors(module: str):
    """
    Decorator to automatically track errors in a function.

    Args:
        module: Module name for logging
    """
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            logger = get_logger()
            try:
                return func(*args, **kwargs)
            except Exception as e:
                logger.error(
                    module,
                    f"Error in {func.__name__}",
                    error_type=type(e).__name__,
                    exception=e,
                    extra={"function": func.__name__}
                )
                raise

        return wrapper
    return decorator
