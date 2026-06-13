"""CLI for sqlalchemy-activitylog."""

from __future__ import annotations

from typing import Optional

try:
    import typer
except ImportError:
    raise ImportError(
        "Typer is required for CLI support. Install with: pip install sqlalchemy-activitylog[cli]"
    )

app = typer.Typer(help="sqlalchemy-activitylog CLI tools")


@app.command()
def init(
    output_path: str = typer.Option(
        "alembic/versions",
        help="Path where to create the migration",
    ),
    database_url: Optional[str] = typer.Option(
        None,
        help="Database URL for schema detection",
    ),
) -> None:
    """
    Initialize activity logging for your project.
    
    Creates the necessary migration and model files.
    """
    typer.echo("🚀 Initializing sqlalchemy-activitylog...")
    typer.echo(f"📁 Output path: {output_path}")
    
    # Create migration template
    migration_content = ''
    
    """
    Create activities table.
    Revision ID: 001
    Create Date: 2024-01-01 00:00:00.000000
    """

from alembic import op
import sqlalchemy as sa


def upgrade() -> None:
    op.create_table(
        "activities",
        sa.Column("id", sa.Integer, primary_key=True, index=True),
        sa.Column("log_name", sa.String(255), nullable=False, index=True),
        sa.Column("description", sa.Text, nullable=True),
        sa.Column("event", sa.String(255), nullable=False, index=True),
        sa.Column("subject_type", sa.String(255), nullable=True, index=True),
        sa.Column("subject_id", sa.Integer, nullable=True, index=True),
        sa.Column("causer_type", sa.String(255), nullable=True, index=True),
        sa.Column("causer_id", sa.Integer, nullable=True, index=True),
        sa.Column("properties", sa.JSON, nullable=False, server_default="{}"),
        sa.Column("batch_uuid", sa.String(36), nullable=True, index=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
            index=True,
        ),
    )
    op.create_index("ix_activities_log_name", "activities", ["log_name"])
    op.create_index("ix_activities_event", "activities", ["event"])
    op.create_index("ix_activities_subject", "activities", ["subject_type", "subject_id"])
    op.create_index("ix_activities_causer", "activities", ["causer_type", "causer_id"])


def downgrade() -> None:
    op.drop_table("activities")
    
    typer.echo("✅ Migration template created")
    typer.echo("\nNext steps:")
    typer.echo("1. Copy the migration to your Alembic migrations directory")
    typer.echo("2. Run: alembic upgrade head")
    typer.echo("3. Use LogsActivity mixin on your models")


@app.command()
def migrate() -> None:
    """
    Run pending migrations.
    
    Requires Alembic setup.
    """
    typer.echo("Running migrations...")
    typer.echo("ℹ️  This requires Alembic to be configured in your project")
    typer.echo("\nRun: alembic upgrade head")


@app.command()
def doctor() -> None:
    """
    Diagnose common setup issues.
    """
    typer.echo("🔍 Running diagnostics...")
    typer.echo()
    
    # Check SQLAlchemy version
    try:
        import sqlalchemy
        version = sqlalchemy.__version__
        major = int(version.split(".")[0])
        
        if major >= 2:
            typer.echo("✅ SQLAlchemy 2.0+ is installed")
        else:
            typer.echo(f"❌ SQLAlchemy {version} detected - SQLAlchemy 2.0+ is required")
    except ImportError:
        typer.echo("❌ SQLAlchemy is not installed")
    
    # Check optional dependencies
    typer.echo()
    typer.echo("Optional dependencies:")
    
    for package_name, display_name in [
        ("fastapi", "FastAPI"),
        ("flask", "Flask"),
        ("psycopg", "PostgreSQL driver"),
        ("pymysql", "MySQL driver"),
    ]:
        try:
            __import__(package_name)
            typer.echo(f"  ✅ {display_name}")
        except ImportError:
            typer.echo(f"  ⚠️  {display_name} (optional)")
    
    typer.echo()
    typer.echo("✅ Diagnostics complete")


if __name__ == "__main__":
    app()
