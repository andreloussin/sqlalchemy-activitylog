# Quick Start Guide

This guide will help you get up and running with sqlalchemy-activitylog in 5 minutes.

## Step 1: Install

```bash
pip install sqlalchemy-activitylog
```

For FastAPI:
```bash
pip install "sqlalchemy-activitylog[fastapi]"
```

For Flask:
```bash
pip install "sqlalchemy-activitylog[flask]"
```

## Step 2: Create Models

Define your models with the `LogsActivity` mixin:

```python
# models.py
from sqlalchemy import Column, Integer, String, DateTime
from sqlalchemy.orm import declarative_base
from datetime import datetime
from sqlalchemy_activitylog import LogsActivity, LogOptions

Base = declarative_base()


class User(Base, LogsActivity):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True)
    name = Column(String(255), nullable=False)
    email = Column(String(255), unique=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Configure activity logging
    __activitylog__ = (
        LogOptions.defaults()
        .use_log_name("users")
        .log_only(["name", "email"])
        .log_only_dirty()
        .dont_submit_empty_logs()
    )


class Post(Base, LogsActivity):
    __tablename__ = "posts"
    
    id = Column(Integer, primary_key=True)
    title = Column(String(500))
    content = Column(String)
    author_id = Column(Integer)
    published = Column(Integer, default=0)
    
    __activitylog__ = (
        LogOptions.defaults()
        .use_log_name("posts")
        .log_all()
    )
```

## Step 3: Create Activity Table

Using Alembic:

```bash
# Initialize migrations if you haven't already
alembic init alembic

# Create migration for activities table
activitylog init

# Run migration
alembic upgrade head
```

Or manually with SQLAlchemy:

```python
from sqlalchemy import create_engine
from models import Base
from sqlalchemy_activitylog import Activity

engine = create_engine("postgresql://user:password@localhost/mydb")

# Create all tables including activities
Base.metadata.create_all(engine)
```

## Step 4: Initialize Logger

### FastAPI Setup

```python
# main.py
from fastapi import FastAPI, Depends
from fastapi.security import HTTPBearer
from sqlalchemy.orm import Session
from sqlalchemy_activitylog import ActivityLogger, Activity, set_activity_logger
from sqlalchemy_activitylog.integrations.fastapi import setup_activitylog

app = FastAPI()


async def get_current_user(db: Session = Depends(get_db)):
    """Extract current user from request context."""
    # Your implementation
    return current_user


@app.on_event("startup")
async def startup():
    """Setup activity logging on application startup."""
    logger = await setup_activitylog(
        app,
        Activity,
        causer_resolver=get_current_user,
        enable_middleware=True,
    )
```

### Flask Setup

```python
# app.py
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import current_user
from sqlalchemy_activitylog import ActivityLogger, Activity, set_activity_logger
from sqlalchemy_activitylog.integrations.flask import setup_activitylog

app = Flask(__name__)
db = SQLAlchemy(app)

# Setup activity logging
logger = setup_activitylog(
    app,
    Activity,
    causer_resolver=lambda: current_user,
    enable_middleware=True,
)
```

### Standalone Setup

```python
from sqlalchemy_activitylog import ActivityLogger, Activity, set_activity_logger

logger = ActivityLogger(Activity)
logger.set_causer_resolver(lambda: current_user)
logger.register_events()
set_activity_logger(logger)
```

## Step 5: Use It!

### Automatic Logging

```python
from models import User
from sqlalchemy.orm import Session

def create_user(db: Session, name: str, email: str):
    user = User(name=name, email=email)
    db.add(user)
    db.commit()  # Automatically logs "create" event
    return user


def update_user(db: Session, user_id: int, name: str):
    user = db.query(User).filter(User.id == user_id).first()
    user.name = name
    db.commit()  # Automatically logs "update" event
    return user


def delete_user(db: Session, user_id: int):
    user = db.query(User).filter(User.id == user_id).first()
    db.delete(user)
    db.commit()  # Automatically logs "delete" event
```

### Manual Logging

```python
from sqlalchemy_activitylog import activity

@app.post("/posts/{post_id}/publish")
def publish_post(post_id: int, db: Session = Depends(get_db)):
    post = db.query(Post).filter(Post.id == post_id).first()
    post.published = True
    db.commit()
    
    # Manually log the publication
    activity()
        .event("published")
        .performed_on(post)
        .with_properties({"status": "live"})
        .log(f"Post '{post.title}' published to production", session=db)
    
    return post
```

### Query Activities

```python
from sqlalchemy_activitylog import Activity
from sqlalchemy.orm import Session

def get_user_history(db: Session, user_id: int):
    """Get all activities for a user."""
    activities = (
        db.query(Activity)
        .filter_by(subject_type="User", subject_id=user_id)
        .order_by(Activity.created_at.desc())
        .all()
    )
    return activities


def get_changes(db: Session, activity_id: int):
    """Get formatted changes from an activity."""
    activity = db.query(Activity).filter_by(id=activity_id).first()
    changes = activity.changes
    
    return {
        "event": activity.event,
        "changes": changes,
        "timestamp": activity.created_at,
    }
```

## Step 6: View Results

The Activity model now contains all your audit trail:

```python
from sqlalchemy_activitylog import Activity

activity = db.query(Activity).first()

print(f"Event: {activity.event}")
print(f"Subject: {activity.subject_type} #{activity.subject_id}")
print(f"Causer: {activity.causer_type} #{activity.causer_id}")
print(f"Changes: {activity.changes}")
print(f"Timestamp: {activity.created_at}")

# For update events, see what changed:
if activity.event == "update":
    for field, change in activity.changes.items():
        print(f"{field}: {change['old']} -> {change['new']}")
```

## Common Patterns

### Batch Operations

```python
from sqlalchemy_activitylog import activity_batch

with activity_batch():
    # All operations in this block share a batch_uuid
    db.add(User(name="Alice"))
    db.add(User(name="Bob"))
    db.commit()
    
    # All activities created above have the same batch_uuid
```

### Custom Descriptions

```python
class Post(Base, LogsActivity):
    __tablename__ = "posts"
    # ... columns ...
    
    __activitylog__ = (
        LogOptions.defaults()
        .set_description(
            lambda event, subject, causer: 
                f"Post '{subject.title}' was {event} by {causer.name}"
        )
    )
```

### Soft Delete

```python
from sqlalchemy_activitylog import SoftDeleteMixin
from datetime import datetime

class User(Base, LogsActivity, SoftDeleteMixin):
    __tablename__ = "users"
    # ... columns ...
    deleted_at = Column(DateTime, nullable=True)

# Soft delete
user.soft_delete(activity_logger=logger)

# Check if deleted
if user.is_deleted():
    print("User is soft-deleted")

# Restore
user.restore(activity_logger=logger)
```

## Next Steps

- Read the [API Reference](API.md) for complete documentation
- Check out [examples](examples.md) for more use cases
- Review [tests](../tests) for additional patterns

## Troubleshooting

### Activities not being logged

1. Make sure `logger.register_events()` was called
2. Verify `set_activity_logger(logger)` was called for manual logging
3. Check that the Activity table exists in your database
4. Ensure the model has the `LogsActivity` mixin

### Missing request metadata

1. Verify middleware is enabled in setup
2. Check that the request metadata resolver is configured
3. Make sure you're using `activity_log_middleware` in FastAPI

### Wrong causer

1. Verify the causer resolver is correctly configured
2. Check that `current_user` or equivalent is available
3. Ensure the user object has an `id` attribute

## Getting Help

- Open an issue on GitHub
- Check existing documentation and examples
- Review the test suite for usage patterns
