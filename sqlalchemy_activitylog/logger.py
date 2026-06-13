"""Core activity logger for sqlalchemy-activitylog."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Callable, Optional, Type

from sqlalchemy.orm import Session

from .config import ActivityLogConfig, get_config
from .batch import BatchContext
from .utils import get_class_name, get_model_id, format_description

if TYPE_CHECKING:
    from .models import Activity
    from .options import LogOptions


class ActivityLogger:
    """
    Core activity logger.
    
    Responsible for creating and persisting activity records,
    managing configuration, and coordinating with SQLAlchemy.
    """

    def __init__(
        self,
        activity_model: Type[Activity],
        config: Optional[ActivityLogConfig] = None,
    ) -> None:
        """
        Initialize the ActivityLogger.
        
        Args:
            activity_model: The Activity model class to use for storing logs
            config: Optional configuration object (uses global if not provided)
        """
        self.activity_model = activity_model
        self.config = config or get_config()
        self._event_listeners_registered = False

    def set_causer_resolver(self, resolver: Callable[[], Optional[object]]) -> None:
        """Set the function to resolve the current causer (user)."""
        self.config.set_causer_resolver(resolver)

    def set_request_metadata_resolver(self, resolver: Callable[[], dict]) -> None:
        """Set the function to resolve request metadata."""
        self.config.set_request_metadata_resolver(resolver)

    def register_events(self) -> None:
        """Register SQLAlchemy event listeners."""
        if self._event_listeners_registered:
            return

        from .events import register_event_listeners
        register_event_listeners(self)
        self._event_listeners_registered = True

    def log(
        self,
        description: str,
        session: Optional[Session] = None,
        log_name: Optional[str] = None,
        event: str = "manual",
        subject: Optional[Any] = None,
        causer: Optional[Any] = None,
        properties: Optional[dict] = None,
    ) -> Activity:
        """
        Create a manual activity log entry.
        
        Args:
            description: Description of the activity
            session: SQLAlchemy session (required to save)
            log_name: Log name/channel
            event: Event name
            subject: Optional subject model instance
            causer: Optional causer (user) model instance
            properties: Optional custom properties
        
        Returns:
            The created Activity instance
        """
        activity = self.activity_model()
        
        activity.description = description
        activity.event = event
        activity.log_name = log_name or self.config.default_log_name

        # Set subject
        if subject:
            activity.subject_type = get_class_name(subject)
            activity.subject_id = get_model_id(subject)

        # Set causer
        if causer:
            activity.causer_type = get_class_name(causer)
            activity.causer_id = get_model_id(causer)

        # Set batch UUID if in batch context
        batch_uuid = BatchContext.get_current_batch_uuid()
        if batch_uuid:
            activity.batch_uuid = batch_uuid

        # Set properties
        if properties:
            activity.properties = properties.copy()

        # Add request metadata if available and enabled
        if self.config.store_request_metadata:
            request_metadata = self.config.get_request_metadata()
            if request_metadata:
                if not activity.properties:
                    activity.properties = {}
                activity.properties["request"] = request_metadata

        return activity

    def _create_activity(
        self,
        log_name: str,
        event: str,
        subject: Optional[Any] = None,
        causer: Optional[Any] = None,
        properties: Optional[dict] = None,
        description: Optional[str] = None,
        session: Optional[Session] = None,
    ) -> Optional[Activity]:
        """
        Internal method to create and persist an activity.
        
        Used by event handlers and manual logging.
        """
        if not self.config.enabled:
            return None

        activity = self.activity_model()
        activity.log_name = log_name
        activity.event = event
        activity.description = description

        # Set subject
        if subject:
            activity.subject_type = get_class_name(subject)
            activity.subject_id = get_model_id(subject)

        # Set causer
        if causer:
            activity.causer_type = get_class_name(causer)
            activity.causer_id = get_model_id(causer)

        # Set batch UUID if in batch context
        batch_uuid = BatchContext.get_current_batch_uuid()
        if batch_uuid:
            activity.batch_uuid = batch_uuid

        # Set properties
        if properties:
            activity.properties = properties

        # Persist if session is provided
        if session:
            session.add(activity)

        return activity

    def restore(
        self,
        subject: Any,
        causer: Optional[Any] = None,
        session: Optional[Session] = None,
    ) -> Optional[Activity]:
        """
        Log a restore event (for soft-deletes).
        
        Args:
            subject: The model being restored
            causer: Optional user performing the restore
            session: SQLAlchemy session
        
        Returns:
            The created Activity instance
        """
        options = getattr(subject.__class__, "__activitylog__", None)
        
        if not options:
            return None

        # Get current values
        from sqlalchemy import inspect as sa_inspect
        mapper = sa_inspect(subject.__class__)
        attributes = {}

        for attr in mapper.columns:
            if options.should_log_attribute(attr.name):
                value = getattr(subject, attr.name, None)
                attributes[attr.name] = value

        properties = {"attributes": attributes}

        if not causer:
            causer = self.config.get_causer()

        description = options.get_description("restore", subject, causer)

        return self._create_activity(
            log_name=options.log_name,
            event="restore",
            subject=subject,
            causer=causer,
            properties=properties,
            description=description,
            session=session,
        )


class ManualActivityLogger:
    """
    Fluent builder for manual activity logging.
    
    Provides a chainable API for creating activity records.
    """

    def __init__(self, logger: ActivityLogger) -> None:
        """Initialize the manual logger."""
        self._logger = logger
        self._description: Optional[str] = None
        self._log_name: Optional[str] = None
        self._event: str = "manual"
        self._subject: Optional[Any] = None
        self._causer: Optional[Any] = None
        self._properties: dict = {}
        self._tap_fn: Optional[Callable] = None

    def event(self, event: str) -> ManualActivityLogger:
        """Set the event name."""
        self._event = event
        return self

    def use_log(self, log_name: str) -> ManualActivityLogger:
        """Set the log name/channel."""
        self._log_name = log_name
        return self

    def performed_on(self, subject: Any) -> ManualActivityLogger:
        """Set the subject (what was acted upon)."""
        self._subject = subject
        return self

    def caused_by(self, causer: Any) -> ManualActivityLogger:
        """Set the causer (who performed the action)."""
        self._causer = causer
        return self

    def with_properties(self, properties: dict) -> ManualActivityLogger:
        """Add custom properties."""
        self._properties.update(properties)
        return self

    def tap(self, fn: Callable[[Any], None]) -> ManualActivityLogger:
        """Add a tap function to modify the activity before saving."""
        self._tap_fn = fn
        return self

    def log(self, description: str, session: Optional[Session] = None) -> Activity:
        """
        Create and persist the activity log.
        
        Args:
            description: Description of the activity
            session: SQLAlchemy session (optional, required to persist)
        
        Returns:
            The created Activity instance
        """
        # Format description if it has placeholders
        if self._subject or self._causer:
            description = format_description(
                description,
                event=self._event,
                subject=self._subject,
                causer=self._causer,
            )

        activity = self._logger.log(
            description=description,
            session=session,
            log_name=self._log_name,
            event=self._event,
            subject=self._subject,
            causer=self._causer,
            properties=self._properties,
        )

        # Apply tap function if provided
        if self._tap_fn:
            self._tap_fn(activity)

        return activity
