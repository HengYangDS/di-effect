"""Temporal runtime administration command.

Responsibility: expose Temporal schema and namespace administration on the public command plane.
Usage: ``di-effect repo temporal admin create-namespace``.
Boundary: command binding only; concrete Temporal admin behavior lives in sibling runtime helpers.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional
from typing import Sequence

from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.contracts.surface import dry_run_option
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.repo.temporal_runtime.admin.commands import create_namespace_from_env
from di_effect_tooling.repo.temporal_runtime.admin.commands import setup_postgres_from_env

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Administer Temporal runtime schema and namespace.',
    add_completion=False,
)


@app.command(name='setup-postgres', help='Initialize and update Temporal PostgreSQL schemas.')
def setup_postgres(  # noqa: PLR0913 - public Typer command keeps explicit options
    ctx: typer.Context,
    plugin: str = typer.Option('', '--plugin', help='Temporal SQL plugin override.'),
    endpoint: str = typer.Option('', '--endpoint', help='PostgreSQL endpoint host.'),
    port: str = typer.Option('', '--port', help='PostgreSQL port.'),
    user: str = typer.Option('', '--user', help='PostgreSQL user.'),
    password: str = typer.Option('', '--password', help='PostgreSQL password.'),
    database: str = typer.Option('', '--database', help='Temporal persistence database.'),
    visibility_db: str = typer.Option('', '--visibility-db', help='Temporal visibility database.'),
    schema_root: str = typer.Option('', '--schema-root', help='Temporal PostgreSQL schema root.'),
    timeout_seconds: int = typer.Option(120, '--timeout-seconds', min=1),
    dry_run: bool = dry_run_option(help_text='Print intended work without executing.'),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Initialize and update Temporal PostgreSQL schemas."""
    return run_local_prepared_command(
        locals(),
        runner=setup_postgres_from_env,
    )


@app.command(name='create-namespace', help='Create the governed Temporal namespace when missing.')
def create_namespace(  # noqa: PLR0913 - public Typer command keeps explicit options
    ctx: typer.Context,
    address: str = typer.Option('', '--address', help='Temporal frontend address.'),
    namespace: str = typer.Option('', '--namespace', help='Temporal namespace.'),
    retention: str = typer.Option('', '--retention', help='Namespace retention duration.'),
    description: str = typer.Option('', '--description', help='Namespace description.'),
    owner_email: str = typer.Option('', '--owner-email', help='Namespace owner email.'),
    data: str = typer.Option('', '--data', help='Namespace key:value metadata.'),
    allow_noncanonical_namespace: bool = typer.Option(
        False,
        '--allow-noncanonical-namespace',
        help='Allow a namespace other than the repository canonical namespace.',
    ),
    timeout_seconds: int = typer.Option(30, '--timeout-seconds', min=1),
    dry_run: bool = dry_run_option(help_text='Print intended work without executing.'),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Create the governed Temporal namespace when missing."""
    return run_local_prepared_command(
        locals(),
        runner=create_namespace_from_env,
    )


# ============================================================================
# Main
# ============================================================================


def main(argv: Optional[Sequence[str]] = None) -> int:
    """Run the Temporal administration CLI."""
    return typer_app_main(app)(argv)


# ============================================================================
# Entrypoint
# ============================================================================

if __name__ == '__main__':
    raise SystemExit(main())
