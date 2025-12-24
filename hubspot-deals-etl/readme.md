"""
Loki logging configuration for Data Extraction Service
"""
import logging
import json
import os
from datetime import datetime, timezone
from typing import Any, Dict, Optional, Callable, Type
import types

try:
    from config import get_config as _get_config
    def _get_config_instance() -> Any:
        """Wrapper to ensure get_config returns an instance"""
        result = _get_config()
        return result() if callable(result) else result
    get_config = _get_config_instance
except ImportError:
    def get_config():
        """Fallback config object with default attributes"""
        class Config:
            DLT_PIPELINE_NAME = "unknown_service"
            APP_VERSION = "unknown"
            LOG_LEVEL = "INFO"
            LOG_FILE_PATH = None
            LOG_FORMAT = "%(asctime)s [%(levelname)s] %(name)s: %(message)s"
            LOG_MAX_BYTES = 10 * 1024 * 1024
            LOG_BACKUP_COUNT = 5
        return Config()

class LokiJSONFormatter(logging.Formatter):
    """JSON formatter optimized for Loki ingestion with dynamic field support"""

    def __init__(self):
        super().__init__()
        self.config: Any = get_config()

    def format(self, record: logging.LogRecord) -> str:
        # safe attribute access from config with defaults
        service = getattr(self.config, "DLT_PIPELINE_NAME", "unknown_service")
        version = getattr(self.config, "APP_VERSION", "unknown")

        log_data: Dict[str, Any] = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno,
            "service": service,
            "environment": os.getenv("FLASK_ENV", "development"),
            "version": version,
        }

        # Reserved LogRecord attributes to ignore when copying extras
        reserved_attributes = {
            "name",
            "msg",
            "args",
            "levelname",
            "levelno",
            "pathname",
            "filename",
            "module",
            "exc_info",
            "exc_text",
            "stack_info",
            "lineno",
            "funcName",
            "created",
            "msecs",
            "relativeCreated",
            "thread",
            "threadName",
            "processName",
            "process",
            "getMessage",
        }

        # Add any additional attributes that aren't standard LogRecord attributes
        for key, value in record.__dict__.items():
            if key in reserved_attributes or key.startswith("_"):
                continue
            try:
                # Attempt JSON serialization to detect non-serializable objects
                json.dumps(value)
                log_data[key] = value
            except (TypeError, ValueError):
                # Fallback to string conversion for non-serializable values
                try:
                    log_data[key] = str(value)
                except Exception:
                    log_data[key] = "<unserializable>"

        # Add exception details if present
        if record.exc_info:
            log_data["exception"] = {
                "type": record.exc_info[0].__name__ if record.exc_info[0] else "",
                "message": str(record.exc_info[1]) if record.exc_info[1] else "",
                "traceback": self.formatException(record.exc_info),
            }

        return json.dumps(log_data, ensure_ascii=False)


def get_log_level_for_env() -> int:
    """Get appropriate log level based on environment"""
    config = get_config()

    # Use config's LOG_LEVEL if available, otherwise fallback to environment defaults
    log_level_attr = getattr(config, "LOG_LEVEL", None)
    if isinstance(log_level_attr, str):
        return getattr(logging, log_level_attr.upper(), logging.INFO)
    elif isinstance(log_level_attr, int):
        return log_level_attr

    env = os.getenv("FLASK_ENV", "development").lower()
    log_levels = {
        "development": logging.DEBUG,
        "testing": logging.WARNING,
        "staging": logging.INFO,
        "production": logging.INFO,
    }

    return log_levels.get(env, logging.INFO)


