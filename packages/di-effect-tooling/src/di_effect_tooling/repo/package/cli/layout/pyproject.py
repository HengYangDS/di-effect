"""Package pyproject layout CLI.

Responsibility: generate or verify canonical package `pyproject.toml` layout ordering.
Usage: invoke from package CLI surfaces or package metadata governance automation.
Boundary: CLI binding only; layout normalization lives in packaging helpers.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from typing import Iterable
from typing import List
from typing import Optional

from di_effect_tooling.cli.metadata.package import collect_package_records_or_raise
from di_effect_tooling.cli.metadata.package import resolve_package_records_or_raise
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.contracts.surface import check_option
from di_effect_tooling.cli.runtime_support.entrypoint import CLIError
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.packaging.pyproject_layout.normalization import load_ecosystem_order
from di_effect_tooling.packaging.pyproject_layout.normalization import render_pyproject
from di_effect_tooling.repo.runtime.artifacts.sync import ArtifactCheckReport
from di_effect_tooling.repo.runtime.artifacts.sync import run_artifact_sync
from di_effect_tooling.repo.runtime.artifacts.sync import text_artifact_projection
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.runtime.shape import string_sequence

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Generate canonical pyproject.toml layout for packages.',
    add_completion=False,
)

PACKAGE_OPTION = typer.Option(
    None,
    '--package',
    '-p',
    help='Package name or directory (repeatable). Defaults to all packages.',
)

CHECK_OPTION = check_option(help_text='Check whether layouts are up to date.')


@app.command()
def run(
    ctx: typer.Context,
    package: Optional[List[str]] = PACKAGE_OPTION,
    check: bool = CHECK_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the pyproject-layout generate/check workflow."""
    return run_local_prepared_command(
        locals(),
        runner=_run,
        overrides={'package': package or []},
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


def _run(args: object) -> int:
    root = repo_root()
    internal_order = load_ecosystem_order(root)
    selections = string_sequence(getattr(args, 'package', []))
    check = bool(getattr(args, 'check', False))

    try:
        projections = [
            text_artifact_projection(root, pyproject, render_pyproject(pyproject, internal_order))
            for pyproject in _iter_targets(root, selections)
        ]
    except (TypeError, ValueError) as exc:
        raise CLIError(str(exc), exit_code=2) from exc

    return run_artifact_sync(
        projections,
        check=check,
        report=ArtifactCheckReport(
            success_message='All pyproject layouts are up to date.',
            failure_file=sys.stderr,
        ),
        write_message='Wrote {path}',
    )


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
