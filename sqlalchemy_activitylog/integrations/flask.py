"""Flask integration for sqlalchemy-activitylog."""

from __future__ import annotations

from typing import Callable, Optional

from .. import ActivityLogger
from .. import ActivityLogConfig
from .. import set_activity_logger


def setup_activitylog(
    app: object,
    activity_model: object,
    causer_resolver: Optional[Callable] = None,
    request_metadata_resolver: Optional[Callable] = None,
    enable_middleware: bool = True,
) -> ActivityLogger:
    """
    Setup activity logging for a Flask application.
    
    Args:
        app: Flask application instance
        activity_model: Activity model class to use for storing logs
        causer_resolver: Function to resolve current user/causer
        request_metadata_resolver: Function to resolve request metadata
        enable_middleware: Whether to register request metadata middleware
    
    Returns:
        The configured ActivityLogger instance
    
    Example:
        from flask import Flask
        from sqlalchemy_activitylog.flask import setup_activitylog
        
        app = Flask(__name__)
        
        from flask_login import current_user
        
        logger = setup_activitylog(
            app,
            Activity,
            causer_resolver=lambda: current_user,
        )
    """
    try:
        from flask import Flask, request, has_request_context
    except ImportError:
        raise ImportError("Flask is required for this integration. Install with: pip install flask")

    # Create configuration
    config = ActivityLogConfig()
    
    if causer_resolver:
        config.set_causer_resolver(causer_resolver)
    
    if request_metadata_resolver:
        config.set_request_metadata_resolver(request_metadata_resolver)
    else:
        # Default request metadata resolver
        def _default_request_metadata() -> dict:
            if not has_request_context():
                return {}
            
            return {
                "id": request.headers.get("x-request-id", ""),
                "ip": request.remote_addr or "",
                "user_agent": request.headers.get("user-agent", ""),
                "url": request.url,
                "method": request.method,
            }
        
        config.set_request_metadata_resolver(_default_request_metadata)

    # Create logger instance
    logger = ActivityLogger(activity_model, config)
    logger.register_events()
    
    # Set global logger
    set_activity_logger(logger)

    # Register before_request/after_request hooks if middleware is enabled
    if enable_middleware:
        @app.before_request
        def _before_request() -> None:
            """Hook before each request."""
            pass

        @app.after_request
        def _after_request(response: object) -> object:
            """Hook after each request."""
            return response

    return logger