def setup_loki_logging() -> logging.Logger:
    """Setup logging configuration for Loki integration"""
    config = get_config()

    # Get log directory from config or environment; use safe defaults
    log_file_path = getattr(config, "LOG_FILE_PATH", None)
    if log_file_path:
        log_dir = os.path.dirname(log_file_path) or "."
        log_file = os.path.basename(log_file_path)
    else:
        log_dir = os.getenv("LOG_DIR", "./logs")
        log_file = os.getenv("LOG_FILE", "app.jsonl")

    log_format = os.getenv("LOG_FORMAT", "json").lower()

    # Ensure logs directory exists
    try:
        os.makedirs(log_dir, exist_ok=True)
    except Exception:
        # If directory creation fails, fall back to current dir
        log_dir = "."

    env_log_level = get_log_level_for_env()
    env = os.getenv("FLASK_ENV", "development").lower()

    json_formatter = LokiJSONFormatter()

    if log_format != "json":
        standard_formatter = logging.Formatter(
            getattr(config, "LOG_FORMAT", "%(asctime)s [%(levelname)s] %(name)s: %(message)s")
        )
        console_formatter = standard_formatter
        file_formatter = standard_formatter
    else:
        console_formatter = json_formatter
        file_formatter = json_formatter

    # Configure rotating file handler
    log_file_path = os.path.join(log_dir, log_file)
    from logging.handlers import RotatingFileHandler

    max_bytes = getattr(config, "LOG_MAX_BYTES", 10 * 1024 * 1024)
    backup_count = getattr(config, "LOG_BACKUP_COUNT", 5)

    file_handler = RotatingFileHandler(log_file_path, maxBytes=max_bytes, backupCount=backup_count)
    file_handler.setFormatter(file_formatter)
    file_handler.setLevel(logging.DEBUG)

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(console_formatter)
    console_handler.setLevel(env_log_level)

    root_logger = logging.getLogger()
    # Avoid adding duplicate handlers if already configured
    if not root_logger.handlers:
        root_logger.setLevel(logging.DEBUG)
        root_logger.addHandler(file_handler)
        root_logger.addHandler(console_handler)

    # Configure third-party log levels
    third_party_loggers = {
        "werkzeug": logging.WARNING,
        "urllib3": logging.WARNING,
        "requests": logging.INFO,
        "sqlalchemy.engine": logging.WARNING,
        "azure": logging.INFO,
        "msal": logging.INFO,
        "docker": logging.WARNING,
        "redis": logging.WARNING,
    }

    if env == "production":
        for logger_name in third_party_loggers:
            logging.getLogger(logger_name).setLevel(logging.ERROR)
    else:
        for logger_name, level in third_party_loggers.items():
            logging.getLogger(logger_name).setLevel(level)

    setup_logger = logging.getLogger(__name__)
    setup_logger.info(
        f"Logging configured for {env} environment",
        extra={
            "operation": "logging_setup",
            "environment": env,
            "console_level": logging.getLevelName(env_log_level),
            "file_level": "DEBUG",
            "log_file": log_file_path,
            "log_format": log_format,
            "max_bytes": max_bytes,
            "backup_count": backup_count,
            "console_format": "JSON" if log_format == "json" else "STANDARD",
            "file_format": "JSON" if log_format == "json" else "STANDARD",
        },
    )

    return root_logger


def get_logger(name: str) -> logging.Logger:
    """Get a logger with consistent configuration"""
    root_logger = logging.getLogger()
    if not root_logger.handlers:
        setup_loki_logging()
    return logging.getLogger(name)


def log_performance(operation_name: str) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    """Decorator for logging performance metrics"""
    def decorator(func: Callable[..., Any]) -> Callable[..., Any]:
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            logger: logging.Logger = get_logger(func.__module__)
            start_time = datetime.now(timezone.utc)

            try:
                result = func(*args, **kwargs)
                end_time = datetime.now(timezone.utc)
                duration_ms = (end_time - start_time).total_seconds() * 1000

                logger.info(
                    f"Performance: {operation_name} completed",
                    extra={
                        "operation": operation_name,
                        "duration_ms": round(duration_ms, 2),
                        "function": func.__name__,
                        "status": "success",
                    },
                )

                return result

            except Exception as e:
                end_time = datetime.now(timezone.utc)
                duration_ms = (end_time - start_time).total_seconds() * 1000

                logger.error(
                    f"Performance: {operation_name} failed",
                    extra={
                        "operation": operation_name,
                        "duration_ms": round(duration_ms, 2),
                        "function": func.__name__,
                        "status": "error",
                        "error": str(e),
                    },
                    exc_info=True,
                )
                raise

        return wrapper
    return decorator


class ContextLogger:
    """Context manager for adding consistent logging context"""

    def __init__(self, logger: logging.Logger, **context: Any):
        self.logger = logger
        self.context = context
        self.old_factory: Optional[Callable[..., logging.LogRecord]] = None

    def __enter__(self) -> logging.Logger:
        self.old_factory = logging.getLogRecordFactory()

        def record_factory(*args: Any, **kwargs: Any) -> logging.LogRecord:
            if self.old_factory is None:
                raise RuntimeError("Log record factory is None")
            record = self.old_factory(*args, **kwargs)
            for key, value in self.context.items():
                setattr(record, key, value)
            return record

        logging.setLogRecordFactory(record_factory)
        return self.logger

    def __exit__(self, exc_type: Optional[Type[BaseException]], exc_val: Optional[BaseException], exc_tb: Optional[types.TracebackType]) -> None:
        if self.old_factory is not None:
            logging.setLogRecordFactory(self.old_factory)


# Utility functions for common logging patterns


def log_request_start(logger: logging.Logger, request_id: str, operation: str, **extra_context: Any) -> None:
    """Log the start of a request/operation"""
    logger.info(
        f"Starting {operation}",
        extra={
            "request_id": request_id,
            "operation": f"{operation}_start",
            "phase": "start",
            **extra_context,
        },
    )


