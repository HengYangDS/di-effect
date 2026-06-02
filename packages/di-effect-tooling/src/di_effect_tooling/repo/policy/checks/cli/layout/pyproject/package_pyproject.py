"""Package pyproject layout check CLI.

Responsibility: expose canonical package ``pyproject.toml`` layout validation as one package-owned
CLI surface.
Usage: invoke from policy orchestration or focused package CLI tests.
Boundary: CLI binding only; package layout normalization lives in packaging helpers.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Iterable
from pathlib import Path
from typing import Annotated

from di_effect_stdlib.io.text import read_text_optional
from di_effect_tooling.cli.metadata.package import PACKAGE_METADATA_ERROR_EXIT_CODE
from di_effect_tooling.cli.metadata.package import collect_package_records_or_raise
from di_effect_tooling.cli.metadata.package import resolve_package_records_or_raise
from di_effect_tooling.cli.reporting.checks.report import emit_check_error
from di_effect_tooling.cli.reporting.checks.result.issues import emit_issue_check_outcome
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts_app_main
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import prepare_cyclopts_callback_args
from di_effect_tooling.packaging.pyproject_layout.normalization import load_ecosystem_order
from di_effect_tooling.packaging.pyproject_layout.normalization import render_pyproject
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from di_effect_tooling.repo.runtime.arguments.sequences import namespace_str_list
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

CHECK_TITLE = 'Pyproject.toml layout'
CHECK_HINT = 'run the SSOT pyproject formatter to restore canonical ordering and layout'
CHECK_USAGE = (
    build_command_plane_tool_text('repo.check.layout.package-pyproject')
    + ' [--package NAME_OR_DIR]...'
)
PUBLIC_COMMAND = build_command_plane_tool_text('repo.check.layout.package-pyproject')
_EXPLICIT_OPTIONS = {
    'package': ('--package', '-p'),
}

# ============================================================================
# CLI
# ============================================================================

app = cyclopts.App(
    name=PUBLIC_COMMAND,
    help='Check package pyproject.toml layout ordering against the canonical formatter.',
    help_formatter='plain',
    version_flags=[],
)


@app.default
def run(
    *,
    package: Annotated[
        list[str] | None,
        cyclopts.Parameter(
            name=('--package', '-p'),
            help='Package name or directory to check.',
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
    """Check package pyproject.toml layout against the canonical formatter."""
    args = prepare_cyclopts_callback_args(
        locals(),
        explicit_options=_EXPLICIT_OPTIONS,
    )
    return _run_package_pyproject_layout_check(args)


# ============================================================================
# Private Helpers
# ============================================================================


def _iter_targets(root: Path, selections: list[str]) -> Iterable[Path]:
    package_records = collect_package_records_or_raise(root=root)
    if not selections:
        return [package.pyproject_path for package in package_records]
    return [
        package.pyproject_path
        for package in resolve_package_records_or_raise(package_records, selections)
    ]


def _run_package_pyproject_layout_check(args: RuntimeNamespace) -> int:
    root = repo_root()
    try:
        targets = list(_iter_targets(root, namespace_str_list(args, 'package')))
        internal_order = load_ecosystem_order(root)
    except (TypeError, ValueError) as exc:
        emit_check_error(CHECK_TITLE, reason=str(exc))
        return PACKAGE_METADATA_ERROR_EXIT_CODE

    failures: list[str] = []
    try:
        for pyproject in targets:
            expected = render_pyproject(pyproject, internal_order)
            existing = read_text_optional(pyproject, encoding='utf-8')
            if existing != expected:
                failures.append(pyproject.relative_to(root).as_posix())
    except (TypeError, ValueError) as exc:
        emit_check_error(CHECK_TITLE, reason=str(exc))
        return PACKAGE_METADATA_ERROR_EXIT_CODE

    return emit_issue_check_outcome(
        CHECK_TITLE,
        rows=[('Packages', len(targets))],
        issues=failures,
        hint=CHECK_HINT,
        issue_title='Mismatched files',
        success_detail='all package pyproject files match the SSOT formatter',
    )


# ============================================================================
# Main
# ============================================================================

main = cyclopts_app_main(app)
