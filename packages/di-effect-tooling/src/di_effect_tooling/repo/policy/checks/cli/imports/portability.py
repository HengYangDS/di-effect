"""Validate tracked portability-import rules.

Responsibility: expose portability-import validation as one package-owned CLI surface.
Usage: invoke via ``di-effect repo check portability imports`` or focused package CLI tests.
Boundary: CLI option binding and report emission only;
scan and cache logic lives in repo.python_portability.imports.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Optional

from di_effect_tooling.cli.reporting.checks.report import emit_check_skip
from di_effect_tooling.cli.reporting.checks.report import emit_check_success
from di_effect_tooling.cli.reporting.checks.report import emit_structured_check_report
from di_effect_tooling.cli.runtime_support.binding import resolve_runtime_path
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.contracts.targets import TARGETS_FILE_OPTION
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.repo.python.target_files import apply_scoped_target_paths
from di_effect_tooling.repo.python_portability.imports.report import CHECK_TITLE
from di_effect_tooling.repo.python_portability.imports.report import build_failure_report_sections
from di_effect_tooling.repo.python_portability.imports.runtime import (
    collect_portability_import_check_result,
)
from di_effect_tooling.repo.python_portability.imports.runtime import (
    persist_portability_import_check_result,
)
from di_effect_tooling.repo.runtime.arguments.namespace import require_runtime_namespace
from di_effect_tooling.repo.runtime.arguments.sequences import namespace_path_list
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# CLI
# ============================================================================

PATHS_ARGUMENT = typer.Argument(
    None,
    help='Optional files or directories to scan instead of the default repo scope.',
)

app = typer.Typer(help='Reject disallowed di_effect_compat import paths.', add_completion=False)


@app.command()
def run(
    ctx: typer.Context,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
    targets_file: Optional[Path] = TARGETS_FILE_OPTION,
    paths: Optional[List[Path]] = PATHS_ARGUMENT,
) -> int:
    """Run the portability import policy check."""
    return run_local_prepared_command(
        locals(),
        post_prepare=apply_scoped_target_paths,
        runner=_run_portability_import_check,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _run_portability_import_check(args: object) -> int:
    cli_args = require_runtime_namespace(args)
    root = repo_root()
    result = collect_portability_import_check_result(
        root,
        namespace_path_list(cli_args, 'paths') or None,
        script_path=_entrypoint_script_path(),
    )
    if result.cache_hit:
        emit_check_skip(CHECK_TITLE, reason='cache hit')
        return 0
    if (
        result.violations
        or result.disallowed_portability_module_paths
        or result.dependency_violations
    ):
        emit_structured_check_report(
            CHECK_TITLE,
            build_failure_report_sections(
                root,
                violations=result.violations,
                disallowed_portability_module_paths=result.disallowed_portability_module_paths,
                dependency_violations=result.dependency_violations,
            ),
            level='error',
            report_type='portability_imports',
        )
        return 1
    persist_portability_import_check_result(result)
    emit_check_success(CHECK_TITLE)
    return 0


def _entrypoint_script_path() -> Path:
    return resolve_runtime_path(path=None, namespace=globals(), role='script_path')


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
