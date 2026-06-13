"""Tests for activity logging functionality."""

import pytest
from sqlalchemy import Column, Integer, String
from sqlalchemy.orm import declarative_base

from sqlalchemy_activitylog import (
    Activity,
    ActivityLogger,
    LogsActivity,
    LogOptions,
    set_activity_logger,
    activity,
)

Base = declarative_base()


class TestBasicLogging:
    """Tests for basic activity logging."""

    def test_manual_activity_creation(self, logger, db):
        """Test creating a manual activity."""
        set_activity_logger(logger)
        
        act = activity()
        assert act is not None

    def test_manual_activity_with_description(self, logger, db):
        """Test manual activity with description."""
        set_activity_logger(logger)
        
        user = type('User', (), {'id': 1})()
        user.__class__.__name__ = 'User'
        
        act = activity().event("custom").log("Test activity", session=db)
        
        assert act.event == "custom"
        assert act.description == "Test activity"

    def test_manual_activity_with_subject(self, logger, db):
        """Test manual activity with subject."""
        set_activity_logger(logger)
        
        user = type('User', (), {'id': 1})()
        user.__class__.__name__ = 'User'
        
        act = activity().performed_on(user).log("Test", session=db)
        
        assert act.subject_type == "User"
        assert act.subject_id == 1

    def test_manual_activity_with_causer(self, logger, db):
        """Test manual activity with causer."""
        set_activity_logger(logger)
        
        admin = type('User', (), {'id': 99})()
        admin.__class__.__name__ = 'User'
        
        act = activity().caused_by(admin).log("Test", session=db)
        
        assert act.causer_type == "User"
        assert act.causer_id == 99

    def test_manual_activity_with_properties(self, logger, db):
        """Test manual activity with custom properties."""
        set_activity_logger(logger)
        
        act = activity().with_properties({
            "custom_key": "custom_value"
        }).log("Test", session=db)
        
        assert act.properties.get("custom_key") == "custom_value"

    def test_manual_activity_with_log_name(self, logger, db):
        """Test manual activity with custom log name."""
        set_activity_logger(logger)
        
        act = activity().use_log("custom_channel").log("Test", session=db)
        
        assert act.log_name == "custom_channel"

    def test_manual_activity_chain(self, logger, db):
        """Test chaining multiple fluent methods."""
        set_activity_logger(logger)
        
        user = type('User', (), {'id': 1})()
        user.__class__.__name__ = 'User'
        admin = type('Admin', (), {'id': 99})()
        admin.__class__.__name__ = 'Admin'
        
        act = (activity()
            .event("published")
            .performed_on(user)
            .caused_by(admin)
            .with_properties({"status": "published"})
            .use_log("posts")
            .log("Post published", session=db))
        
        assert act.event == "published"
        assert act.subject_type == "User"
        assert act.causer_type == "Admin"
        assert act.log_name == "posts"
        assert act.properties.get("status") == "published"

    def test_activity_logger_disabled(self, logger, db):
        """Test that logging is skipped when disabled."""
        logger.config.enabled = False
        set_activity_logger(logger)
        
        act = activity().log("Test", session=db)
        
        assert act is not None
        # Activity should still be created but not persisted

    def test_activity_without_session(self, logger):
        """Test activity creation without session (no persistence)."""
        set_activity_logger(logger)
        
        act = activity().log("Test")
        
        assert act.description == "Test"
        # Activity created but not persisted to database


class TestAutomaticLogging:
    """Tests for automatic model logging."""
    # @pytest.fixture(autouse=True)
    # def setup(self, logger):
    #     set_activity_logger(logger)


    def test_create_event(self, logger, db):
        set_activity_logger(logger)
                
        """Test automatic logging of create event."""
        from tests.conftest import User
        
        user = User(name="John", email="john@example.com")
        db.add(user)
        db.commit()
        
        # Check activity was logged
        activities = db.query(Activity).all()
        assert len(activities) > 0

    def test_update_event(self, logger, db):
        """Test automatic logging of update event."""
        from tests.conftest import User
        
        user = User(name="John", email="john@example.com")
        db.add(user)
        db.commit()
        
        user.name = "Jane"
        db.commit()
        
        activities = db.query(Activity).filter_by(event="update").all()
        assert len(activities) > 0

    def test_delete_event(self, logger, db):
        """Test automatic logging of delete event."""
        from tests.conftest import User
        
        user = User(name="John", email="john@example.com")
        db.add(user)
        db.commit()
        
        db.delete(user)
        db.commit()
        
        activities = db.query(Activity).filter_by(event="delete").all()
        assert len(activities) > 0
