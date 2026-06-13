"""SQLAlchemy event listeners for automatic activity logging."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Optional

from sqlalchemy import inspect
from sqlalchemy.orm import Session
from sqlalchemy.orm.attributes import History

from .utils import serialize_value, get_class_name, get_model_id
from .batch import BatchContext

if TYPE_CHECKING:
    from .logger import ActivityLogger


def get_tracked_attributes(obj: Any, options: Any) -> dict[str, Any]:
    """
    Get the attributes to track for a model instance.
    
    Respects the log_only/log_except configuration.
    """
    mapper = inspect(obj.__class__)
    tracked = {}

    # Get all column attributes (not relationships)
    for attr in mapper.columns:
        if options.should_log_attribute(attr.name):
            tracked[attr.name] = getattr(obj, attr.name, None)

    return tracked


def get_dirty_attributes(obj: Any, options: Any) -> dict[str, Any]:
    """
    Get only the attributes that have been modified.
    
    Uses SQLAlchemy's inspection API to detect changes.
    """
    mapper = inspect(obj.__class__)
    dirty = {}
    session = inspect(obj).session

    if session is None:
        return {}

    for attr in mapper.columns:
        if not options.should_log_attribute(attr.name):
            continue

        # Get the history of this attribute
        state = inspect(obj)
        if state.committed_state.get(attr.name) != getattr(obj, attr.name):
            dirty[attr.name] = getattr(obj, attr.name)

    return dirty


def handle_before_flush(session: Session, flush_context: Any, instances: Any, logger: ActivityLogger) -> None:
    """
    Handle SQLAlchemy before_flush event.
    
    Detects objects scheduled for insert/update/delete and logs them.
    """

    if not logger.config.enabled:
        return

    # Process new objects (inserts)
    for obj in session.new:
        if hasattr(obj.__class__, "__activitylog__"):
            _log_create(obj, logger, session)

    # Process modified objects (updates)
    for obj in session.dirty:
        if hasattr(obj.__class__, "__activitylog__"):
            _log_update(obj, logger, session)

    # Process deleted objects (deletes)
    for obj in session.deleted:
        if hasattr(obj.__class__, "__activitylog__"):
            _log_delete(obj, logger, session)


def _log_create(obj: Any, logger: ActivityLogger, session: Session) -> None:
    """Log creation of an object."""
    options = obj.__class__.__activitylog__
    
    if not options.should_submit_empty():
        return

    mapper = inspect(obj.__class__)
    attributes = {}

    # Capture all current attribute values
    for attr in mapper.columns:
        if options.should_log_attribute(attr.name):
            value = getattr(obj, attr.name, None)
            attributes[attr.name] = serialize_value(value)

    if not attributes and not options.should_submit_empty():
        return

    # Get current user (causer)
    causer = logger.config.get_causer()

    # Build the activity log entry
    properties = {
        "attributes": attributes,
    }

    # Add request metadata if available
    if logger.config.store_request_metadata:
        request_metadata = logger.config.get_request_metadata()
        if request_metadata:
            properties["request"] = request_metadata

    description = options.get_description("create", obj, causer)

    logger._create_activity(
        log_name=options.log_name,
        event="create",
        subject=obj,
        causer=causer,
        properties=properties,
        description=description,
        session=session,
    )


def _log_update(obj: Any, logger: ActivityLogger, session: Session) -> None:
    """Log modification of an object."""
    options = obj.__class__.__activitylog__

    mapper = inspect(obj.__class__)
    state = inspect(obj)
    
    # Get dirty attributes
    old_values = {}
    new_values = {}
    
    for attr in mapper.columns:
        if not options.should_log_attribute(attr.name):
            continue

        # Get current and committed values
        current = getattr(obj, attr.name)
        committed = state.committed_state.get(attr.name)

        if committed != current:
            old_values[attr.name] = serialize_value(committed)
            new_values[attr.name] = serialize_value(current)

    # Check if only ignored attributes changed
    if options.ignore_if_changed_only:
        changed_attrs = set(new_values.keys())
        ignored_attrs = set(options.ignore_if_changed_only)
        
        if changed_attrs <= ignored_attrs:
            # Only ignored attributes changed, don't log
            return

    if not new_values:
        # No tracked attributes changed
        if not options.should_submit_empty():
            return

    # Get current user (causer)
    causer = logger.config.get_causer()

    # Build properties
    properties = {
        "attributes": new_values,
        "old": old_values,
    }

    # Add request metadata if available
    if logger.config.store_request_metadata:
        request_metadata = logger.config.get_request_metadata()
        if request_metadata:
            properties["request"] = request_metadata

    description = options.get_description("update", obj, causer)

    logger._create_activity(
        log_name=options.log_name,
        event="update",
        subject=obj,
        causer=causer,
        properties=properties,
        description=description,
        session=session,
    )


def _log_delete(obj: Any, logger: ActivityLogger, session: Session) -> None:
    """Log deletion of an object."""
    options = obj.__class__.__activitylog__

    mapper = inspect(obj.__class__)
    state = inspect(obj)
    
    # Get the old values before deletion
    old_values = {}
    
    for attr in mapper.columns:
        if options.should_log_attribute(attr.name):
            # Use committed state to get values before delete
            committed = state.committed_state.get(attr.name)
            old_values[attr.name] = serialize_value(committed)

    if not old_values and not options.should_submit_empty():
        return

    # Get current user (causer)
    causer = logger.config.get_causer()

    # Build properties
    properties = {
        "old": old_values,
    }

    # Add request metadata if available
    if logger.config.store_request_metadata:
        request_metadata = logger.config.get_request_metadata()
        if request_metadata:
            properties["request"] = request_metadata

    description = options.get_description("delete", obj, causer)

    logger._create_activity(
        log_name=options.log_name,
        event="delete",
        subject=obj,
        causer=causer,
        properties=properties,
        description=description,
        session=session,
    )


def register_event_listeners(logger: ActivityLogger) -> None:
    """Register SQLAlchemy event listeners with the logger."""
    from sqlalchemy import event

    # Create a closure that captures the logger
    def _before_flush(session: Session, flush_context: Any, instances: Any) -> None:
        handle_before_flush(session, flush_context, instances, logger)

    event.listen(Session, "before_flush", _before_flush)
