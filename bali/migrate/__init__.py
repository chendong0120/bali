"""
Database migrations, powered by Alembic

It replaced the unmaintained `fastapi-migrate`, which is incompatible with
click>=8. Commands and options are kept the same.
"""
import argparse
import os
from pathlib import Path

from alembic.config import Config as AlembicConfig

__all__ = ['Migrate', 'current_app']

_current_app = None


def current_app():
    """The application bound to migrations, it's used by `env.py`"""
    if _current_app is None:
        raise RuntimeError(
            'No application bound, check if `Migrate(app)` has been executed'
        )
    return _current_app


class Config(AlembicConfig):
    def get_template_directory(self):
        return str(Path(__file__).parent / 'templates')


class Migrate:
    def __init__(
        self, app, model, db_uri: str, directory: str = 'migrations', **kwargs
    ):
        """
        :param app: Bali / FastAPI application
        :param model: declarative base model
        :param db_uri: database URI
        :param directory: migration scripts directory
        :param kwargs: extra arguments of Alembic's `context.configure`
        """
        self.model = model
        self.db_uri = db_uri
        self.directory = directory
        self.configure_args = kwargs

        if not hasattr(app, 'extra'):
            app.extra = {}
        app.extra['migrate'] = self
        global _current_app
        _current_app = app

    @property
    def metadata(self):
        return self.model.metadata

    def get_config(self, directory=None, x_arg=None, autogenerate=False):
        directory = directory or self.directory
        config = Config(os.path.join(directory, 'alembic.ini'))
        config.set_main_option('script_location', directory)
        config.cmd_opts = argparse.Namespace(
            autogenerate=autogenerate, x=list(x_arg) if x_arg else None
        )
        return config
