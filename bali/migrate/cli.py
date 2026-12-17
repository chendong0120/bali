"""
`db` commands
"""
import functools
from typing import Annotated, List, Optional

import typer
from alembic import command
from alembic.util import CommandError

from . import current_app

db_app = typer.Typer(help='Database migrations')

Directory = Annotated[Optional[str], typer.Option(
    '-d', '--directory',
    help='migration script directory (default is "migrations")',
)]
Message = Annotated[Optional[str], typer.Option(
    '-m', '--message', help='Revision message',
)]
Sql = Annotated[bool, typer.Option(
    '--sql',
    help="Don't emit SQL to database - dump to standard output instead",
)]
Head = Annotated[str, typer.Option(
    help='Specify head revision or <branchname>@head to base new revision on',
)]
Splice = Annotated[bool, typer.Option(
    '--splice',
    help='Allow a non-head revision as the "head" to splice onto',
)]
BranchLabel = Annotated[Optional[str], typer.Option(
    help='Specify a branch label to apply to the new revision',
)]
VersionPath = Annotated[Optional[str], typer.Option(
    help='Specify specific path from config for version file',
)]
RevId = Annotated[Optional[str], typer.Option(
    help='Specify a hardcoded revision id instead of generating one',
)]
XArg = Annotated[Optional[List[str]], typer.Option(
    '-x', '--x-arg',
    help='Additional arguments consumed by custom env.py scripts',
)]
Tag = Annotated[Optional[str], typer.Option(
    help='Arbitrary "tag" name - can be used by custom env.py scripts',
)]
Verbose = Annotated[bool, typer.Option(
    '-v', '--verbose', help='Use more verbose output',
)]
Revision = Annotated[str, typer.Argument()]


def get_config(directory, **kwargs):
    return current_app().extra['migrate'].get_config(directory, **kwargs)


def db_command(**options):
    """Register command, and exit with error message when Alembic failed"""
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            try:
                func(*args, **kwargs)
            except (CommandError, RuntimeError) as ex:
                typer.echo(f'Error: {ex}', err=True)
                raise typer.Exit(1)

        return db_app.command(**options)(wrapper)

    return decorator


@db_command()
def init(directory: Directory = None):
    """Create a new migration repository"""
    config = get_config(directory)
    command.init(
        config, config.get_main_option('script_location'), 'fastapi'
    )


@db_command()
def revision(
    directory: Directory = None,
    message: Message = None,
    autogenerate: Annotated[bool, typer.Option(
        '--autogenerate',
        help='Populate revision script with candidate migration operations, '
        'based on comparison of database to model',
    )] = False,
    sql: Sql = False,
    head: Head = 'head',
    splice: Splice = False,
    branch_label: BranchLabel = None,
    version_path: VersionPath = None,
    rev_id: RevId = None,
):
    """Create a new revision file"""
    command.revision(
        get_config(directory, autogenerate=autogenerate),
        message,
        autogenerate=autogenerate,
        sql=sql,
        head=head,
        splice=splice,
        branch_label=branch_label,
        version_path=version_path,
        rev_id=rev_id,
    )


@db_command()
def migrate(
    directory: Directory = None,
    message: Message = None,
    sql: Sql = False,
    head: Head = 'head',
    splice: Splice = False,
    branch_label: BranchLabel = None,
    version_path: VersionPath = None,
    rev_id: RevId = None,
    x_arg: XArg = None,
):
    """Autogenerate a new revision file (Alias for 'revision --autogenerate')
    """
    command.revision(
        get_config(directory, x_arg=x_arg, autogenerate=True),
        message,
        autogenerate=True,
        sql=sql,
        head=head,
        splice=splice,
        branch_label=branch_label,
        version_path=version_path,
        rev_id=rev_id,
    )


@db_command()
def edit(directory: Directory = None, revision: Revision = 'head'):
    """Edit a revision file"""
    command.edit(get_config(directory), revision)


@db_command()
def merge(
    revisions: Annotated[List[str], typer.Argument()],
    directory: Directory = None,
    message: Message = None,
    branch_label: BranchLabel = None,
    rev_id: RevId = None,
):
    """Merge two revisions together, creating a new revision file"""
    command.merge(
        get_config(directory),
        revisions,
        message=message,
        branch_label=branch_label,
        rev_id=rev_id,
    )


@db_command()
def upgrade(
    directory: Directory = None,
    sql: Sql = False,
    tag: Tag = None,
    x_arg: XArg = None,
    revision: Revision = 'head',
):
    """Upgrade to a later version"""
    command.upgrade(
        get_config(directory, x_arg=x_arg), revision, sql=sql, tag=tag
    )


# `ignore_unknown_options` makes relative revision like `-1` available
@db_command(context_settings={'ignore_unknown_options': True})
def downgrade(
    directory: Directory = None,
    sql: Sql = False,
    tag: Tag = None,
    x_arg: XArg = None,
    revision: Revision = '-1',
):
    """Revert to a previous version"""
    if sql and revision == '-1':
        revision = 'head:-1'
    command.downgrade(
        get_config(directory, x_arg=x_arg), revision, sql=sql, tag=tag
    )


@db_command()
def show(directory: Directory = None, revision: Revision = 'head'):
    """Show the revision denoted by the given symbol"""
    command.show(get_config(directory), revision)


@db_command()
def history(
    directory: Directory = None,
    rev_range: Annotated[Optional[str], typer.Option(
        '-r', '--rev-range',
        help='Specify a revision range; format is [start]:[end]',
    )] = None,
    verbose: Verbose = False,
    indicate_current: Annotated[bool, typer.Option(
        '-i', '--indicate-current', help='Indicate current version',
    )] = False,
):
    """List changeset scripts in chronological order"""
    command.history(
        get_config(directory),
        rev_range,
        verbose=verbose,
        indicate_current=indicate_current,
    )


@db_command()
def heads(
    directory: Directory = None,
    verbose: Verbose = False,
    resolve_dependencies: Annotated[bool, typer.Option(
        '--resolve-dependencies',
        help='Treat dependency versions as down revisions',
    )] = False,
):
    """Show current available heads in the script directory"""
    command.heads(
        get_config(directory),
        verbose=verbose,
        resolve_dependencies=resolve_dependencies,
    )


@db_command()
def branches(directory: Directory = None, verbose: Verbose = False):
    """Show current branch points"""
    command.branches(get_config(directory), verbose=verbose)


@db_command()
def current(directory: Directory = None, verbose: Verbose = False):
    """Display the current revision for each database"""
    command.current(get_config(directory), verbose=verbose)


@db_command()
def stamp(
    directory: Directory = None,
    sql: Sql = False,
    tag: Tag = None,
    revision: Revision = 'head',
):
    """'stamp' the revision table with the given revision; don't run any
    migrations"""
    command.stamp(get_config(directory), revision, sql=sql, tag=tag)
