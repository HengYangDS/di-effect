"""Package-owned CLI for the integration suite workflow.

Responsibility: expose the canonical integration-suite command without script wrappers.
Usage: invoke via ``di-effect repo integration suite``.
Boundary: CLI binding only; compose orchestration and tests stay in ``repo.integration.runtime.suite``.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from collections.abc import Sequence
from pathlib import Path

import di_effect_tooling.repo.integration.runtime.suite as integration_suite
from di_effect_tooling.cli.runtime_support.command import build_single_command_entrypoint
from di_effect_tooling.cli.runtime_support.command import run_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.contracts.env_file import env_file_option
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.evidence.location import evidence_dir_option
from di_effect_tooling.evidence.location import evidence_tag_option

# ============================================================================
# CLI
# ============================================================================

_PYTEST_ARGS_OPTION = typer.Option(
    integration_suite.DEFAULTS.pytest_args,
    '--pytest-args',
    help='Additional pytest args (repeatable).',
)

# ============================================================================
# Public API
# ============================================================================


def command(
    ctx: typer.Context,
    env_file: str | None = env_file_option(default=integration_suite.DEFAULTS.env_file),
    compose_file: str = typer.Option(
        integration_suite.DEFAULTS.compose_file,
        '--compose-file',
        help='Docker compose file path.',
    ),
    profile: str = typer.Option(
        integration_suite.DEFAULTS.profile,
        '--profile',
        help='Comma-separated compose profiles.',
    ),
    parallel_limit: str = typer.Option(
        integration_suite.DEFAULTS.parallel_limit,
        '--parallel-limit',
        help='Docker compose parallel limit.',
    ),
    no_docker: bool = typer.Option(
        integration_suite.DEFAULTS.no_docker,
        '--no-docker',
        help='Skip docker compose operations.',
    ),
    wait_timeout: int = typer.Option(
        integration_suite.DEFAULTS.wait_timeout,
        '--wait-timeout',
        help='Service readiness timeout in seconds.',
    ),
    pytest_args: list[str] | None = _PYTEST_ARGS_OPTION,
    evidence_dir: str | None = evidence_dir_option(
        default=integration_suite.DEFAULTS.evidence_dir,
        help_text='Evidence directory override.',
    ),
    evidence_tag: str | None = evidence_tag_option(
        default=integration_suite.DEFAULTS.evidence_tag,
        help_text='Evidence tag override.',
    ),
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the integration suite workflow."""
    return run_prepared_command(
        locals(),
        runner=integration_suite.run,
        script_path=_entrypoint_script_path(),
    )


# ============================================================================
# Module State
# ============================================================================

app, _run_command, _entrypoint_script_path = build_single_command_entrypoint(
    app_help='Run integration stack and connector tests.',
    command=command,
    default_script_path=Path(__file__),
)

# ============================================================================
# Main
# ============================================================================


def main(
    argv: Sequence[str] | None = None,
    *,
    entrypoint_path: Path | None = None,
) -> int:
    """CLI entrypoint."""
    os.environ.setdefault('PYTHONIOENCODING', 'utf-8')
    return _run_command(argv=argv, entrypoint_path=entrypoint_path)
