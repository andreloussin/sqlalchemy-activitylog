# API Reference

Complete API documentation for sqlalchemy-activitylog.

## Core Classes

### `Activity`

The model class that stores activity records.

#### Properties

- `id: int` - Primary key
- `log_name: str` - Channel name (default: "default")
- `event: str` - Event type (create, update, delete, custom)
- `description: Optional[str]` - Human-readable description
- `subject_type: Optional[str]` - Model type that was modified
- `subject_id: Optional[int]` - ID of model that was modified
- `causer_type: Optional[str]` - Model type of user who made change
- `causer_id: Optional[int]` - ID of user who made change
- `properties: dict` - JSON data with change tracking
- `batch_uuid: Optional[str]` - Batch operation identifier
- `created_at: datetime` - When activity was created

#### Computed Properties

- `changes: dict[str, dict]` - Formatted before/after changes
- `old_values: dict` - Old values from properties
- `new_values: dict` - New values from properties

#### Methods

```python
def for_subject(subject: Any) -> Activity:
    """Set the subject (fluent)."""

def caused_by(causer: Optional[Any]) -> Activity:
    """Set the causer (fluent)."""

def with_properties(properties: dict) -> Activity:
    """Add custom properties (fluent)."""

def use_log(log_name: str) -> Activity:
    """Set log name (fluent)."""

def tap(fn: Callable[[Activity], None]) -> Activity:
    """Apply modifier function (fluent)."""
```

### `ActivityLogger`

Main logger class for creating and managing activities.

#### Constructor

```python
def __init__(
    activity_model: Type[Activity],
    config: Optional[ActivityLogConfig] = None,
) -> None:
    """Initialize the logger."""
```

#### Methods

```python
def set_causer_resolver(
    resolver: Callable[[], Optional[object]]
) -> None:
    """Set function to get current user."""

def set_request_metadata_resolver(
    resolver: Callable[[], dict]
) -> None:
    """Set function to get request metadata."""

def register_events() -> None:
    """Register SQLAlchemy event listeners."""

def log(
    description: str,
    session: Optional[Session] = None,
    log_name: Optional[str] = None,
    event: str = "manual",
    subject: Optional[Any] = None,
    causer: Optional[Any] = None,
    properties: Optional[dict] = None,
) -> Activity:
    """Create a manual activity entry."""

def restore(
    subject: Any,
    causer: Optional[Any] = None,
    session: Optional[Session] = None,
) -> Optional[Activity]:
    """Log a restore event (for soft-deletes)."""
```

### `ManualActivityLogger`

Fluent builder for creating manual activity entries.

#### Methods

```python
def event(event: str) -> ManualActivityLogger:
    """Set event type."""

def use_log(log_name: str) -> ManualActivityLogger:
    """Set log channel."""

def performed_on(subject: Any) -> ManualActivityLogger:
    """Set subject (what was acted upon)."""

def caused_by(causer: Any) -> ManualActivityLogger:
    """Set causer (who performed action)."""

def with_properties(properties: dict) -> ManualActivityLogger:
    """Add custom properties."""

def tap(fn: Callable[[Any], None]) -> ManualActivityLogger:
    """Apply modifier before saving."""

def log(
    description: str,
    session: Optional[Session] = None,
) -> Activity:
    """Create and save the activity."""
```

### `LogOptions`

Builder for configuring model logging behavior.

#### Class Methods

```python
@classmethod
def defaults(cls) -> LogOptions:
    """Create LogOptions with defaults."""
```

#### Instance Methods