def log_request_end(logger: logging.Logger, request_id: str, operation: str, duration_ms: Optional[float] = None, **extra_context: Any) -> None:
    """Log the end of a request/operation"""
    extra: Dict[str, Any] = {
        "request_id": request_id,
        "operation": f"{operation}_end",
        "phase": "end",
        **extra_context,
    }

    if duration_ms is not None:
        extra["duration_ms"] = duration_ms

    logger.info(f"Completed {operation}", extra=extra)


def log_business_event(logger: logging.Logger, event_name: str, **context: Any) -> None:
    """Log important business events"""
    logger.info(
        f"Business Event: {event_name}",
        extra={
            "operation": "business_event",
            "event_name": event_name,
            "event_type": "business",
            **context,
        },
    )


def log_security_event(logger: logging.Logger, event_name: str, severity: str = "INFO", **context: Any) -> None:
    """Log security-related events"""
    log_level = getattr(logging, severity.upper(), logging.INFO)

    logger.log(
        log_level,
        f"Security Event: {event_name}",
        extra={
            "operation": "security_event",
            "event_name": event_name,
            "event_type": "security",
            "severity": severity,
            **context,
        },
    )


def log_api_call(logger: logging.Logger, api_name: str, method: str = "GET", status_code: Optional[int] = None, duration_ms: Optional[float] = None, **context: Any) -> None:
    """Log external API calls"""
    extra: Dict[str, Any] = {
        "operation": "api_call",
        "api_name": api_name,
        "api_method": method,
        **context,
    }

    if status_code is not None:
        extra["api_status_code"] = status_code
    if duration_ms is not None:
        extra["api_duration_ms"] = duration_ms

    if status_code and status_code >= 400:
        logger.warning(f"API call failed: {api_name}", extra=extra)
    else:
        logger.info(f"API call: {api_name}", extra=extra)


