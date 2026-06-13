"""CLI for sqlalchemy-activitylog."""

from __future__ import annotations
import os
import secrets
from typing import Optional

try:
    import typer
except ImportError:
    raise ImportError("Typer is required for CLI support. Install with: pip install sqlalchemy-activitylog[cli]")

app = typer.Typer(help="sqlalchemy-activitylog CLI tools")

@app.command()
def init(
    output_path: str = typer.Option("alembic/versions", help="Path to your Alembic migrations directory"),
) -> None:
    """
    Publish the activitylog migration file into your Alembic directory (Spatie-style).
    """
    typer.echo("🚀 Preparing to publish sqlalchemy-activitylog migration...")

    if not os.path.exists(output_path):
        typer.echo(f"❌ Error: The directory '{output_path}' does not exist. Please run 'alembic init' first.")
        raise typer.Exit(code=1)

    # 1. Comportement intelligent d'Alembic : Trouver la révision parente (down_revision)
    down_revision = "None"
    try:
        from alembic.script import ScriptDirectory
        from alembic.config import Config
        if os.path.exists("alembic.ini"):
            script = ScriptDirectory.from_config(Config("alembic.ini"))
            heads = script.get_heads()
            if heads:
                down_revision = f"'{heads[0]}'"
    except Exception:
        # En cas d'échec de lecture, on laisse à None (première migration)
        pass

    # 2. Générer un ID de révision unique
    revision_id = secrets.token_hex(6)

    # 3. Le Template de migration nettoyé des index doublons
    migration_template = f"""\"\"\"
Create activities table

Revision ID: {revision_id}
Revises: {down_revision}
\"\"\"
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = '{revision_id}'
down_revision = {down_revision}
branch_labels = None
depends_on = None

def upgrade() -> None:
    op.create_table(
        "activities",
        sa.Column("id", sa.Integer, primary_key=True, index=True),
        sa.Column("log_name", sa.String(255), nullable=False, index=True),
        sa.Column("description", sa.Text, nullable=True),
        sa.Column("event", sa.String(255), nullable=False, index=True),
        sa.Column("subject_type", sa.String(255), nullable=True),
        sa.Column("subject_id", sa.Integer, nullable=True),
        sa.Column("causer_type", sa.String(255), nullable=True),
        sa.Column("causer_id", sa.Integer, nullable=True),
        sa.Column("properties", sa.JSON, nullable=False, server_default="{{}}"),
        sa.Column("batch_uuid", sa.String(36), nullable=True, index=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
            index=True,
        ),
    )
    # Index composites conservés proprement :
    op.create_index("ix_activities_subject", "activities", ["subject_type", "subject_id"])
    op.create_index("ix_activities_causer", "activities", ["causer_type", "causer_id"])

def downgrade() -> None:
    op.drop_table("activities")
"""

    # 4. Écriture (Publication) du fichier
    try:
        filename = f"{revision_id}_create_activities_table.py"
        file_path = os.path.join(output_path, filename)
        
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(migration_template)
            
        typer.echo(f"✅ Copying migration asset to: {file_path}")
        typer.echo("\n🎉 Initialization complete! Now run your migration tool:")
        typer.echo("👉 activitylog migrate  (or 'alembic upgrade head')")
        
    except Exception as e:
        typer.echo(f"❌ Failed to publish migration: {e}")
        raise typer.Exit(code=1)

@app.command()
def migrate() -> None:
    """
    Run pending migrations via Alembic.
    """
    typer.echo("Executing migrations...")
    try:
        from alembic.config import Config
        from alembic import command
        
        if not os.path.exists("alembic.ini"):
            typer.echo("❌ Error: 'alembic.ini' missing. Run 'alembic init' first.")
            raise typer.Exit(code=1)
            
        alembic_cfg = Config("alembic.ini")
        command.upgrade(alembic_cfg, "head")
        typer.echo("✅ Database updated successfully.")
    except Exception as e:
        typer.echo(f"❌ Migration failed: {e}")
        raise typer.Exit(code=1)

@app.command()
def doctor() -> None:
    """
    Diagnose common setup issues.
    """
    typer.echo("🔍 Running diagnostics...")
    typer.echo()
    
    # 1. Vérification sécurisée de SQLAlchemy
    try:
        import sqlalchemy
        version = sqlalchemy.__version__
        major = int(version.split(".")[0])
        
        if major >= 2:
            typer.echo(f"✅ SQLAlchemy {version} is installed (2.0+ required)")
        else:
            typer.echo(f"❌ SQLAlchemy {version} detected - SQLAlchemy 2.0+ is required")
    except ImportError:
        typer.echo("❌ SQLAlchemy is not installed")
    except (ValueError, IndexError):
        typer.echo("⚠️  Could not parse SQLAlchemy version format, please ensure it is 2.0+")

    # 2. Ajout de la vérification Alembic
    typer.echo()
    try:
        import alembic
        typer.echo(f"✅ Alembic {alembic.__version__} is installed")
        if os.path.exists("alembic.ini"):
            typer.echo("  ✅ 'alembic.ini' file found in current directory")
        else:
            typer.echo("  ⚠️  'alembic.ini' not found. Remember to run 'alembic init' if using migrations")
    except ImportError:
        typer.echo("❌ Alembic is not installed (Required for migrations)")

    # 3. Vérification des dépendances optionnelles
    typer.echo()
    typer.echo("Optional dependencies:")
    
    pg_installed = False
    for pg_driver in ["psycopg", "psycopg2"]:
        try:
            __import__(pg_driver)
            pg_installed = True
            break
        except ImportError:
            continue
            
    if pg_installed:
        typer.echo("  ✅ PostgreSQL driver")
    else:
        typer.echo("  ⚠️  PostgreSQL driver (optional)")

    for package_name, display_name in [
        ("fastapi", "FastAPI"),
        ("flask", "Flask"),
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
