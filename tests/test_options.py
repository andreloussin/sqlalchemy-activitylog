"""Tests for LogOptions configuration."""

import pytest

from sqlalchemy_activitylog import LogOptions, LoggingStrategy


class TestLogOptions:
    """Tests for LogOptions builder."""

    def test_defaults(self):
        """Test LogOptions defaults."""
        opts = LogOptions.defaults()
        
        assert opts.log_name == "default"
        assert opts.logging_strategy == LoggingStrategy.ALL
        assert opts.log_only_dirty_flag is False
        assert opts.submit_empty_flag is True

    def test_use_log_name(self):
        """Test setting log name."""
        opts = LogOptions.defaults().use_log_name("users")
        
        assert opts.log_name == "users"

    def test_log_all(self):
        """Test log_all strategy."""
        opts = LogOptions.defaults().log_all()
        
        assert opts.logging_strategy == LoggingStrategy.ALL
        assert opts.should_log_attribute("any_attr") is True

    def test_log_only(self):
        """Test log_only strategy."""
        opts = LogOptions.defaults().log_only(["name", "email"])
        
        assert opts.logging_strategy == LoggingStrategy.ONLY
        assert opts.should_log_attribute("name") is True
        assert opts.should_log_attribute("email") is True
        assert opts.should_log_attribute("password") is False

    def test_log_except(self):
        """Test log_except strategy."""
        opts = LogOptions.defaults().log_except(["password", "token"])
        
        assert opts.logging_strategy == LoggingStrategy.EXCEPT
        assert opts.should_log_attribute("name") is True
        assert opts.should_log_attribute("password") is False
        assert opts.should_log_attribute("token") is False

    def test_exclude_attributes(self):
        """Test exclude_attributes alias."""
        opts = LogOptions.defaults().exclude_attributes(["password"])
        
        assert opts.should_log_attribute("password") is False
        assert opts.should_log_attribute("name") is True

    def test_log_only_dirty(self):
        """Test log_only_dirty flag."""
        opts = LogOptions.defaults().log_only_dirty()
        
        assert opts.log_only_dirty_flag is True

    def test_dont_submit_empty_logs(self):
        """Test dont_submit_empty_logs flag."""
        opts = LogOptions.defaults().dont_submit_empty_logs()
        
        assert opts.should_submit_empty() is False

    def test_dont_log_if_attributes_changed_only(self):
        """Test dont_log_if_attributes_changed_only."""
        opts = LogOptions.defaults().dont_log_if_attributes_changed_only(["updated_at"])
        
        assert opts.ignore_if_changed_only == ["updated_at"]

    def test_set_description_with_callback(self):
        """Test setting description with callback."""
        def desc_fn(event, subject, causer):
            return f"Event: {event}"
        
        opts = LogOptions.defaults().set_description(desc_fn)
        
        description = opts.get_description("create", None, None)
        assert description == "Event: create"

    def test_description_with_subject_and_causer(self):
        """Test description callback with subject and causer."""
        def desc_fn(event, subject, causer):
            subject_name = subject.name if subject else "Unknown"
            causer_name = causer.name if causer else "Unknown"
            return f"{subject_name} {event} by {causer_name}"
        
        opts = LogOptions.defaults().set_description(desc_fn)
        
        class User:
            name = "John"
        
        description = opts.get_description("updated", User(), User())
        assert description == "John updated by John"

    def test_chainable_api(self):
        """Test that builder API is chainable."""
        opts = (LogOptions.defaults()
            .use_log_name("posts")
            .log_only(["title", "content"])
            .log_only_dirty()
            .dont_submit_empty_logs())
        
        assert opts.log_name == "posts"
        assert opts.logging_strategy == LoggingStrategy.ONLY
        assert opts.log_only_dirty_flag is True
        assert opts.submit_empty_flag is False

    def test_copy(self):
        """Test copying LogOptions."""
        opts1 = LogOptions.defaults().use_log_name("users").log_only(["name"])
        opts2 = opts1.copy()
        
        assert opts1.log_name == opts2.log_name
        assert opts1.logged_attributes == opts2.logged_attributes
        
        # Modify copy and ensure original is unchanged
        opts2.use_log_name("posts")
        assert opts1.log_name == "users"
        assert opts2.log_name == "posts"
