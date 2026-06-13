"""Configuration management for sqlalchemy-activitylog."""

from __future__ import annotations

from copy import deepcopy

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Callable, ClassVar, Optional

if TYPE_CHECKING:
    from sqlalchemy.orm import Session


@dataclass
class ActivityLogConfig:
    """Configuration object for activity logging."""

    enabled: bool = True
    table_name: str = "activities"
    database_schema: Optional[str] = None
    default_log_name: str = "default"
    submit_empty_logs: bool = False
    store_request_metadata: bool = True
    causer_resolver: Optional[Callable[[], Optional[object]]] = None
    request_metadata_resolver: Optional[Callable[[], dict]] = None

    # _instance: Optional[ActivityLogConfig] = field(default=None, init=False, repr=False)
    _instance: ClassVar[Optional["ActivityLogConfig"]] = None

    @classmethod
    def instance(cls) -> ActivityLogConfig:
        """Get the global configuration instance."""
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    @classmethod
    def set_instance(cls, config: ActivityLogConfig) -> None:
        """Set the global configuration instance."""
        cls._instance = config

    def set_causer_resolver(self, resolver: Callable[[], Optional[object]]) -> None:
        """Set the function to resolve the current causer (user)."""
        self.causer_resolver = resolver

    def set_request_metadata_resolver(self, resolver: Callable[[], dict]) -> None:
        """Set the function to resolve request metadata."""
        self.request_metadata_resolver = resolver

    def get_causer(self) -> Optional[object]:
        """Get the current causer using the configured resolver."""
        if self.causer_resolver:
            return self.causer_resolver()
        return None

    def get_request_metadata(self) -> dict:
        """Get the current request metadata using the configured resolver."""
        if self.request_metadata_resolver:
            return self.request_metadata_resolver()
        return {}


def get_config() -> ActivityLogConfig:
    """Get the global activity log configuration."""
    # return ActivityLogConfig.instance()
    return deepcopy(ActivityLogConfig.instance())


def set_config(config: ActivityLogConfig) -> None:
    """Set the global activity log configuration."""
    ActivityLogConfig.set_instance(config)
