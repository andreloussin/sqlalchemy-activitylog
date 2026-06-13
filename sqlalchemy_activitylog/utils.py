"""Utility functions for sqlalchemy-activitylog."""

from __future__ import annotations

from typing import Any, Optional
from datetime import datetime
import json
import uuid


def get_class_name(obj: Any) -> str:
    """Get the class name of an object."""
    return obj.__class__.__name__


def get_model_id(obj: Any) -> Any:
    """Get the primary key value of a model instance."""
    if obj is None:
        return None
    
    # Try to get the primary key using SQLAlchemy inspection
    try:
        from sqlalchemy import inspect
        mapper = inspect(obj.__class__)
        pk_columns = mapper.primary_key
        if len(pk_columns) == 1:
            return getattr(obj, pk_columns[0].name, None)
        elif len(pk_columns) > 1:
            return tuple(getattr(obj, col.name) for col in pk_columns)
    except Exception:
        pass
    
    # Fallback: try common id attributes
    for attr in ["id", "pk", "primary_key"]:
        if hasattr(obj, attr):
            return getattr(obj, attr)
    
    return None


def resolve_attribute_value(obj: Any, path: str) -> Any:
    """
    Resolve an attribute value using dot notation.
    
    Example: resolve_attribute_value(user, "profile.bio") returns user.profile.bio
    """
    parts = path.split(".")
    value = obj
    
    for part in parts:
        if value is None:
            return None
        try:
            value = getattr(value, part)
        except AttributeError:
            return None
    
    return value


def generate_batch_uuid() -> str:
    """Generate a unique batch UUID."""
    return str(uuid.uuid4())


def is_json_serializable(obj: Any) -> bool:
    """Check if an object can be JSON serialized."""
    try:
        json.dumps(obj)
        return True
    except (TypeError, ValueError):
        return False


def serialize_value(value: Any) -> Any:
    """Serialize a value to a JSON-compatible type."""
    if value is None:
        return None
    
    if isinstance(value, (str, int, float, bool)):
        return value
    
    if isinstance(value, (list, tuple)):
        return [serialize_value(v) for v in value]
    
    if isinstance(value, dict):
        return {k: serialize_value(v) for k, v in value.items()}
    
    if isinstance(value, datetime):
        return value.isoformat()
    
    if isinstance(value, uuid.UUID):
        return str(value)
    
    # For unknown types, try str representation
    try:
        return str(value)
    except Exception:
        return None


def format_description(
    template: str,
    event: Optional[str] = None,
    subject: Optional[Any] = None,
    causer: Optional[Any] = None,
) -> str:
    """
    Format a description template with placeholders.
    
    Supports:
    - :subject.attr
    - :causer.attr
    - :event
    """
    result = template
    
    if event:
        result = result.replace(":event", event)
    
    if subject:
        # Replace :subject.attr placeholders
        import re
        subject_placeholders = re.findall(r":subject\.(\w+)", result)
        for attr in subject_placeholders:
            value = resolve_attribute_value(subject, attr)
            if value is not None:
                result = result.replace(f":subject.{attr}", str(value))
    
    if causer:
        # Replace :causer.attr placeholders
        import re
        causer_placeholders = re.findall(r":causer\.(\w+)", result)
        for attr in causer_placeholders:
            value = resolve_attribute_value(causer, attr)
            if value is not None:
                result = result.replace(f":causer.{attr}", str(value))
    
    return result
