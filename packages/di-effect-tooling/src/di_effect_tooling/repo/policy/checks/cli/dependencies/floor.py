"""Dependency-floor CLI.

Responsibility: validate minimum-version coverage for tracked requirements files.
Usage: invoke via `di-effect repo check dependencies floor`.
Boundary: requirements scanning and report emission only; dependency parsing stays package-owned.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Iterable
from pathlib import Path
from typing import Annotated

from di_effect_stdlib.io.path_scan import iter_paths_by_root_glob
from di_effect_stdlib.io.paths import format_path
from di_effect_stdlib.io.text import read_lines
from di_effect_tooling.cli.reporting.checks.report import emit_check_skip
from di_effect_tooling.cli.reporting.checks.report import emit_structured_check_outcome
from di_effect_tooling.cli.reporting.presentation import section_payload
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts_app_main
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import prepare_cyclopts_callback_args
from di_effect_tooling.repo.package.inventory.dependencies import has_minimum_version
from di_effect_tooling.repo.package.inventory.dependencies import parse_dependency_requirement
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

CHECK_TITLE = 'Dependency floor'
PUBLIC_COMMAND = build_command_plane_tool_text('repo.check.dependencies.floor')
_EXPLICIT_OPTIONS: dict[str, tuple[str, ...]] = {}

# ============================================================================
# CLI
# ============================================================================

app = cyclopts.App(
    name=PUBLIC_COMMAND,
    help='Check dependency floor coverage for tracked requirements files.',
    help_formatter='plain',
    version_flags=[],
)


@app.default
def run(
    *,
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
    """Run the dependency floor check."""
    args = prepare_cyclopts_callback_args(
        locals(),
        explicit_options=_EXPLICIT_OPTIONS,
    )
    return _run_dependency_floor_scan(args)


# ============================================================================
# Private Helpers
# ============================================================================


def _iter_requirement_files(root: Path) -> list[Path]:
    files = iter_paths_by_root_glob(
        root,
        ['requirements*.txt'],
        include_dirs=False,
    )
    return [path for path in sorted(files) if not path.name.endswith('.lock')]


def _iter_requirements(path: Path) -> Iterable[str]:
    for line in read_lines(path, encoding='utf-8'):
        stripped = line.strip()
        if not stripped:
            continue
        if stripped.startswith('#'):
            continue
        if stripped.startswith(('-r', '--')):
            continue
        if stripped.startswith('-e '):
            continue
        yield stripped


def _failure_report_sections(
    *,
    files_scanned: int,
    invalid_requirements: list[str],
    missing_min_versions: list[str],
) -> list[dict]:
    sections = [
        section_payload(
            'Summary',
            rows=[
                ('Status', 'failed'),
                ('Requirement files', files_scanned),
                ('Invalid entries', len(invalid_requirements)),
                ('Missing floors', len(missing_min_versions)),
            ],
        )
    ]
    if invalid_requirements:
        sections.append(section_payload('Invalid entries', bullets=invalid_requirements))
    if missing_min_versions:
        sections.append(section_payload('Missing minimum versions', bullets=missing_min_versions))
    sections.append(
        section_payload(
            'Hint',
            bullets=[
                'add an explicit minimum version, exact pin, compatible release, or direct URL for each dependency entry'
            ],
        )
    )
    return sections


def _run_dependency_floor_scan(_args: object = None) -> int:
    root = repo_root()
    requirement_files = _iter_requirement_files(root)
    if not requirement_files:
        emit_check_skip(CHECK_TITLE, reason='no requirement files found')
        return 0

    missing_min_versions: list[str] = []
    invalid_requirements: list[str] = []

    for req_file in requirement_files:
        rel_path = format_path(req_file, root)
        for requirement in _iter_requirements(req_file):
            try:
                parsed = parse_dependency_requirement(requirement)
            except ValueError:
                invalid_requirements.append(f'{rel_path}: {requirement}')
                continue
            if not has_minimum_version(parsed):
                missing_min_versions.append(f'{rel_path}: {requirement}')

    if invalid_requirements:
        invalid_requirements = sorted(invalid_requirements)
    if missing_min_versions:
        missing_min_versions = sorted(missing_min_versions)

    failed = bool(invalid_requirements or missing_min_versions)
    return emit_structured_check_outcome(
        CHECK_TITLE,
        failed=failed,
        sections=(
            _failure_report_sections(
                files_scanned=len(requirement_files),
                invalid_requirements=invalid_requirements,
                missing_min_versions=missing_min_versions,
            )
            if failed
            else ()
        ),
        report_type='dependency_floor',
        success_detail=f'validated {len(requirement_files)} requirement file(s)',
    )


# ============================================================================
# Main
# ============================================================================

main = cyclopts_app_main(app)
