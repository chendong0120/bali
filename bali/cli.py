import typer
from environs import Env

typer_app = typer.Typer()

env = Env()
env.read_env()  # read .env file, if it exists


def callback():
    """
    Bali App entry 4.0 style
    """


def entry(application):
    """Bali application CLI entry
    """

    # When migrate enabled, cli group will changed
    # in <4.0, ENABLE_MIGRATE default is `False`
    # in >=4.0, ENABLE_MIGRATE default is `True`
    #
    # migrate disabled: cli used as same as bali < 4.0
    #   eg: python main.py --http
    # migrate enabled: cli used as same as bali >= 4.0
    #   eg: bali run http
    try:
        from config import settings
        enable_migrate = settings.ENABLE_MIGRATE
    except:
        enable_migrate = env.bool("ENABLE_MIGRATE", False)  # FIXME: Temporary solution.

    if enable_migrate:
        typer_app.command(name='run')(application.launch)
        typer_app.callback()(callback)

        from .migrate.cli import db_app
        typer_app.add_typer(db_app, name='db')
        typer_app()
    else:
        typer_app.command()(application.launch)
        typer_app()
