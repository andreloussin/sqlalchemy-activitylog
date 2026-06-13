"""Tests for soft delete support."""

import pytest
from datetime import datetime

from sqlalchemy import Column, Integer, String, DateTime
from sqlalchemy.orm import declarative_base

from sqlalchemy_activitylog import LogsActivity, LogOptions, SoftDeleteMixin

Base = declarative_base()


class SoftDeleteUser(Base, LogsActivity, SoftDeleteMixin):
    """Test User model with soft delete support."""

    __tablename__ = "soft_delete_users"

    id = Column(Integer, primary_key=True)
    name = Column(String(255))
    deleted_at = Column(DateTime, nullable=True)

    __activitylog__ = (
        LogOptions.defaults()
        .use_log_name("users")
        .log_all()
    )


class TestSoftDeleteMixin:
    """Tests for SoftDeleteMixin."""

    def test_is_deleted_returns_false_initially(self):
        """Test is_deleted returns False for new records."""
        user = SoftDeleteUser(name="John")
        
        assert user.is_deleted() is False

    def test_is_deleted_returns_true_when_deleted_at_set(self):
        """Test is_deleted returns True when deleted_at is set."""
        user = SoftDeleteUser(name="John")
        user.deleted_at = datetime.utcnow()
        
        assert user.is_deleted() is True

    def test_soft_delete(self, logger, db):
        """Test soft deleting a record."""
        user = SoftDeleteUser(name="John")
        db.add(user)
        db.commit()
        
        user.soft_delete(logger)
        
        assert user.deleted_at is not None
        assert user.is_deleted() is True

    def test_restore(self, logger, db):
        """Test restoring a soft-deleted record."""
        user = SoftDeleteUser(name="John")
        user.deleted_at = datetime.utcnow()
        db.add(user)
        db.commit()
        
        user.restore(logger)
        
        assert user.deleted_at is None
        assert user.is_deleted() is False
