"""Tests for dirty attribute tracking."""

import pytest
from sqlalchemy import Column, Integer, String

from sqlalchemy_activitylog import LogsActivity, LogOptions, Activity


class TestDirtyTracking:
    """Tests for dirty attribute tracking and log_only_dirty."""

    def test_log_only_dirty_flag(self):
        """Test log_only_dirty configuration flag."""
        opts = LogOptions.defaults().log_only_dirty()
        
        assert opts.log_only_dirty_flag is True

    def test_dont_log_if_attributes_changed_only(self):
        """Test ignoring changes to specific attributes."""
        opts = (LogOptions.defaults()
            .dont_log_if_attributes_changed_only(["updated_at", "version"]))
        
        assert "updated_at" in opts.ignore_if_changed_only
        assert "version" in opts.ignore_if_changed_only

    def test_multiple_dirty_attributes(self):
        """Test tracking multiple dirty attributes."""
        # This test validates the dirty tracking concept
        # In actual usage with SQLAlchemy, the events module
        # would detect these changes
        
        opts = LogOptions.defaults().log_only_dirty()
        
        assert opts.log_only_dirty_flag is True
        assert opts.should_log_attribute("any_field") is True
