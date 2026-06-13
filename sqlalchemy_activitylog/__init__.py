"""sqlalchemy-activitylog: Activity logging for SQLAlchemy 2.0."""

from __future__ import annotations

__version__ = "0.1.0"

# Core components
from .activity import activity, get_activity_logger, set_activity_logger
from .batch import activity_batch, BatchContext
from .config import ActivityLogConfig, get_config, set_config
from .logger import ActivityLogger, ManualActivityLogger
from .models import Activity, create_activity_model
from .mixins import LogsActivity, SoftDeleteMixin
from .options import LogOptions, LoggingStrategy
from .query import ActivityQuery, extend_activity_model

__all__ = [
    # Version
    "__version__",
    # Core
    "activity",
    "activity_batch",
    "ActivityLogger",
    "ManualActivityLogger",
    "Activity",
    "LogsActivity",
    "LogOptions",
    "LoggingStrategy",
    "ActivityLogConfig",
    "SoftDeleteMixin",
    # Context managers and helpers
    "BatchContext",
    "ActivityQuery",
    "create_activity_model",
    "extend_activity_model",
    # Configuration
    "get_config",
    "set_config",
    "get_activity_logger",
    "set_activity_logger",
]
