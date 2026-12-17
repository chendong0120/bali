import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).parent.parent

CONFIG = """
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    SQLALCHEMY_DATABASE_URI: str = 'sqlite:///test.sqlite'
    ENABLE_MIGRATE: bool = True

settings = Settings()
"""

MAIN = """
import sqlalchemy as sa
from bali import Bali, db

class Todo(db.BaseModel):
    __tablename__ = 'todo'
    id = sa.Column(sa.Integer, primary_key=True)
    text = sa.Column(sa.String(100))

app = Bali()

if __name__ == '__main__':
    app.start()
"""


@pytest.fixture
def run(tmp_path):
    (tmp_path / 'config.py').write_text(CONFIG)
    (tmp_path / 'main.py').write_text(MAIN)

    def _run(*args):
        return subprocess.run(
            [sys.executable, 'main.py', *args],
            cwd=tmp_path,
            env={**os.environ, 'PYTHONPATH': str(ROOT)},
            capture_output=True,
            text=True,
        )

    return _run


def test_migrate_commands(run, tmp_path):
    result = run('db', 'init')
    assert result.returncode == 0, result.stderr
    assert (tmp_path / 'migrations' / 'env.py').exists()

    result = run('db', 'migrate', '-m', 'create todo')
    assert result.returncode == 0, result.stderr
    versions = list((tmp_path / 'migrations' / 'versions').glob('*.py'))
    assert len(versions) == 1
    assert "create_table('todo'" in versions[0].read_text()

    assert run('db', 'upgrade').returncode == 0
    assert '(head)' in run('db', 'current').stdout

    result = run('db', 'downgrade', '-1')
    assert result.returncode == 0, result.stderr
    assert '(head)' not in run('db', 'current').stdout


def test_migrate_error(run):
    result = run('db', 'upgrade')
    assert result.returncode == 1
    assert 'Error' in result.stderr
