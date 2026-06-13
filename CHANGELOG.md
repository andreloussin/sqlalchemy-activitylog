# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0] - 2024-01-01

### Added

- Initial release
- Automatic activity logging for SQLAlchemy models
- Manual activity logging with fluent API
- Dirty attribute tracking (log only changed fields)
- Change history in JSON format
- Subject and causer support
- Batch operation logging
- Request metadata capture
- Query helpers and filters
- Soft delete support
- FastAPI integration with middleware
- Flask integration
- CLI tools for initialization and diagnostics
- Comprehensive test suite
- Complete documentation and examples

### Features

- ✅ Automatic logging of create/update/delete events
- ✅ Manual activity logging
- ✅ Dirty tracking
- ✅ Fluent builder API
- ✅ Batch operations
- ✅ Request metadata
- ✅ Query API
- ✅ Soft delete support
- ✅ FastAPI/Flask integration
- ✅ PostgreSQL, MySQL, SQLite support
- ✅ Full type hints
- ✅ Production-ready

## Future Releases

Planned features for future versions:

- [ ] Elasticsearch integration for large-scale auditing
- [ ] Activity log events (hooks/callbacks)
- [ ] Advanced filtering and searching
- [ ] Multi-tenancy support
- [ ] Encryption for sensitive data
- [ ] Activity purging/archiving strategies
- [ ] GraphQL API for querying activities
- [ ] Django ORM support
- [ ] Polars/Arrow export for analytics
- [ ] Web UI for browsing audit trails
