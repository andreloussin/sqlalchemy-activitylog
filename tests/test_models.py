"""Tests for Activity model."""

import pytest
from datetime import datetime

from sqlalchemy_activitylog import Activity


class TestActivityModel:
    """Tests for the Activity model."""

    def test_activity_creation(self):
        """Test creating an Activity instance."""
        activity = Activity()
        activity.event = "create"
        activity.log_name = "users"
        activity.subject_type = "User"
        activity.subject_id = 1
        
        assert activity.event == "create"
        assert activity.log_name == "users"
        assert activity.subject_type == "User"
        assert activity.subject_id == 1

    def test_changes_property_for_create(self):
        """Test changes property for create event."""
        activity = Activity()
        activity.properties = {
            "attributes": {
                "name": "John Doe",
                "email": "john@example.com"
            }
        }
        
        changes = activity.changes
        assert changes == {
            "name": {"old": None, "new": "John Doe"},
            "email": {"old": None, "new": "john@example.com"}
        }

    def test_changes_property_for_update(self):
        """Test changes property for update event."""
        activity = Activity()
        activity.properties = {
            "attributes": {
                "name": "Jane Doe",
                "email": "jane@example.com"
            },
            "old": {
                "name": "John Doe",
                "email": "john@example.com"
            }
        }
        
        changes = activity.changes
        assert changes == {
            "name": {"old": "John Doe", "new": "Jane Doe"},
            "email": {"old": "john@example.com", "new": "jane@example.com"}
        }

    def test_changes_property_for_delete(self):
        """Test changes property for delete event."""
        activity = Activity()
        activity.properties = {
            "old": {
                "name": "John Doe",
                "email": "john@example.com"
            }
        }
        
        changes = activity.changes
        assert changes == {
            "name": {"old": "John Doe", "new": None},
            "email": {"old": "john@example.com", "new": None}
        }

    def test_new_values_property(self):
        """Test new_values property."""
        activity = Activity()
        activity.properties = {
            "attributes": {"name": "John"}
        }
        
        assert activity.new_values == {"name": "John"}

    def test_old_values_property(self):
        """Test old_values property."""
        activity = Activity()
        activity.properties = {
            "old": {"name": "Jane"}
        }
        
        assert activity.old_values == {"name": "Jane"}

    def test_fluent_for_subject(self):
        """Test fluent for_subject method."""
        user = type('User', (), {'id': 1, '__class__': type('User', (), {'__name__': 'User'})})()
        user.__class__.__name__ = 'User'
        
        activity = Activity()
        result = activity.for_subject(user)
        
        assert result is activity
        assert activity.subject_type == "User"

    def test_fluent_caused_by(self):
        """Test fluent caused_by method."""
        user = type('User', (), {'id': 1, '__class__': type('User', (), {'__name__': 'User'})})()
        user.__class__.__name__ = 'User'
        
        activity = Activity()
        result = activity.caused_by(user)
        
        assert result is activity
        assert activity.causer_type == "User"

    def test_fluent_with_properties(self):
        """Test fluent with_properties method."""
        activity = Activity()
        activity.properties = {"key1": "value1"}
        
        result = activity.with_properties({"key2": "value2"})
        
        assert result is activity
        assert activity.properties == {"key1": "value1", "key2": "value2"}

    def test_fluent_use_log(self):
        """Test fluent use_log method."""
        activity = Activity()
        result = activity.use_log("custom_log")
        
        assert result is activity
        assert activity.log_name == "custom_log"

    def test_fluent_tap(self):
        """Test fluent tap method."""
        activity = Activity()
        
        def modifier(act):
            act.description = "Modified"
        
        result = activity.tap(modifier)
        
        assert result is activity
        assert activity.description == "Modified"
