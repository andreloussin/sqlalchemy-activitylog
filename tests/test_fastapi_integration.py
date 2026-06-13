"""Tests for FastAPI integration."""

import pytest

try:
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    HAS_FASTAPI = True
except ImportError:
    HAS_FASTAPI = False


@pytest.mark.skipif(not HAS_FASTAPI, reason="FastAPI not installed")
class TestFastAPIIntegration:
    """Tests for FastAPI integration."""

    @pytest.mark.asyncio
    async def test_setup_activitylog(self):
        """Test setting up activity log for FastAPI."""
        from sqlalchemy_activitylog.integrations.fastapi import setup_activitylog
        from sqlalchemy_activitylog import Activity
        
        app = FastAPI()
        
        logger = await setup_activitylog(
            app,
            Activity,
            enable_middleware=False,
        )
        
        assert logger is not None

    @pytest.mark.asyncio
    async def test_setup_with_causer_resolver(self):
        """Test setting up with causer resolver."""
        from sqlalchemy_activitylog.integrations.fastapi import setup_activitylog
        from sqlalchemy_activitylog import Activity
        
        app = FastAPI()
        
        test_user = {"id": 1, "name": "Test User"}
        
        async def get_current_user():
            return test_user
        
        logger = await setup_activitylog(
            app,
            Activity,
            causer_resolver=get_current_user,
            enable_middleware=False,
        )
        
        assert logger.config.causer_resolver is not None

    @pytest.mark.asyncio
    async def test_middleware_registration(self):
        """Test that middleware is registered."""
        from sqlalchemy_activitylog.integrations.fastapi import setup_activitylog
        from sqlalchemy_activitylog import Activity
        
        app = FastAPI()
        
        logger = await setup_activitylog(
            app,
            Activity,
            enable_middleware=True,
        )
        
        # Check middleware is registered
        assert len(app.middleware) > 0 or len(app.user_middleware) > 0
