from unittest.mock import patch
from typer.testing import CliRunner
import pytest

# On importe l'application Typer. 
from sqlalchemy_activitylog.cli.main import app

runner = CliRunner()


@pytest.fixture
def clean_env(tmp_path, monkeypatch):
    """
    Fixture pour isoler les tests. 
    Elle simule un environnement de projet vide dans un dossier temporaire.
    """
    # Change le répertoire de travail vers le dossier temporaire pour ne pas toucher au vrai projet
    monkeypatch.chdir(tmp_path)
    return tmp_path


def test_init_fails_without_versions_directory(clean_env):
    """Vérifie que la commande 'init' échoue si le dossier de versions n'existe pas."""
    result = runner.invoke(app, ["init", "--output-path", "alembic/versions"])
    
    assert result.exit_code == 1
    assert "❌ Error: The directory 'alembic/versions' does not exist" in result.stdout


def test_init_creates_migration_file_successfully(clean_env):
    """Vérifie le succès de 'init' et la bonne création du fichier avec down_revision=None."""
    # Création du dossier requis
    versions_dir = clean_env / "alembic" / "versions"
    versions_dir.mkdir(parents=True)

    result = runner.invoke(app, ["init", "--output-path", str(versions_dir)])
    
    assert result.exit_code == 0
    assert "✅ Copying migration asset to" in result.stdout
    
    # Vérification qu'un fichier de migration .py a été généré
    generated_files = list(versions_dir.glob("*.py"))
    assert len(generated_files) == 1
    
    # Lecture du contenu pour vérifier que down_revision est à None
    file_content = generated_files[0].read_text()
    assert "down_revision = None" in file_content
    assert 'op.create_table' in file_content
    assert '"activities"' in file_content


def test_init_detects_existing_alembic_head(clean_env):
    """Vérifie que 'init' détecte automatiquement une migration existante pour s'y chaîner."""
    versions_dir = clean_env / "alembic" / "versions"
    versions_dir.mkdir(parents=True)
    
    # Simuler un fichier alembic.ini et une migration existante 'abc123xyz'
    alembic_ini = clean_env / "alembic.ini"
    alembic_ini.write_text("[alembic]\nscript_location = alembic")
    
    # On mock le comportement d'Alembic pour éviter de devoir configurer un vrai moteur de BDD
    with patch("alembic.script.ScriptDirectory.from_config") as mock_from_config:
        mock_script = mock_from_config.return_value
        mock_script.get_heads.return_value = ["abc123xyz"]

        result = runner.invoke(app, ["init", "--output-path", str(versions_dir)])
        
        assert result.exit_code == 0
        generated_files = list(versions_dir.glob("*.py"))
        file_content = generated_files[0].read_text()
        
        # Le script doit s'être configuré sur l'ancien head détecté
        assert "down_revision = 'abc123xyz'" in file_content


def test_migrate_fails_without_alembic_ini(clean_env):
    """Vérifie que 'migrate' refuse de se lancer si alembic.ini est absent."""
    result = runner.invoke(app, ["migrate"])
    
    assert result.exit_code == 1
    assert "❌ Error: 'alembic.ini' missing" in result.stdout


@patch("alembic.command.upgrade")
def test_migrate_success(mock_upgrade, clean_env):
    """Vérifie le succès de 'migrate' quand alembic.ini est présent."""
    alembic_ini = clean_env / "alembic.ini"
    alembic_ini.write_text("[alembic]\nscript_location = alembic")

    result = runner.invoke(app, ["migrate"])
    
    assert result.exit_code == 0
    assert "✅ Database updated successfully." in result.stdout
    # On s'assure que l'API interne d'Alembic a bien été déclenchée vers le 'head'
    mock_upgrade.assert_called_once()


def test_doctor_command_outputs_diagnostics(clean_env):
    """Vérifie que la commande doctor s'exécute entièrement sans planter et affiche les rapports."""
    result = runner.invoke(app, ["doctor"])
    
    assert result.exit_code == 0
    assert "🔍 Running diagnostics..." in result.stdout
    assert "Optional dependencies:" in result.stdout
    assert "✅ Diagnostics complete" in result.stdout
