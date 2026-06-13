"""Default Activity model for sqlalchemy-activitylog."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Any, Optional

from sqlalchemy import (
    Column,
    DateTime,
    String,
    Text,
    JSON,
    Integer,
    func,
)
from sqlalchemy.orm import declarative_base, Mapped, mapped_column

if TYPE_CHECKING:
    from sqlalchemy.orm import Session

Base = declarative_base()


class Activity(Base):
    """
    Default activity log model.
    
    Stores records of model changes, including who made the change (causer),
    what was changed (subject), and detailed change tracking in properties.
    """

    __tablename__ = "activities"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    log_name: Mapped[str] = mapped_column(String(255), index=True, default="default")
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    event: Mapped[str] = mapped_column(String(255), index=True)
    subject_type: Mapped[Optional[str]] = mapped_column(String(255), index=True, nullable=True)
    subject_id: Mapped[Optional[int]] = mapped_column(Integer, index=True, nullable=True)
    causer_type: Mapped[Optional[str]] = mapped_column(String(255), index=True, nullable=True)
    causer_id: Mapped[Optional[int]] = mapped_column(Integer, index=True, nullable=True)
    properties: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    batch_uuid: Mapped[Optional[str]] = mapped_column(
        String(36), index=True, nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=func.now(),
        index=True,
    )

    def __repr__(self) -> str:
        return (
            f"<Activity(id={self.id}, event={self.event}, "
            f"subject_type={self.subject_type}, causer_type={self.causer_type})>"
        )

    @property
    def changes(self) -> dict[str, dict[str, Any]]:
        """
        Get a user-friendly dict of changes.
        
        Returns a dict like:
        {
            "name": {"old": "John", "new": "Jane"},
            "email": {"old": "john@example.com", "new": "jane@example.com"}
        }
        """
        changes = {}
        
        attributes = self.properties.get("attributes", {})
        old_values = self.properties.get("old", {})
        
        # Track all changed attributes
        all_attrs = set(attributes.keys()) | set(old_values.keys())
        
        for attr in all_attrs:
            old_val = old_values.get(attr)
            new_val = attributes.get(attr)
            
            # Only include if there was actually a change
            if old_val != new_val:
                changes[attr] = {
                    "old": old_val,
                    "new": new_val,
                }
        
        return changes

    @property
    def old_values(self) -> dict[str, Any]:
        """Get the old values from properties."""
        return self.properties.get("old", {})

    @property
    def new_values(self) -> dict[str, Any]:
        """Get the new values from properties."""
        return self.properties.get("attributes", {})

    def for_subject(self, subject: Any) -> Activity:
        """
        (Fluent) Set the subject of this activity.
        
        Useful for manual logging.
        """
        from .utils import get_class_name, get_model_id
        
        self.subject_type = get_class_name(subject)
        self.subject_id = get_model_id(subject)
        return self

    def caused_by(self, causer: Optional[Any]) -> Activity:
        """
        (Fluent) Set the causer (user) of this activity.
        
        Useful for manual logging.
        """
        from .utils import get_class_name, get_model_id
        
        if causer is not None:
            self.causer_type = get_class_name(causer)
            self.causer_id = get_model_id(causer)
        return self

    def with_properties(self, properties: dict) -> Activity:
        """
        (Fluent) Add custom properties to this activity.
        
        Merges with existing properties.
        """
        self.properties.update(properties)
        return self

    def use_log(self, log_name: str) -> Activity:
        """
        (Fluent) Set the log name/channel.
        """
        self.log_name = log_name
        return self

    def tap(self, fn: callable) -> Activity:
        """
        (Fluent) Apply a function to this activity before saving.
        
        Allows last-minute modifications.
        """
        fn(self)
        return self


def create_activity_model(
    base: type = Base,
    table_name: str = "activities",
    schema: Optional[str] = None,
) -> type:
    """
    Factory function to create a custom Activity model.
    
    Allows customizing the table name and schema.
    """
    class CustomActivity(base):
        __tablename__ = table_name
        if schema:
            __table_args__ = {"schema": schema}

        id: Mapped[int] = mapped_column(primary_key=True, index=True)
        log_name: Mapped[str] = mapped_column(String(255), index=True, default="default")
        description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
        event: Mapped[str] = mapped_column(String(255), index=True)
        subject_type: Mapped[Optional[str]] = mapped_column(String(255), index=True, nullable=True)
        subject_id: Mapped[Optional[int]] = mapped_column(Integer, index=True, nullable=True)
        causer_type: Mapped[Optional[str]] = mapped_column(String(255), index=True, nullable=True)
        causer_id: Mapped[Optional[int]] = mapped_column(Integer, index=True, nullable=True)
        properties: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
        batch_uuid: Mapped[Optional[str]] = mapped_column(
            String(36), index=True, nullable=True
        )
        created_at: Mapped[datetime] = mapped_column(
            DateTime(timezone=True),
            default=func.now(),
            index=True,
        )

        def __repr__(self) -> str:
            return (
                f"<Activity(id={self.id}, event={self.event}, "
                f"subject_type={self.subject_type}, causer_type={self.causer_type})>"
            )

        @property
        def changes(self) -> dict[str, dict[str, Any]]:
            """Get a user-friendly dict of changes."""
            changes = {}
            
            attributes = self.properties.get("attributes", {})
            old_values = self.properties.get("old", {})
            
            all_attrs = set(attributes.keys()) | set(old_values.keys())
            
            for attr in all_attrs:
                old_val = old_values.get(attr)
                new_val = attributes.get(attr)
                
                if old_val != new_val:
                    changes[attr] = {
                        "old": old_val,
                        "new": new_val,
                    }
            
            return changes

        @property
        def old_values(self) -> dict[str, Any]:
            """Get the old values from properties."""
            return self.properties.get("old", {})

        @property
        def new_values(self) -> dict[str, Any]:
            """Get the new values from properties."""
            return self.properties.get("attributes", {})

        def for_subject(self, subject: Any) -> CustomActivity:
            """Set the subject of this activity."""
            from .utils import get_class_name, get_model_id
            self.subject_type = get_class_name(subject)
            self.subject_id = get_model_id(subject)
            return self

        def caused_by(self, causer: Optional[Any]) -> CustomActivity:
            """Set the causer of this activity."""
            from .utils import get_class_name, get_model_id
            if causer is not None:
                self.causer_type = get_class_name(causer)
                self.causer_id = get_model_id(causer)
            return self

        def with_properties(self, properties: dict) -> CustomActivity:
            """Add custom properties to this activity."""
            self.properties.update(properties)
            return self

        def use_log(self, log_name: str) -> CustomActivity:
            """Set the log name/channel."""
            self.log_name = log_name
            return self

        def tap(self, fn: callable) -> CustomActivity:
            """Apply a function to this activity before saving."""
            fn(self)
            return self

    return CustomActivity
