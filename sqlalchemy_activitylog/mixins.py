"""Mixins for adding activity logging to models."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Optional, Type

from .options import LogOptions

if TYPE_CHECKING:
    from .logger import ActivityLogger


class LogsActivity:
    """
    Mixin to add activity logging to a model.
    
    Usage:
        class User(Base, LogsActivity):
            __tablename__ = "users"
            
            __activitylog__ = (
                LogOptions.defaults()
                .use_log_name("users")
                .log_only(["name", "email"])
            )
    """

    __activitylog__: LogOptions = LogOptions.defaults()

    def activities(self, activity_model: Optional[Type] = None) -> list:
        """
        Get all activities for this model instance.
        
        Args:
            activity_model: The Activity model class to query
        
        Returns:
            List of activities for this instance
        """
        if activity_model is None:
            raise ValueError("activity_model must be provided")

        from sqlalchemy import and_

        query = activity_model.query.filter(
            and_(
                activity_model.subject_type == self.__class__.__name__,
                activity_model.subject_id == self.id,
            )
        )

        return query.all()

    def activity_in_log(self, log_name: str, activity_model: Optional[Type] = None) -> list:
        """Get activities for this instance in a specific log."""
        if activity_model is None:
            raise ValueError("activity_model must be provided")

        from sqlalchemy import and_

        query = activity_model.query.filter(
            and_(
                activity_model.subject_type == self.__class__.__name__,
                activity_model.subject_id == self.id,
                activity_model.log_name == log_name,
            )
        )

        return query.all()

    def activity_for_event(self, event: str, activity_model: Optional[Type] = None) -> list:
        """Get activities for this instance for a specific event."""
        if activity_model is None:
            raise ValueError("activity_model must be provided")

        from sqlalchemy import and_

        query = activity_model.query.filter(
            and_(
                activity_model.subject_type == self.__class__.__name__,
                activity_model.subject_id == self.id,
                activity_model.event == event,
            )
        )

        return query.all()

    @classmethod
    def caused_activities(
        cls, causer: Any, activity_model: Optional[Type] = None
    ) -> list:
        """
        Get all activities caused by a specific user/causer.
        
        Args:
            causer: The user/causer model instance
            activity_model: The Activity model class to query
        
        Returns:
            List of activities caused by this user
        """
        if activity_model is None:
            raise ValueError("activity_model must be provided")

        from .utils import get_class_name, get_model_id
        from sqlalchemy import and_

        causer_type = get_class_name(causer)
        causer_id = get_model_id(causer)

        query = activity_model.query.filter(
            and_(
                activity_model.causer_type == causer_type,
                activity_model.causer_id == causer_id,
            )
        )

        return query.all()


class SoftDeleteMixin:
    """
    Mixin for soft delete support.
    
    Automatically logs delete/restore events if a deleted_at column exists.
    """

    # Subclasses should define: deleted_at: Mapped[Optional[datetime]]

    def is_deleted(self) -> bool:
        """Check if this model is soft-deleted."""
        return getattr(self, "deleted_at", None) is not None

    def restore(self, activity_logger: Optional[ActivityLogger] = None) -> None:
        """Restore a soft-deleted model."""
        from datetime import datetime
        
        if activity_logger is None:
            raise ValueError("activity_logger must be provided")

        self.deleted_at = None
        activity_logger.restore(self)

    def soft_delete(self, activity_logger: Optional[ActivityLogger] = None) -> None:
        """Soft delete this model."""
        from datetime import datetime
        
        self.deleted_at = datetime.utcnow()
        
        if activity_logger:
            activity_logger.log(
                description=f"{self.__class__.__name__} soft-deleted",
                log_name="default",
                event="deleted",
                subject=self,
            )