```python
def use_log_name(name: str) -> LogOptions:
    """Set log channel."""

def log_all() -> LogOptions:
    """Log all attributes (default)."""

def log_only(attributes: list[str]) -> LogOptions:
    """Log only specified attributes."""

def log_except(attributes: list[str]) -> LogOptions:
    """Log all except specified attributes."""

def exclude_attributes(attributes: list[str]) -> LogOptions:
    """Alias for log_except."""

def log_only_dirty() -> LogOptions:
    """Only log changed attributes."""

def dont_submit_empty_logs() -> LogOptions:
    """Don't create logs if nothing changed."""

def dont_log_if_attributes_changed_only(
    attributes: list[str]
) -> LogOptions:
    """Ignore changes to specified attributes."""

def set_description(
    fn: Callable[[str, Optional[Any], Optional[Any]], str]
) -> LogOptions:
    """Set description generator function."""

def should_log_attribute(attribute: str) -> bool:
    """Check if attribute should be logged."""

def should_submit_empty() -> bool:
    """Check if empty logs should be submitted."""

def get_description(
    event: str,
    subject: Optional[Any] = None,
    causer: Optional[Any] = None,
) -> Optional[str]:
    """Generate description."""

def copy() -> LogOptions:
    """Create a copy of options."""
```

### `ActivityLogConfig`

Global configuration object.

#### Properties

- `enabled: bool = True` - Enable/disable logging
- `table_name: str = "activities"` - Activity table name
- `database_schema: Optional[str] = None` - Schema name
- `default_log_name: str = "default"` - Default log channel
- `submit_empty_logs: bool = False` - Submit if no changes
- `store_request_metadata: bool = True` - Capture request data
- `causer_resolver: Optional[Callable]` - Function to get current user
- `request_metadata_resolver: Optional[Callable]` - Function to get request info

#### Methods

```python
@classmethod
def instance(cls) -> ActivityLogConfig:
    """Get global config instance."""

@classmethod
def set_instance(cls, config: ActivityLogConfig) -> None:
    """Set global config instance."""

def set_causer_resolver(
    resolver: Callable[[], Optional[object]]
) -> None:
    """Set causer resolver."""

def set_request_metadata_resolver(
    resolver: Callable[[], dict]
) -> None:
    """Set request metadata resolver."""

def get_causer(self) -> Optional[object]:
    """Get current causer."""

def get_request_metadata(self) -> dict:
    """Get current request metadata."""
```

## Mixins

### `LogsActivity`

Mixin to add activity logging to models.

```python
class MyModel(Base, LogsActivity):
    __activitylog__ = LogOptions.defaults()
```

#### Methods

```python
def activities(
    activity_model: Optional[Type] = None
) -> list:
    """Get all activities for this instance."""

def activity_in_log(
    log_name: str,
    activity_model: Optional[Type] = None
) -> list:
    """Get activities in specific log."""

def activity_for_event(
    event: str,
    activity_model: Optional[Type] = None
) -> list:
    """Get activities for specific event."""

@classmethod
def caused_activities(
    cls,
    causer: Any,
    activity_model: Optional[Type] = None
) -> list:
    """Get activities caused by a user."""
```

### `SoftDeleteMixin`

Mixin for soft delete support.

#### Methods

```python
def is_deleted(self) -> bool:
    """Check if soft-deleted."""

def restore(
    activity_logger: Optional[ActivityLogger] = None
) -> None:
    """Restore soft-deleted record."""

def soft_delete(
    activity_logger: Optional[ActivityLogger] = None
) -> None:
    """Soft delete this record."""
```

## Query Helpers

### `ActivityQuery`

Fluent query builder for activities.

```python
def for_subject(subject: Any) -> ActivityQuery:
    """Filter by subject."""

def caused_by(causer: Any) -> ActivityQuery:
    """Filter by causer."""

def in_log(log_name: str) -> ActivityQuery:
    """Filter by log name."""

def in_event(event: str) -> ActivityQuery:
    """Filter by event."""

def latest(limit: int = 1) -> ActivityQuery:
    """Order by latest (desc)."""

def oldest(limit: int = 1) -> ActivityQuery:
    """Order by oldest (asc)."""

def all(self) -> list:
    """Get all results."""

def first(self) -> Optional[Any]:
    """Get first result."""

def count(self) -> int:
    """Count results."""

def get(self) -> Optional[Any]:
    """Alias for first()."""
```

