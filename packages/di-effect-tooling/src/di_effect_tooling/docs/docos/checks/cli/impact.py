"""DocOS impact-check CLI binding."""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional

from di_effect_compat.typing.dynamic import DynamicValue
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.docs.docos.checks.impact import check_doc_impact
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.runtime.shape import mapping_or_empty
from di_effect_tooling.runtime.shape import string_sequence

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Check DocOS impacted documents.', add_completion=False)


@app.command(name='run', help='Check DocOS impacted documents.')
def command(
    ctx: typer.Context,
    changes_dir: str = typer.Option('openspec/changes', '--changes-dir'),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Dispatch impact checking through the local command runtime."""
    return run_local_prepared_command(
        locals(),
        runner=run,
    )


# ============================================================================
# Public API
# ============================================================================


def run(args: DynamicValue) -> int:
    """Run impacted-document validation."""
    summary = check_doc_impact(root=repo_root(), changes_dir=args.changes_dir)
    summary_map = mapping_or_empty(summary)
    violations = string_sequence(summary_map.get('violations'))
    for violation in violations:
        emit_line(str(violation))
    return 1 if violations else 0


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
