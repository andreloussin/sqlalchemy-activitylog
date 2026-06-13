"""FastAPI integration for sqlalchemy-activitylog."""

from __future__ import annotations

from typing import Callable, Optional

from .logger import ActivityLogger
from .config import ActivityLogConfig
from .activity import set_activity_logger


async def setup_activitylog(
    app: object,
    activity_model: object,
    causer_resolver: Optional[Callable] = None,
    request_metadata_resolver: Optional[Callable] = None,
    enable_middleware: bool = True,
) -> ActivityLogger:
    """
    Setup activity logging for a FastAPI application.
    
    Args:
        app: FastAPI application instance
        activity_model: Activity model class to use for storing logs
        causer_resolver: Function to resolve current user/causer
        request_metadata_resolver: Function to resolve request metadata
        enable_middleware: Whether to register request metadata middleware
    
    Returns:
        The configured ActivityLogger instance
    
    Example:
        from fastapi import FastAPI
        from sqlalchemy_activitylog.fastapi import setup_activitylog
        
        app = FastAPI()
        
        async def get_current_user():
            # Implementation to get current user
            pass
        
        logger = await setup_activitylog(
            app,
            Activity,
            causer_resolver=get_current_user,
        )
    """
    try:
        from fastapi import FastAPI, Request
    except ImportError:
        raise ImportError("FastAPI is required for this integration. Install with: pip install fastapi")

    # Create configuration
    config = ActivityLogConfig()
    
    if causer_resolver:
        config.set_causer_resolver(causer_resolver)
    
    if request_metadata_resolver:
        config.set_request_metadata_resolver(request_metadata_resolver)
    else:
        # Default request metadata resolver
        def _default_request_metadata():
            # This will be populated by middleware
            from contextvars import ContextVar
            return _request_metadata_context.get({})
        
        config.set_request_metadata_resolver(_default_request_metadata)

    # Create logger instance
    logger = ActivityLogger(activity_model, config)
    logger.register_events()
    
    # Set global logger
    set_activity_logger(logger)

    # Register middleware if enabled
    if enable_middleware:
        from contextvars import ContextVar
        
        global _request_metadata_context
        _request_metadata_context = ContextVar("request_metadata", default={})

        @app.middleware("http")
        async def activity_log_middleware(request: Request, call_next: Callable):
            """Middleware to capture request metadata."""
            metadata = {
                "id": request.headers.get("x-request-id", ""),
                "ip": request.client.host if request.client else "",
                "user_agent": request.headers.get("user-agent", ""),
                "url": str(request.url),
                "method": request.method,
            }
            
            token = _request_metadata_context.set(metadata)
            try:
                response = await call_next(request)
            finally:
                _request_metadata_context.reset(token)
            
            return response

    return logger


# Global request metadata context
from contextvars import ContextVar
_request_metadata_context: ContextVar[dict] = ContextVar("request_metadata", default={})
