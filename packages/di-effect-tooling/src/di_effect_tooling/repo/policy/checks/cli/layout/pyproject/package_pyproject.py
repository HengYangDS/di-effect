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
from typing import Optional

from di_effect_stdlib.io.text import read_text_optional
from di_effect_tooling.cli.metadata.package import PACKAGE_METADATA_ERROR_EXIT_CODE
from di_effect_tooling.cli.metadata.package import collect_package_records_or_raise
from di_effect_tooling.cli.metadata.package import resolve_package_records_or_raise
from di_effect_tooling.cli.reporting.checks.report import emit_check_error
from di_effect_tooling.cli.reporting.checks.result.issues import emit_issue_check_outcome
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.packaging.pyproject_layout.normalization import load_ecosystem_order
from di_effect_tooling.packaging.pyproject_layout.normalization import render_pyproject
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from di_effect_tooling.repo.runtime.arguments.sequences import namespace_str_list
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

CHECK_TITLE = 'Pyproject.toml layout'
CHECK_HINT = 'run the SSOT pyproject formatter to restore canonical ordering and layout'

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Check package pyproject.toml layout against the canonical formatter.',
    add_completion=False,
)

PACKAGE_OPTION = typer.Option(
    None,
    '--package',
    '-p',
    help='Package name or directory (repeatable). Defaults to all packages.',
)


@app.command()
def run(
    ctx: typer.Context,
    package: Optional[List[str]] = PACKAGE_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Check package pyproject.toml layout against the canonical formatter."""
    package = package or []
    return run_local_prepared_command(locals(), runner=_run_package_pyproject_layout_check)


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
# Main
# ============================================================================

main = typer_app_main(app)
