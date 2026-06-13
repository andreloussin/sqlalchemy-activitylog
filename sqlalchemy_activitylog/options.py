"""Options for configuring activity logging on models."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Callable, Optional
from enum import Enum

if TYPE_CHECKING:
    pass


class LoggingStrategy(str, Enum):
    """Strategy for which attributes to log."""
    ALL = "all"
    ONLY = "only"
    EXCEPT = "except"


class LogOptions:
    """
    Configuration options for activity logging.
    
    Provides a fluent builder API for configuring how activities are logged
    for a model.
    """

    def __init__(self) -> None:
        """Initialize LogOptions with defaults."""
        self.log_name: str = "default"
        self.logging_strategy: LoggingStrategy = LoggingStrategy.ALL
        self.logged_attributes: list[str] = []
        self.log_only_dirty_flag: bool = False
        self.submit_empty_flag: bool = True
        self.ignore_if_changed_only: list[str] = []
        self.description_fn: Optional[Callable[[str, Any, Any], str]] = None

    @classmethod
    def defaults(cls) -> LogOptions:
        """Create a LogOptions instance with default settings."""
        return cls()

    def use_log_name(self, name: str) -> LogOptions:
        """Set the log name/channel."""
        self.log_name = name
        return self

    def log_all(self) -> LogOptions:
        """Log all attributes (default behavior)."""
        self.logging_strategy = LoggingStrategy.ALL
        self.logged_attributes = []
        return self

    def log_only(self, attributes: list[str]) -> LogOptions:
        """Only log the specified attributes."""
        self.logging_strategy = LoggingStrategy.ONLY
        self.logged_attributes = attributes
        return self

    def log_except(self, attributes: list[str]) -> LogOptions:
        """Log all attributes except the specified ones."""
        self.logging_strategy = LoggingStrategy.EXCEPT
        self.logged_attributes = attributes
        return self

    def exclude_attributes(self, attributes: list[str]) -> LogOptions:
        """Alias for log_except."""
        return self.log_except(attributes)

    def log_only_dirty(self) -> LogOptions:
        """Only log attributes that have been modified."""
        self.log_only_dirty_flag = True
        return self

    def dont_submit_empty_logs(self) -> LogOptions:
        """Don't submit logs if no attributes were changed."""
        self.submit_empty_flag = False
        return self

    def dont_log_if_attributes_changed_only(self, attributes: list[str]) -> LogOptions:
        """Don't log if only these attributes changed."""
        self.ignore_if_changed_only = attributes
        return self

    def set_description(
        self,
        fn: Callable[[str, Optional[Any], Optional[Any]], str],
    ) -> LogOptions:
        """
        Set a callback to generate the activity description.
        
        The callback receives:
        - event: the event name (create, update, delete, etc.)
        - subject: the model being logged (or None)
        - causer: the user performing the action (or None)
        
        Returns: the description string
        """
        self.description_fn = fn
        return self

    def should_log_attribute(self, attribute: str) -> bool:
        """Check if an attribute should be logged based on configured strategy."""
        if self.logging_strategy == LoggingStrategy.ALL:
            return True
        
        if self.logging_strategy == LoggingStrategy.ONLY:
            return attribute in self.logged_attributes
        
        if self.logging_strategy == LoggingStrategy.EXCEPT:
            return attribute not in self.logged_attributes
        
        return True

    def should_submit_empty(self) -> bool:
        """Check if empty logs should be submitted."""
        return self.submit_empty_flag

    def get_description(
        self,
        event: str,
        subject: Optional[Any] = None,
        causer: Optional[Any] = None,
    ) -> Optional[str]:
        """Generate a description using the configured callback."""
        if self.description_fn:
            return self.description_fn(event, subject, causer)
        return None

    def copy(self) -> LogOptions:
        """Create a copy of these options."""
        new_options = LogOptions()
        new_options.log_name = self.log_name
        new_options.logging_strategy = self.logging_strategy
        new_options.logged_attributes = self.logged_attributes.copy()
        new_options.log_only_dirty_flag = self.log_only_dirty_flag
        new_options.submit_empty_flag = self.submit_empty_flag
        new_options.ignore_if_changed_only = self.ignore_if_changed_only.copy()
        new_options.description_fn = self.description_fn
        return new_options
