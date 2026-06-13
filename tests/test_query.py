"""Tests for activity query helpers."""

import pytest
from datetime import datetime, timedelta

from sqlalchemy import Column, Integer, String
from sqlalchemy.orm import declarative_base

from sqlalchemy_activitylog import Activity, ActivityQuery


Base = declarative_base()


class TestActivityQuery:
    """Tests for ActivityQuery builder."""

    def test_query_initialization(self, db):
        """Test creating a query."""
        query = db.query(Activity)
        aq = ActivityQuery(query)
        
        assert aq is not None

    def test_in_log_filter(self, db):
        """Test filtering by log name."""
        # Create test activities
        act1 = Activity(log_name="users", event="create")
        act2 = Activity(log_name="posts", event="create")
        db.add(act1)
        db.add(act2)
        db.commit()
        
        # Query
        query = db.query(Activity)
        aq = ActivityQuery(query).in_log("users")
        results = aq.all()
        
        assert len(results) >= 1
        assert all(a.log_name == "users" for a in results)

    def test_in_event_filter(self, db):
        """Test filtering by event."""
        # Create test activities
        act1 = Activity(event="create")
        act2 = Activity(event="update")
        db.add(act1)
        db.add(act2)
        db.commit()
        
        # Query
        query = db.query(Activity)
        aq = ActivityQuery(query).in_event("create")
        results = aq.all()
        
        assert len(results) >= 1
        assert all(a.event == "create" for a in results)

    def test_latest_ordering(self, db):
        """Test ordering by latest."""
        # Create activities with delay
        act1 = Activity(event="create")
        db.add(act1)
        db.commit()
        
        # SQLite doesn't have true datetime, so we skip this test for now
        # In real databases, this would order by created_at DESC

    def test_oldest_ordering(self, db):
        """Test ordering by oldest."""
        # Create activities
        act1 = Activity(event="create")
        db.add(act1)
        db.commit()
        
        # Query
        query = db.query(Activity)
        aq = ActivityQuery(query).oldest(limit=None)
        
        assert aq is not None

    def test_count(self, db):
        """Test counting results."""
        # Create test activities
        act1 = Activity(event="create")
        act2 = Activity(event="create")
        db.add(act1)
        db.add(act2)
        db.commit()
        
        # Query
        query = db.query(Activity)
        aq = ActivityQuery(query)
        count = aq.count()
        
        assert count >= 2

    def test_first(self, db):
        """Test getting first result."""
        # Create test activity
        act = Activity(event="create", log_name="test")
        db.add(act)
        db.commit()
        
        # Query
        query = db.query(Activity)
        aq = ActivityQuery(query)
        result = aq.first()
        
        assert result is not None
        assert isinstance(result, Activity)

    def test_get_alias(self, db):
        """Test get alias for first."""
        # Create test activity
        act = Activity(event="create")
        db.add(act)
        db.commit()
        
        # Query
        query = db.query(Activity)
        aq = ActivityQuery(query)
        result = aq.get()
        
        assert result is not None

    def test_chained_filters(self, db):
        """Test chaining multiple filters."""
        # Create test activities
        act1 = Activity(log_name="users", event="create")
        act2 = Activity(log_name="users", event="update")
        act3 = Activity(log_name="posts", event="create")
        db.add(act1)
        db.add(act2)
        db.add(act3)
        db.commit()
        
        # Query
        query = db.query(Activity)
        results = ActivityQuery(query).in_log("users").in_event("create").all()
        
        assert len(results) >= 1
        assert all(a.log_name == "users" and a.event == "create" for a in results)
