"""Pytest configuration and fixtures."""

import pytest
from datetime import datetime
from typing import Generator

from sqlalchemy import create_engine, Column, Integer, String, DateTime
from sqlalchemy.orm import declarative_base, Session, sessionmaker

from sqlalchemy_activitylog import (
    ActivityLogger,
    LogsActivity,
    LogOptions,
)
from sqlalchemy_activitylog.models import create_activity_model

# Create in-memory SQLite database for testing
TEST_DATABASE_URL = "sqlite:///:memory:"

Base = declarative_base()


class User(Base, LogsActivity):
    """Test User model."""

    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    name = Column(String(255))
    email = Column(String(255))

    __activitylog__ = (
        LogOptions.defaults()
        .use_log_name("users")
        .log_only(["name", "email"])
    )


class Post(Base, LogsActivity):
    """Test Post model."""

    __tablename__ = "posts"

    id = Column(Integer, primary_key=True)
    title = Column(String(255))
    content = Column(String(1000))
    published = Column(Integer, default=0)

    __activitylog__ = (
        LogOptions.defaults()
        .use_log_name("posts")
        .log_all()
    )

ActivityModel = create_activity_model(
    base=Base,
    table_name="activities",
)

@pytest.fixture
def engine():
    """Create an in-memory SQLite engine for testing."""
    engine = create_engine(TEST_DATABASE_URL, echo=False)
    Base.metadata.create_all(engine)
    return engine


@pytest.fixture
def db(engine) -> Generator[Session, None, None]:
    """Create a new database session for each test."""
    connection = engine.connect()
    transaction = connection.begin()
    session = sessionmaker(bind=connection)()

    yield session

    session.close()
    transaction.rollback()
    connection.close()


@pytest.fixture
def logger(db) -> ActivityLogger:
    """Create an ActivityLogger instance."""
    logger = ActivityLogger(ActivityModel)

    # Mock causer resolver
    _test_causer = None
    logger.set_causer_resolver(lambda: _test_causer)
    
    # Mock request metadata resolver
    logger.set_request_metadata_resolver(lambda: {})
    
    # Register events
    logger.register_events()
    
    return logger


@pytest.fixture
def set_causer(logger):
    """Fixture to set the current test causer."""
    def _set_causer(user):
        logger.config.set_causer_resolver(lambda: user)
    return _set_causer
