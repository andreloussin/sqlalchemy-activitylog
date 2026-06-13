"""Tests for batch logging functionality."""

import pytest

from sqlalchemy_activitylog import activity_batch, BatchContext, Activity


class TestBatchLogging:
    """Tests for batch logging context."""

    def test_batch_context_creation(self):
        """Test creating a batch context."""
        with activity_batch() as batch:
            assert batch is not None
            assert batch.batch_uuid is not None

    def test_batch_uuid_is_unique(self):
        """Test that each batch has unique UUID."""
        with activity_batch() as batch1:
            uuid1 = batch1.batch_uuid
        
        with activity_batch() as batch2:
            uuid2 = batch2.batch_uuid
        
        assert uuid1 != uuid2

    def test_current_batch_context(self):
        """Test getting current batch context."""
        assert BatchContext.get_current() is None
        
        with activity_batch() as batch:
            assert BatchContext.get_current() is batch

    def test_current_batch_uuid(self):
        """Test getting current batch UUID."""
        assert BatchContext.get_current_batch_uuid() is None
        
        with activity_batch() as batch:
            uuid = BatchContext.get_current_batch_uuid()
            assert uuid == batch.batch_uuid

    def test_nested_batch_contexts(self):
        """Test nested batch contexts."""
        with activity_batch() as batch1:
            uuid1 = BatchContext.get_current_batch_uuid()
            
            with activity_batch() as batch2:
                uuid2 = BatchContext.get_current_batch_uuid()
                assert uuid2 != uuid1
                assert uuid2 == batch2.batch_uuid
            
            # Should revert to batch1
            uuid_current = BatchContext.get_current_batch_uuid()
            assert uuid_current == uuid1

    def test_batch_context_exit(self):
        """Test that batch context is cleared on exit."""
        with activity_batch():
            assert BatchContext.get_current() is not None
        
        assert BatchContext.get_current() is None

    def test_batch_context_exception_handling(self):
        """Test that batch context is cleared even on exception."""
        try:
            with activity_batch():
                assert BatchContext.get_current() is not None
                raise ValueError("Test exception")
        except ValueError:
            pass
        
        assert BatchContext.get_current() is None