def configure_app_logging(app: Any) -> logging.Logger:
    """Configure Flask app-specific logging with request/response hooks"""
    # Guard against multiple registrations
    if hasattr(app, "_logging_configured"):
        return app.logger
    app._logging_configured = True
    config = get_config()

    # Set app logger level based on config
    app.logger.setLevel(get_log_level_for_env())

    # Add request/response logging hooks
    @app.before_request
    def before_request_handler(): # type: ignore [reportUnusedFunction]
        """Log incoming request details"""
        from flask import request, g
        import uuid

        request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
        g.request_id = request_id
        g.start_time = datetime.now(timezone.utc)

        logger = get_logger("app.request")
        logger.info(
            f"Request started: {request.method} {request.path}",
            extra={
                "request_id": request_id,
                "operation": "request_start",
                "debug_process": "request_lifecycle",
                "debug_step": "request_received",
                "method": request.method,
                "path": request.path,
                "remote_addr": request.remote_addr,
                "user_agent": request.headers.get("User-Agent", ""),
                "content_type": request.content_type,
                "content_length": request.content_length,
                "query_params": dict(request.args),
                "endpoint": request.endpoint,
            },
        )

    @app.after_request
    def after_request_handler(response: Any) -> Any:  # pylint: disable=unused-variable # type: ignore [reportUnusedFunction]
        """Log response details"""
        from flask import request, g

        request_id = getattr(g, "request_id", "unknown")
        start_time = getattr(g, "start_time", datetime.now(timezone.utc))
        duration_ms = (datetime.now(timezone.utc) - start_time).total_seconds() * 1000

        logger = get_logger("app.request")

        if response.status_code >= 500:
            log_level = logging.ERROR
        elif response.status_code >= 400:
            log_level = logging.WARNING
        else:
            log_level = logging.INFO

        response_size: Any = 0
        try:
            if hasattr(response, "direct_passthrough") and response.direct_passthrough:
                response_size = "passthrough"
            else:
                response_data = response.get_data()
                if response_data:
                    response_size = len(response_data)
        except Exception:
            response_size = "unknown"

        logger.log(
            log_level,
            f"Request completed: {request.method} {request.path} - {response.status_code}",
            extra={
                "request_id": request_id,
                "operation": "request_end",
                "debug_process": "request_lifecycle",
                "debug_step": "response_sent",
                "method": request.method,
                "path": request.path,
                "status_code": response.status_code,
                "duration_ms": round(duration_ms, 2),
                "response_size": response_size,
                "content_type": getattr(response, "content_type", None),
                "endpoint": request.endpoint,
            },
        )

        return response

    @app.teardown_request
    def log_request_teardown(exception: Optional[Exception]) -> None: # type: ignore [reportUnusedFunction]
        """Log request teardown and any exceptions"""
        from flask import request, g

        request_id = getattr(g, "request_id", "unknown")

        if exception:
            logger = get_logger("app.request")
            logger.error(
                f"Request failed with exception: {request.method} {request.path}",
                extra={
                    "request_id": request_id,
                    "operation": "request_exception",
                    "debug_process": "request_lifecycle",
                    "debug_step": "request_teardown_exception",
                    "method": request.method,
                    "path": request.path,
                    "exception_type": type(exception).__name__,
                    "error": str(exception),
                },
                exc_info=True,
            )

    # Error handlers
    @app.errorhandler(400)
    def handle_bad_request(error: Any) -> tuple[Dict[str, str], int]: # type: ignore [reportUnusedFunction]
        from flask import request, g

        request_id = getattr(g, "request_id", "unknown")
        logger = get_logger("app.error")

        logger.warning(
            f"Bad Request: {request.method} {request.path}",
            extra={
                "request_id": request_id,
                "operation": "error_400",
                "debug_process": "error_handling",
                "debug_step": "bad_request",
                "method": request.method,
                "path": request.path,
                "error_code": 400,
                "error_description": str(getattr(error, "description", "")),
            },
        )

        return {"error": "Bad Request", "message": getattr(error, "description", "Invalid request")}, 400

    @app.errorhandler(401)
    def handle_unauthorized(error: Any) -> tuple[Dict[str, str], int]: # type: ignore [reportUnusedFunction]
        from flask import request, g

        request_id = getattr(g, "request_id", "unknown")
        logger = get_logger("app.error")

        logger.warning(
            f"Unauthorized: {request.method} {request.path}",
            extra={
                "request_id": request_id,
                "operation": "error_401",
                "debug_process": "error_handling",
                "debug_step": "unauthorized",
                "method": request.method,
                "path": request.path,
                "error_code": 401,
                "remote_addr": request.remote_addr,
            },
        )

        return {"error": "Unauthorized", "message": "Authentication required"}, 401

    @app.errorhandler(404)
    def handle_not_found(error: Any) -> tuple[Dict[str, str], int]: # type: ignore [reportUnusedFunction]
        from flask import request, g

        request_id = getattr(g, "request_id", "unknown")
        logger = get_logger("app.error")

        logger.info(
            f"Not Found: {request.method} {request.path}",
            extra={
                "request_id": request_id,
                "operation": "error_404",
                "debug_process": "error_handling",
                "debug_step": "not_found",
                "method": request.method,
                "path": request.path,
                "error_code": 404,
                "remote_addr": request.remote_addr,
            },
        )

        return {"error": "Not Found", "message": "The requested resource was not found"}, 404

    @app.errorhandler(429)
    def handle_rate_limit(error: Any) -> tuple[Dict[str, str], int]: # type: ignore [reportUnusedFunction]
        from flask import request, g

        request_id = getattr(g, "request_id", "unknown")
        logger = get_logger("app.error")

        logger.warning(
            f"Rate Limited: {request.method} {request.path}",
            extra={
                "request_id": request_id,
                "operation": "error_429",
                "debug_process": "error_handling",
                "debug_step": "rate_limited",
                "method": request.method,
                "path": request.path,
                "error_code": 429,
                "remote_addr": request.remote_addr,
                "user_agent": request.headers.get("User-Agent", ""),
            },
        )

        return {"error": "Too Many Requests", "message": "Rate limit exceeded. Please try again later."}, 429

    @app.errorhandler(500)
    def handle_internal_error(error: Any) -> tuple[Dict[str, str], int]: # type: ignore [reportUnusedFunction]
        from flask import request, g

        request_id = getattr(g, "request_id", "unknown")
        logger = get_logger("app.error")

        logger.error(
            f"Internal Server Error: {request.method} {request.path}",
            extra={
                "request_id": request_id,
                "operation": "error_500",
                "debug_process": "error_handling",
                "debug_step": "internal_error",
                "method": request.method,
                "path": request.path,
                "error_code": 500,
                "error_description": str(error) if error else "Unknown internal error",
            },
            exc_info=True,
        )

        return {"error": "Internal Server Error", "message": "An unexpected error occurred"}, 500

    logger = get_logger(__name__)
    logger.info(
        "Flask app logging configured with request/response hooks",
        extra={
            "operation": "app_logging_setup",
            "debug_process": "app_initialization",
            "debug_step": "logging_hooks_configured",
            "hooks_added": ["before_request", "after_request", "teardown_request"],
            "error_handlers_added": [400, 401, 404, 429, 500],
            "service": getattr(config, "DLT_PIPELINE_NAME", "unknown_service"),
            "environment": os.getenv("FLASK_ENV", "development"),
        },
    )

    return app.logger