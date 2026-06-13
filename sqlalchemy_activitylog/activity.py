"""Main activity logging context and API."""

from __future__ import annotations

from typing import TYPE_CHECKING, Optional

if TYPE_CHECKING:
    from .logger import ActivityLogger, ManualActivityLogger


# Global activity logger instance
_activity_logger: Optional[ActivityLogger] = None


def set_activity_logger(logger: ActivityLogger) -> None:
    """Set the global activity logger instance."""
    global _activity_logger
    _activity_logger = logger


def get_activity_logger() -> Optional[ActivityLogger]:
    """Get the global activity logger instance."""
    return _activity_logger


def activity() -> ManualActivityLogger:
    """
    Create a new manual activity log entry.
    
    Returns a fluent builder for manually logging activities.
    
    Example:
        activity()
            .event("published")
            .performed_on(post)
            .caused_by(current_user)
            .with_properties({"ip": request.client.host})
            .log("Post published")
    """
    if _activity_logger is None:
        raise RuntimeError(
            "ActivityLogger not initialized. "
            "Call setup_activitylog() or set_activity_logger() first."
        )

    from .logger import ManualActivityLogger
    return ManualActivityLogger(_activity_logger)
