"""Dependency-floor CLI.

Responsibility: validate minimum-version coverage for tracked requirements files.
Usage: invoke via `di-effect repo check dependencies floor`.
Boundary: requirements scanning and report emission only; dependency parsing stays package-owned.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Iterable
from typing import List
from typing import Optional
from typing import Sequence

from di_effect_stdlib.io.path_scan import iter_paths_by_root_glob
from di_effect_stdlib.io.paths import format_path
from di_effect_stdlib.io.text import read_lines
from di_effect_tooling.cli.reporting.checks.report import emit_check_skip
from di_effect_tooling.cli.reporting.checks.report import emit_structured_check_outcome
from di_effect_tooling.cli.reporting.presentation import section_payload
from di_effect_tooling.cli.runtime_support.command import build_prepared_command_entrypoint
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

try:
    from packaging.requirements import InvalidRequirement
    from packaging.requirements import Requirement
except ImportError as exc:  # pragma: no cover - optional in minimal envs
    raise SystemExit('packaging is required to validate dependency specifiers') from exc
MIN_VERSION_OPERATORS = {'>=', '>', '==', '~=', '==='}
app, run, _run_app = build_prepared_command_entrypoint(
    app_help='Check dependency floor coverage for tracked requirements files.',
    runner_attr='_run_dependency_floor_scan',
    namespace=globals(),
)

# ============================================================================
# Private Helpers
# ============================================================================


def _iter_requirement_files(root: Path) -> List[Path]:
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


def _has_min_version(requirement: Requirement) -> bool:
    if requirement.url:
        return True
    if not requirement.specifier:
        return False
    return any(spec.operator in MIN_VERSION_OPERATORS for spec in requirement.specifier)


def _failure_report_sections(
    *,
    files_scanned: int,
    invalid_requirements: List[str],
    missing_min_versions: List[str],
) -> List[dict]:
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
        emit_check_skip('Dependency floor', reason='no requirement files found')
        return 0

    missing_min_versions: List[str] = []
    invalid_requirements: List[str] = []

    for req_file in requirement_files:
        rel_path = format_path(req_file, root)
        for requirement in _iter_requirements(req_file):
            try:
                parsed = Requirement(requirement)
            except InvalidRequirement:
                invalid_requirements.append(f'{rel_path}: {requirement}')
                continue
            if not _has_min_version(parsed):
                missing_min_versions.append(f'{rel_path}: {requirement}')

    if invalid_requirements:
        invalid_requirements = sorted(invalid_requirements)
    if missing_min_versions:
        missing_min_versions = sorted(missing_min_versions)

    failed = bool(invalid_requirements or missing_min_versions)
    return emit_structured_check_outcome(
        'Dependency floor',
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


def main(argv: Optional[Sequence[str]] = None) -> int:
    """CLI entrypoint."""
    return _run_app(argv)
