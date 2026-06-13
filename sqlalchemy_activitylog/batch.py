"""Batch logging context manager for sqlalchemy-activitylog."""

from __future__ import annotations

from contextlib import contextmanager
from typing import Iterator, Optional

from .utils import generate_batch_uuid


class BatchContext:
    """Context manager for batch logging."""

    _current: Optional[BatchContext] = None

    def __init__(self) -> None:
        """Initialize a batch context."""
        self.batch_uuid: str = generate_batch_uuid()
        self._previous: Optional[BatchContext] = None

    def __enter__(self) -> BatchContext:
        """Enter the batch context."""
        self._previous = BatchContext._current
        BatchContext._current = self
        return self

    def __exit__(self, exc_type: object, exc_val: object, exc_tb: object) -> None:
        """Exit the batch context."""
        BatchContext._current = self._previous

    @classmethod
    def get_current(cls) -> Optional[BatchContext]:
        """Get the current active batch context."""
        return cls._current

    @classmethod
    def get_current_batch_uuid(cls) -> Optional[str]:
        """Get the current batch UUID, if in a batch context."""
        current = cls.get_current()
        return current.batch_uuid if current else None


@contextmanager
def activity_batch() -> Iterator[BatchContext]:
    """
    Context manager for batch logging.
    
    All activities logged within this context will share the same batch_uuid.
    
    Example:
        with activity_batch():
            # Create/update/delete multiple models
            db.add(user)
            db.commit()
            
            # All activities will have the same batch_uuid
    """
    context = BatchContext()
    with context:
        yield context