## Batch Operations

### `activity_batch()`

Context manager for batch logging.

```python
from sqlalchemy_activitylog import activity_batch

with activity_batch():
    # All activities created here share batch_uuid
    ...
```

### `BatchContext`

Manual batch context management.

```python
def __init__(self) -> None:
    """Initialize batch."""

@classmethod
def get_current(cls) -> Optional[BatchContext]:
    """Get current batch."""

@classmethod
def get_current_batch_uuid(cls) -> Optional[str]:
    """Get current batch UUID."""
```

## Integrations

### FastAPI

```python
async def setup_activitylog(
    app: FastAPI,
    activity_model: Type[Activity],
    causer_resolver: Optional[Callable] = None,
    request_metadata_resolver: Optional[Callable] = None,
    enable_middleware: bool = True,
) -> ActivityLogger:
    """Setup activity logging for FastAPI."""
```

### Flask

```python
def setup_activitylog(
    app: Flask,
    activity_model: Type[Activity],
    causer_resolver: Optional[Callable] = None,
    request_metadata_resolver: Optional[Callable] = None,
    enable_middleware: bool = True,
) -> ActivityLogger:
    """Setup activity logging for Flask."""
```

## Global Functions

```python
def activity() -> ManualActivityLogger:
    """Create manual activity (requires global logger)."""

def get_activity_logger() -> Optional[ActivityLogger]:
    """Get global logger instance."""

def set_activity_logger(logger: ActivityLogger) -> None:
    """Set global logger instance."""

def get_config() -> ActivityLogConfig:
    """Get global config."""

def set_config(config: ActivityLogConfig) -> None:
    """Set global config."""

def create_activity_model(
    base: type = Base,
    table_name: str = "activities",
    schema: Optional[str] = None,
) -> type:
    """Create custom Activity model."""
```

## Enums

### `LoggingStrategy`

```python
class LoggingStrategy(str, Enum):
    ALL = "all"
    ONLY = "only"
    EXCEPT = "except"
```

## Utility Functions

```python
def get_class_name(obj: Any) -> str:
    """Get class name of object."""

def get_model_id(obj: Any) -> Any:
    """Get primary key of model."""

def resolve_attribute_value(
    obj: Any,
    path: str,
) -> Any:
    """Resolve nested attribute using dot notation."""

def format_description(
    template: str,
    event: Optional[str] = None,
    subject: Optional[Any] = None,
    causer: Optional[Any] = None,
) -> str:
    """Format description template with placeholders."""

def serialize_value(value: Any) -> Any:
    """Serialize value to JSON-compatible type."""
```

## Properties JSON Schema

Activities store change information in the `properties` JSON column using a standard schema:

### Create Event

```json
{
  "attributes": {
    "field1": "value1",
    "field2": "value2"
  },
  "request": {
    "id": "req-uuid",
    "ip": "192.168.1.1",
    "user_agent": "Mozilla/...",
    "url": "https://example.com/users",
    "method": "POST"
  }
}
```

### Update Event

```json
{
  "attributes": {
    "name": "New Name"
  },
  "old": {
    "name": "Old Name"
  },
  "request": { ... }
}
```

### Delete Event

```json
{
  "old": {
    "field1": "value1",
    "field2": "value2"
  },
  "request": { ... }
}
```

## Configuration Options

```python
ActivityLogConfig(
    enabled=True,                           # Enable/disable
    table_name="activities",               # Table name
    database_schema=None,                  # Schema
    default_log_name="default",            # Default channel
    submit_empty_logs=False,               # Submit if nothing changed
    store_request_metadata=True,           # Capture request data
    causer_resolver=None,                  # Get current user
    request_metadata_resolver=None,        # Get request info
)
```

## Examples

See [examples.md](examples.md) for detailed usage examples.
