"""Package pyproject layout check CLI.

Responsibility: expose canonical package ``pyproject.toml`` layout validation as one package-owned
CLI surface.
Usage: invoke from policy orchestration or focused package CLI tests.
Boundary: CLI binding only; package layout normalization lives in packaging helpers.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Iterable
from typing import List

from di_effect_stdlib.io.text import read_text_optional
from di_effect_tooling.cli.metadata.package import PACKAGE_METADATA_ERROR_EXIT_CODE
from di_effect_tooling.cli.metadata.package import collect_package_records_or_raise
from di_effect_tooling.cli.metadata.package import resolve_package_records_or_raise
from di_effect_tooling.cli.reporting.checks.command_lifecycle import parsed_check_main
from di_effect_tooling.cli.reporting.checks.report import emit_check_error
from di_effect_tooling.cli.reporting.checks.result.issues import emit_issue_check_outcome
from di_effect_tooling.cli.runtime_support.parsing.arguments import compact_namespace_parser
from di_effect_tooling.packaging.pyproject_layout.normalization import load_ecosystem_order
from di_effect_tooling.packaging.pyproject_layout.normalization import render_pyproject
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from di_effect_tooling.repo.runtime.arguments.namespace import require_runtime_namespace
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

# ============================================================================
# Private Helpers
# ============================================================================


def _iter_targets(root: Path, selections: List[str]) -> Iterable[Path]:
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

    failures: List[str] = []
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
# Module State
# ============================================================================

main = parsed_check_main(
    CHECK_TITLE,
    usage=CHECK_USAGE,
    description='Check package pyproject.toml layout against the canonical formatter.',
    parse_args=compact_namespace_parser(
        append_value_options={'--package': 'package', '-p': 'package'},
        defaults={'package': ()},
    ),
    run_check=lambda args: _run_package_pyproject_layout_check(require_runtime_namespace(args)),
)
