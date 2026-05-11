"""Package-owned CLI for advisory quality audits.

Responsibility: expose the canonical advisory-quality command without script wrappers.
Usage: invoke via ``di-effect repo check quality advisory``.
Boundary: CLI binding only; advisory audit planning stays in ``repo.ci.quality.advisory``.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Optional
from typing import Sequence

import di_effect_tooling.repo.ci.quality.advisory as advisory_runtime
from di_effect_tooling.cli.runtime_support.command import build_single_command_entrypoint
from di_effect_tooling.cli.runtime_support.command import run_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.entrypoint import typer

# ============================================================================
# Public API
# ============================================================================


def command(
    ctx: typer.Context,
    warn_only: Optional[bool] = typer.Option(
        None,
        '--warn-only/--strict-fail',
        help='Report advisory findings without failing.',
    ),
    diff_coverage_json: Optional[str] = typer.Option(
        None,
        '--diff-coverage-json',
        help='Coverage JSON path for diff coverage advisory audit.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run advisory-quality audits."""
    _defaults = advisory_runtime.get_defaults()
    warn_only = _defaults.warn_only if warn_only is None else warn_only
    diff_coverage_json = (
        _defaults.diff_coverage_json if diff_coverage_json is None else diff_coverage_json
    )
    return run_prepared_command(
        locals(),
        runner=advisory_runtime.run,
        script_path=_entrypoint_script_path(),
        exclude=('_defaults',),
    )


# ============================================================================
# Module State
# ============================================================================

app, _run_command, _entrypoint_script_path = build_single_command_entrypoint(
    app_help='Run advisory quality audits.',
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
