# Examples

Real-world examples of using sqlalchemy-activitylog.

## Table of Contents

- [Basic Setup](#basic-setup)
- [Automatic Logging](#automatic-logging)
- [Manual Logging](#manual-logging)
- [Querying Activities](#querying-activities)
- [FastAPI Integration](#fastapi-integration)
- [Flask Integration](#flask-integration)
- [Advanced Patterns](#advanced-patterns)

## Basic Setup

### Define Models

```python
from sqlalchemy import Column, Integer, String, DateTime, Boolean
from sqlalchemy.orm import declarative_base
from datetime import datetime
from sqlalchemy_activitylog import LogsActivity, LogOptions

Base = declarative_base()


class User(Base, LogsActivity):
    """User model with activity logging."""
    
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True)
    username = Column(String(255), unique=True)
    email = Column(String(255))
    first_name = Column(String(255))
    last_name = Column(String(255))
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Configure activity logging
    __activitylog__ = (
        LogOptions.defaults()
        .use_log_name("users")
        .log_only(["username", "email", "first_name", "last_name", "is_active"])
        .log_only_dirty()
        .dont_submit_empty_logs()
        .set_description(
            lambda event, subject, causer: 
                f"User {subject.username} was {event}"
                if subject else f"User {event}"
        )
    )


class Post(Base, LogsActivity):
    """Blog post model."""
    
    __tablename__ = "posts"
    
    id = Column(Integer, primary_key=True)
    title = Column(String(500))
    content = Column(String)
    author_id = Column(Integer)
    published = Column(Boolean, default=False)
    published_at = Column(DateTime, nullable=True)
    view_count = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    __activitylog__ = (
        LogOptions.defaults()
        .use_log_name("posts")
        .log_only(["title", "content", "published", "published_at"])
        .log_only_dirty()
        .dont_log_if_attributes_changed_only(["view_count", "updated_at"])
    )


class Comment(Base, LogsActivity):
    """Comment model."""
    
    __tablename__ = "comments"
    
    id = Column(Integer, primary_key=True)
    post_id = Column(Integer)
    author_id = Column(Integer)
    content = Column(String)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    __activitylog__ = (
        LogOptions.defaults()
        .use_log_name("comments")
        .log_all()
    )
```

### Initialize Logger

```python
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy_activitylog import ActivityLogger, Activity, set_activity_logger

# Create engine and session
engine = create_engine("postgresql://user:password@localhost/mydb")
SessionLocal = sessionmaker(bind=engine)

# Create tables
Base.metadata.create_all(engine)

# Initialize logger
logger = ActivityLogger(Activity)

# Set causer resolver (gets current user)
def get_current_user():
    # In real app, this comes from auth context
    from sqlalchemy.orm import Session
    db = SessionLocal()
    return db.query(User).filter_by(id=1).first()

logger.set_causer_resolver(get_current_user)
logger.register_events()
set_activity_logger(logger)
```

## Automatic Logging

### Create Events

```python
from sqlalchemy.orm import Session

def create_user(db: Session, username: str, email: str) -> User:
    """Create a new user."""
    user = User(username=username, email=email)
    db.add(user)
    db.commit()
    # Activity with event="create" is automatically logged
    
    return user

# Usage
db = SessionLocal()
new_user = create_user(db, "john_doe", "john@example.com")
```

The activity is automatically stored:
```json
{
  "event": "create",
  "subject_type": "User",
  "subject_id": 1,
  "log_name": "users",
  "properties": {
    "attributes": {
      "username": "john_doe",
      "email": "john@example.com",
      "first_name": null,
      "last_name": null,
      "is_active": true
    }
  }
}
```

### Update Events

```python
def update_user(db: Session, user_id: int, **updates) -> User:
    """Update user fields."""
    user = db.query(User).filter(User.id == user_id).first()
    
    for key, value in updates.items():
        if hasattr(user, key):
            setattr(user, key, value)
    
    db.commit()
    # Activity with event="update" is automatically logged
    
    return user

# Usage
updated_user = update_user(
    db, 
    user_id=1,
    first_name="John",
    last_name="Doe"
)
```

Activity stored:
```json
{
  "event": "update",
  "subject_type": "User",
  "subject_id": 1,
  "log_name": "users",
  "properties": {
    "attributes": {
      "first_name": "John",
      "last_name": "Doe"
    },
    "old": {
      "first_name": null,
      "last_name": null
    }
  }
}
```

### Delete Events

```python
def delete_user(db: Session, user_id: int) -> None:
    """Delete a user."""
    user = db.query(User).filter(User.id == user_id).first()
    db.delete(user)
    db.commit()
    # Activity with event="delete" is automatically logged

# Usage
delete_user(db, user_id=1)
```

Activity stored:
```json
{
  "event": "delete",
  "subject_type": "User",
  "subject_id": 1,
  "log_name": "users",
  "properties": {
    "old": {
      "username": "john_doe",
      "email": "john@example.com",
      "first_name": "John",
      "last_name": "Doe",
      "is_active": true
    }
  }
}
```

## Manual Logging

### Basic Manual Log

```python
from sqlalchemy_activitylog import activity

def publish_post(db: Session, post_id: int):
    """Publish a blog post."""
    post = db.query(Post).filter(Post.id == post_id).first()
    post.published = True
    post.published_at = datetime.utcnow()
    db.commit()
    
    # Manually log the publication
    activity()
        .event("published")
        .performed_on(post)
        .log("Post published to production", session=db)
```

### Detailed Manual Log

```python
from sqlalchemy_activitylog import activity
from fastapi import Request

def publish_post(db: Session, post_id: int, request: Request):
    """Publish post with detailed metadata."""
    post = db.query(Post).filter(Post.id == post_id).first()
    post.published = True
    post.published_at = datetime.utcnow()
    db.commit()
    
    # Log with complete information
    activity()
        .event("published")
        .performed_on(post)
        .with_properties({
            "ip": request.client.host,
            "user_agent": request.headers.get("user-agent"),
            "scheduled": False,
        })
        .log(
            f"Post '{post.title}' published by {request.user.username}",
            session=db
        )
```

### Using Batch Operations

```python
from sqlalchemy_activitylog import activity_batch, activity

def bulk_import_users(db: Session, users_data: list[dict]):
    """Import multiple users and log as batch."""
    
    with activity_batch():
        for user_data in users_data:
            user = User(**user_data)
            db.add(user)
            db.commit()
            # All create events will have same batch_uuid
        
        # Log summary
        activity()
            .event("bulk_import")
            .with_properties({"count": len(users_data)})
            .log(f"Imported {len(users_data)} users", session=db)
```

### With Tap Modifier

```python
from sqlalchemy_activitylog import activity

activity()
    .event("custom")
    .performed_on(post)
    .log("Post action", session=db)
    .tap(lambda a: setattr(a, "custom_field", "custom_value"))
```

## Querying Activities

### Get All Activities for a Model

```python
from sqlalchemy_activitylog import Activity

def get_user_history(db: Session, user_id: int) -> list[Activity]:
    """Get all activities for a user."""
    activities = (
        db.query(Activity)
        .filter_by(subject_type="User", subject_id=user_id)
        .order_by(Activity.created_at.desc())
        .all()
    )
    return activities
```

### View Changes in Detail

```python
def get_user_changes(db: Session, user_id: int) -> dict:
    """Get formatted change history."""
    activities = get_user_history(db, user_id)
    
    history = []
    for activity in activities:
        entry = {
            "id": activity.id,
            "event": activity.event,
            "timestamp": activity.created_at,
            "causer": f"{activity.causer_type} #{activity.causer_id}",
            "description": activity.description,
        }
        
        if activity.event == "update":
            entry["changes"] = activity.changes
        elif activity.event == "delete":
            entry["deleted_values"] = activity.old_values
        elif activity.event == "create":
            entry["created_values"] = activity.new_values
        
        history.append(entry)
    
    return history
```

### Filter by Log Name

```python
def get_post_updates(db: Session, post_id: int) -> list[Activity]:
    """Get only post update activities."""
    return (
        db.query(Activity)
        .filter_by(
            log_name="posts",
            subject_type="Post",
            subject_id=post_id,
            event="update"
        )
        .order_by(Activity.created_at.desc())
        .all()
    )
```

### Get Activities by Causer

```python
def get_user_actions(db: Session, admin_id: int) -> list[Activity]:
    """Get all activities caused by a specific admin."""
    return (
        db.query(Activity)
        .filter_by(causer_type="User", causer_id=admin_id)
        .order_by(Activity.created_at.desc())
        .all()
    )
```

### Batch Query

```python
def get_batch_activities(db: Session, batch_uuid: str) -> list[Activity]:
    """Get all activities in a batch."""
    return (
        db.query(Activity)
        .filter_by(batch_uuid=batch_uuid)
        .order_by(Activity.created_at.asc())
        .all()
    )
```

## FastAPI Integration

### Complete Example

```python
from fastapi import FastAPI, Depends, HTTPException
from fastapi.security import HTTPBearer
from sqlalchemy.orm import Session
from datetime import datetime
from sqlalchemy_activitylog.integrations.fastapi import setup_activitylog
from sqlalchemy_activitylog import Activity, activity

app = FastAPI()
security = HTTPBearer()

# Dependency to get DB session
def get_db() -> Session:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Dependency to get current user
async def get_current_user(
    credentials: HTTPBearer = Depends(security),
    db: Session = Depends(get_db),
) -> User:
    # Simplified - in real app, verify token
    user = db.query(User).filter(User.id == 1).first()
    if not user:
        raise HTTPException(status_code=401)
    return user

# Setup activity logging
@app.on_event("startup")
async def startup():
    await setup_activitylog(
        app,
        Activity,
        causer_resolver=get_current_user,
        enable_middleware=True,
    )

# Endpoints with automatic logging
@app.post("/users")
async def create_user(
    user_data: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Create user - activity auto-logged."""
    user = User(**user_data)
    db.add(user)
    db.commit()
    return user

@app.patch("/users/{user_id}")
async def update_user(
    user_id: int,
    updates: dict,
    db: Session = Depends(get_db),
):
    """Update user - activity auto-logged."""
    user = db.query(User).filter(User.id == user_id).first()
    for key, value in updates.items():
        setattr(user, key, value)
    db.commit()
    return user

@app.delete("/users/{user_id}")
async def delete_user(
    user_id: int,
    db: Session = Depends(get_db),
):
    """Delete user - activity auto-logged."""
    user = db.query(User).filter(User.id == user_id).first()
    db.delete(user)
    db.commit()
    return {"deleted": True}

@app.post("/posts/{post_id}/publish")
async def publish_post(
    post_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Publish post with manual logging."""
    post = db.query(Post).filter(Post.id == post_id).first()
    post.published = True
    post.published_at = datetime.utcnow()
    db.commit()
    
    # Manual activity log
    activity()
        .event("published")
        .performed_on(post)
        .caused_by(current_user)
        .log("Post published", session=db)
    
    return post

@app.get("/users/{user_id}/activities")
async def get_user_activities(
    user_id: int,
    db: Session = Depends(get_db),
):
    """Get user activity history."""
    activities = (
        db.query(Activity)
        .filter_by(subject_type="User", subject_id=user_id)
        .order_by(Activity.created_at.desc())
        .all()
    )
    
    return [
        {
            "event": a.event,
            "timestamp": a.created_at,
            "description": a.description,
            "changes": a.changes if a.event == "update" else None,
        }
        for a in activities
    ]
```

## Flask Integration

### Complete Example

```python
from flask import Flask, request, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_login import current_user, login_required
from datetime import datetime
from sqlalchemy_activitylog.integrations.flask import setup_activitylog
from sqlalchemy_activitylog import Activity, activity

app = Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] = "postgresql://user:password@localhost/mydb"
db = SQLAlchemy(app)

# Setup activity logging
logger = setup_activitylog(
    app,
    Activity,
    causer_resolver=lambda: current_user,
    enable_middleware=True,
)

# Routes with automatic logging
@app.route("/users", methods=["POST"])
@login_required
def create_user():
    """Create user - activity auto-logged."""
    data = request.json
    user = User(**data)
    db.session.add(user)
    db.session.commit()
    return jsonify({"id": user.id}), 201

@app.route("/users/<int:user_id>", methods=["PATCH"])
@login_required
def update_user(user_id):
    """Update user - activity auto-logged."""
    user = db.session.get(User, user_id)
    for key, value in request.json.items():
        setattr(user, key, value)
    db.session.commit()
    return jsonify({"id": user.id})

@app.route("/posts/<int:post_id>/publish", methods=["POST"])
@login_required
def publish_post(post_id):
    """Publish post with manual logging."""
    post = db.session.get(Post, post_id)
    post.published = True
    post.published_at = datetime.utcnow()
    db.session.commit()
    
    # Manual logging
    activity()
        .event("published")
        .performed_on(post)
        .log("Post published", session=db.session)
    
    return jsonify({"id": post.id})

@app.route("/users/<int:user_id>/activities", methods=["GET"])
def get_user_activities(user_id):
    """Get user activity history."""
    activities = (
        db.session.query(Activity)
        .filter_by(subject_type="User", subject_id=user_id)
        .order_by(Activity.created_at.desc())
        .all()
    )
    
    return jsonify([
        {
            "event": a.event,
            "timestamp": a.created_at.isoformat(),
            "description": a.description,
            "changes": a.changes if a.event == "update" else None,
        }
        for a in activities
    ])
```

## Advanced Patterns

### Audit Dashboard

```python
def get_audit_dashboard(db: Session) -> dict:
    """Get audit dashboard metrics."""
    activities = db.query(Activity).all()
    
    return {
        "total_activities": len(activities),
        "by_event": {
            event: len([a for a in activities if a.event == event])
            for event in {"create", "update", "delete"}
        },
        "by_model": {
            model_type: len([a for a in activities if a.subject_type == model_type])
            for model_type in {"User", "Post", "Comment"}
        },
        "recent": [
            {
                "event": a.event,
                "subject": f"{a.subject_type} #{a.subject_id}",
                "timestamp": a.created_at,
            }
            for a in sorted(activities, key=lambda a: a.created_at, reverse=True)[:10]
        ],
    }
```

### Change Report

```python
def generate_change_report(db: Session, start_date: datetime, end_date: datetime) -> dict:
    """Generate report of changes in time period."""
    activities = (
        db.query(Activity)
        .filter(
            Activity.created_at >= start_date,
            Activity.created_at <= end_date,
            Activity.event == "update",
        )
        .all()
    )
    
    report = {}
    for activity in activities:
        key = f"{activity.subject_type} #{activity.subject_id}"
        if key not in report:
            report[key] = []
        
        report[key].append({
            "timestamp": activity.created_at,
            "changes": activity.changes,
            "causer": f"{activity.causer_type} #{activity.causer_id}",
        })
    
    return report
```

### Audit Trail Export

```python
import csv
from io import StringIO

def export_audit_trail(db: Session, model_type: str) -> str:
    """Export audit trail as CSV."""
    activities = (
        db.query(Activity)
        .filter_by(subject_type=model_type)
        .order_by(Activity.created_at.asc())
        .all()
    )
    
    output = StringIO()
    writer = csv.DictWriter(
        output,
        fieldnames=["id", "event", "subject_id", "causer", "timestamp", "description"]
    )
    writer.writeheader()
    
    for activity in activities:
        writer.writerow({
            "id": activity.id,
            "event": activity.event,
            "subject_id": activity.subject_id,
            "causer": f"{activity.causer_type} #{activity.causer_id}",
            "timestamp": activity.created_at.isoformat(),
            "description": activity.description,
        })
    
    return output.getvalue()
```
