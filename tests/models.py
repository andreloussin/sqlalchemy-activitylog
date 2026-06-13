
from sqlalchemy import create_engine, Column, Integer, String, DateTime
from sqlalchemy.orm import declarative_base, Session, sessionmaker

from sqlalchemy_activitylog import LogsActivity, LogOptions
from sqlalchemy_activitylog.models import create_activity_model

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