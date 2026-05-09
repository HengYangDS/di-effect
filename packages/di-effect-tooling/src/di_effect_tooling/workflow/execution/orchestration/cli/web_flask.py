"""Package-owned CLI for the WSGI web-flask orchestration runtime.

Responsibility: expose ``di-effect repo workflow wsgi-service`` without script wrappers.
Usage: invoke the command plane or run this module directly for local smoke checks.
Boundary: CLI binding only; runtime behavior lives in ``orchestration.web_flask``.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Optional
from typing import Sequence

import di_effect_tooling.workflow.execution.orchestration.web_flask as web_flask
from di_effect_tooling.cli.runtime_support.command import build_single_command_entrypoint
from di_effect_tooling.cli.runtime_support.command import run_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.evidence.location import evidence_dir_option
from di_effect_tooling.evidence.location import evidence_tag_option

# ============================================================================
# Public API
# ============================================================================


def command(
    ctx: typer.Context,
    host: str = typer.Option(web_flask.DEFAULTS.host, '--host', help='Bind host.'),
    port: int = typer.Option(web_flask.DEFAULTS.port, '--port', help='Bind port.'),
    smoke_test: bool = typer.Option(False, '--smoke-test', help='Run smoke test and exit.'),
    timeout: float = typer.Option(web_flask.DEFAULTS.timeout, '--timeout', help='Smoke timeout.'),
    evidence_dir: Optional[str] = evidence_dir_option(help_text='Evidence directory.'),
    evidence_tag: Optional[str] = evidence_tag_option(help_text='Evidence tag.'),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run or smoke-test the WSGI service."""
    return run_prepared_command(
        locals(),
        runner=web_flask.run,
        script_path=_entrypoint_script_path(),
    )


# ============================================================================
# Module State
# ============================================================================

app, _run_command, _entrypoint_script_path = build_single_command_entrypoint(
    app_help='Run or smoke-test the WSGI example service.',
    command=command,
    default_script_path=Path(__file__),
)

# ============================================================================
# Main
# ============================================================================


def main(
    argv: Optional[Sequence[str]] = None,
    *,
    entrypoint_path: Optional[Path] = None,
) -> int:
    """CLI entrypoint."""
    return _run_command(argv=argv, entrypoint_path=entrypoint_path)
