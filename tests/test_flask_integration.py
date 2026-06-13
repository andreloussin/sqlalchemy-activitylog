"""Tests for Flask integration."""

import pytest

try:
    from flask import Flask
    HAS_FLASK = True
except ImportError:
    HAS_FLASK = False


@pytest.mark.skipif(not HAS_FLASK, reason="Flask not installed")
class TestFlaskIntegration:
    """Tests for Flask integration."""

    def test_setup_activitylog(self):
        """Test setting up activity log for Flask."""
        from sqlalchemy_activitylog.integrations.flask import setup_activitylog
        from sqlalchemy_activitylog import Activity
        
        app = Flask(__name__)
        
        logger = setup_activitylog(
            app,
            Activity,
            enable_middleware=False,
        )
        
        assert logger is not None

    def test_setup_with_causer_resolver(self):
        """Test setting up with causer resolver."""
        from sqlalchemy_activitylog.integrations.flask import setup_activitylog
        from sqlalchemy_activitylog import Activity
        
        app = Flask(__name__)
        
        test_user = {"id": 1, "name": "Test User"}
        
        def get_current_user():
            return test_user
        
        logger = setup_activitylog(
            app,
            Activity,
            causer_resolver=get_current_user,
            enable_middleware=False,
        )
        
        assert logger.config.causer_resolver is not None

    def test_setup_with_request_metadata_resolver(self):
        """Test setting up with request metadata resolver."""
        from sqlalchemy_activitylog.integrations.flask import setup_activitylog
        from sqlalchemy_activitylog import Activity
        
        app = Flask(__name__)
        
        def get_metadata():
            return {"custom": "metadata"}
        
        logger = setup_activitylog(
            app,
            Activity,
            request_metadata_resolver=get_metadata,
            enable_middleware=False,
        )
        
        metadata = logger.config.get_request_metadata()
        assert metadata.get("custom") == "metadata"
