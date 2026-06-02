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
from typing import Annotated

from di_effect_tooling.cli.reporting.checks.report import emit_check_skip
from di_effect_tooling.cli.reporting.checks.report import emit_check_success
from di_effect_tooling.cli.reporting.checks.report import emit_structured_check_report
from di_effect_tooling.cli.runtime_support.binding import resolve_runtime_path
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts_app_main
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import prepare_cyclopts_callback_args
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
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

PUBLIC_COMMAND = build_command_plane_tool_text('repo.check.portability.imports')
_EXPLICIT_OPTIONS = {
    'targets_file': ('--targets-file',),
}

# ============================================================================
# CLI
# ============================================================================

app = cyclopts.App(
    name=PUBLIC_COMMAND,
    help='Validate tracked portability-import rules.',
    help_formatter='plain',
    version_flags=[],
)


@app.default
def run_command(
    paths: Annotated[
        tuple[Path, ...],
        cyclopts.Parameter(
            name='*',
            help='Optional files or directories to scan instead of the default repo scope.',
            show_default=False,
        ),
    ] = (),
    *,
    targets_file: Annotated[
        Path | None,
        cyclopts.Parameter(
            name='--targets-file',
            help='File containing newline-delimited target paths.',
            show_default=False,
        ),
    ] = None,
    config_path: Annotated[
        str | None,
        cyclopts.Parameter(
            name='--config',
            help='Config file path (prefer TOML; JSON only for tool-native machine mappings).',
            show_default=False,
        ),
    ] = None,
    config_section: Annotated[
        str | None,
        cyclopts.Parameter(
            name='--config-section',
            help='Config section path (TOML tables; JSON key path only for compatibility).',
            show_default=False,
        ),
    ] = None,
    log_json: Annotated[
        bool,
        cyclopts.Parameter(
            name='--log-json',
            negative=False,
            help='Emit JSON logs.',
            show_default=False,
        ),
    ] = False,
) -> int:
    """Run the portability import policy check."""
    raw_paths = tuple(paths)
    args = prepare_cyclopts_callback_args(locals(), explicit_options=_EXPLICIT_OPTIONS)
    if raw_paths:
        args.paths = raw_paths
    return run(apply_scoped_target_paths(args))


# ============================================================================
# Public API
# ============================================================================


def run(args: object) -> int:
    """Run the portability import policy check from a prepared namespace."""
    return _run_portability_import_check(args)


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

main = cyclopts_app_main(app)
