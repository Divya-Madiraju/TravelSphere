from pathlib import Path
from alembic.config import Config
from alembic.script import ScriptDirectory


def test_alembic_config_and_migrations_valid():
    ini_path = Path(__file__).resolve().parent.parent / "alembic.ini"
    assert ini_path.exists()
    cfg = Config(str(ini_path))
    script = ScriptDirectory.from_config(cfg)
    revs = list(script.walk_revisions())
    assert revs is not None
