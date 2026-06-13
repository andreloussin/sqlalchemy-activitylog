"""Query helpers for Activity models."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Optional, Type, TypeVar

from sqlalchemy import and_
from sqlalchemy.orm import Query

if TYPE_CHECKING:
    from sqlalchemy.orm import Session

T = TypeVar("T")


class ActivityQuery:
    """Fluent query builder for activities."""

    def __init__(self, query: Query) -> None:
        """Initialize an ActivityQuery."""
        self._query = query

    def for_subject(self, subject: Any) -> ActivityQuery:
        """Filter activities for a specific subject."""
        from .utils import get_class_name, get_model_id

        subject_type = get_class_name(subject)
        subject_id = get_model_id(subject)

        self._query = self._query.filter(
            and_(
                self._query.column_descriptions[0]["entity"].subject_type == subject_type,
                self._query.column_descriptions[0]["entity"].subject_id == subject_id,
            )
        )
        return self

    def caused_by(self, causer: Any) -> ActivityQuery:
        """Filter activities caused by a specific causer."""
        from .utils import get_class_name, get_model_id

        causer_type = get_class_name(causer)
        causer_id = get_model_id(causer)

        self._query = self._query.filter(
            and_(
                self._query.column_descriptions[0]["entity"].causer_type == causer_type,
                self._query.column_descriptions[0]["entity"].causer_id == causer_id,
            )
        )
        return self

    def in_log(self, log_name: str) -> ActivityQuery:
        """Filter activities by log name."""
        entity = self._query.column_descriptions[0]["entity"]
        self._query = self._query.filter(entity.log_name == log_name)
        return self

    def in_event(self, event: str) -> ActivityQuery:
        """Filter activities by event."""
        entity = self._query.column_descriptions[0]["entity"]
        self._query = self._query.filter(entity.event == event)
        return self

    def latest(self, limit: int = 1) -> ActivityQuery:
        """Order by creation date (descending) and optionally limit."""
        entity = self._query.column_descriptions[0]["entity"]
        self._query = self._query.order_by(entity.created_at.desc())
        if limit:
            self._query = self._query.limit(limit)
        return self

    def oldest(self, limit: int = 1) -> ActivityQuery:
        """Order by creation date (ascending) and optionally limit."""
        entity = self._query.column_descriptions[0]["entity"]
        self._query = self._query.order_by(entity.created_at.asc())
        if limit:
            self._query = self._query.limit(limit)
        return self

    def all(self) -> list:
        """Execute query and return all results."""
        return self._query.all()

    def first(self) -> Optional[Any]:
        """Execute query and return first result."""
        return self._query.first()

    def count(self) -> int:
        """Count the results."""
        return self._query.count()

    def get(self) -> Optional[Any]:
        """Alias for first()."""
        return self.first()


def extend_activity_model(activity_model: Type[T]) -> None:
    """
    Extend an Activity model with query helpers.
    
    Adds class methods like Activity.for_subject(), Activity.caused_by(), etc.
    """

    @classmethod
    def for_subject(cls, subject: Any) -> ActivityQuery:
        """Query activities for a specific subject."""
        from sqlalchemy.orm import sessionmaker

        # Note: This requires access to the session
        # In practice, you'll want to pass session explicitly
        query = cls.query  # Assumes the model has a query property
        return ActivityQuery(query).for_subject(subject)

    @classmethod
    def caused_by(cls, causer: Any) -> ActivityQuery:
        """Query activities caused by a specific user."""
        query = cls.query
        return ActivityQuery(query).caused_by(causer)

    @classmethod
    def in_log(cls, log_name: str) -> ActivityQuery:
        """Query activities in a specific log."""
        query = cls.query
        return ActivityQuery(query).in_log(log_name)

    @classmethod
    def in_event(cls, event: str) -> ActivityQuery:
        """Query activities for a specific event."""
        query = cls.query
        return ActivityQuery(query).in_event(event)

    @classmethod
    def latest(cls, limit: int = 1) -> ActivityQuery:
        """Query latest activities."""
        query = cls.query
        return ActivityQuery(query).latest(limit)

    activity_model.for_subject = for_subject  # type: ignore
    activity_model.caused_by = caused_by  # type: ignore
    activity_model.in_log = in_log  # type: ignore
    activity_model.in_event = in_event  # type: ignore
    activity_model.latest = latest  # type: ignore


def add_query_helpers_to_model(model_class: Type[T]) -> None:
    """
    Add convenient query helpers to a model class.
    
    Example: If User has LogsActivity, this adds:
    - user.activities() -> returns activities for this user
    """

    def activities(self) -> ActivityQuery:
        """Get activities for this model instance."""
        # This will be populated during logger initialization
        raise NotImplementedError("activities() not configured for this model")

    model_class.activities = activities  # type: ignore
