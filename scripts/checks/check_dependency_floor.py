"""Check dependency floor coverage for requirements files."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Iterable
from typing import List

from di_effect_stdlib.io.path_scan import iter_paths_by_root_glob
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.check_reporting import emit_check_skip
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.cli.output import emit_report
from di_effect_tooling.cli.presentation import render_report_payload
from di_effect_tooling.cli.presentation import section_payload
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))


try:
    from packaging.requirements import InvalidRequirement
    from packaging.requirements import Requirement
except ImportError as exc:  # pragma: no cover - optional in minimal envs
    raise SystemExit('packaging is required to validate dependency specifiers') from exc


MIN_VERSION_OPERATORS = {'>=', '>', '==', '~=', '==='}

# ============================================================================
# Helpers
# ============================================================================


def _iter_requirement_files(root: Path) -> List[Path]:
    """Collect requirement files under the repo root."""
    files = iter_paths_by_root_glob(
        root,
        ['requirements*.txt'],
        include_dirs=False,
    )
    return [path for path in sorted(files) if not path.name.endswith('.lock')]


def _iter_requirements(path: Path) -> Iterable[str]:
    """Yield requirement specifiers from a file."""
    for line in read_text(path, encoding='utf-8-sig').splitlines():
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
    """Return True when a minimum version specifier is present."""
    if requirement.url:
        return True
    if not requirement.specifier:
        return False
    return any(spec.operator in MIN_VERSION_OPERATORS for spec in requirement.specifier)


def _render_repo_relative_path(root: Path, path: Path) -> str:
    """Render one repo-relative POSIX path when possible."""
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return path.as_posix()


def _render_failure_report(
    *,
    files_scanned: int,
    invalid_requirements: List[str],
    missing_min_versions: List[str],
) -> str:
    """Render one structured dependency floor report."""
    return render_report_payload(
        'Dependency floor',
        _failure_report_sections(
            files_scanned=files_scanned,
            invalid_requirements=invalid_requirements,
            missing_min_versions=missing_min_versions,
        ),
    )


def _failure_report_sections(
    *,
    files_scanned: int,
    invalid_requirements: List[str],
    missing_min_versions: List[str],
) -> List[dict]:
    """Return structured dependency-floor failure-report sections."""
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


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Run the dependency floor coverage check."""
    root = repo_root()
    requirement_files = _iter_requirement_files(root)
    if not requirement_files:
        emit_check_skip('Dependency floor', reason='no requirement files found')
        return 0

    missing_min_versions: List[str] = []
    invalid_requirements: List[str] = []

    for req_file in requirement_files:
        rel_path = _render_repo_relative_path(root, req_file)
        for requirement in _iter_requirements(req_file):
            try:
                parsed = Requirement(requirement)
            except InvalidRequirement:
                invalid_requirements.append('{0}: {1}'.format(rel_path, requirement))
                continue
            if not _has_min_version(parsed):
                missing_min_versions.append('{0}: {1}'.format(rel_path, requirement))

    if invalid_requirements:
        invalid_requirements = sorted(invalid_requirements)
    if missing_min_versions:
        missing_min_versions = sorted(missing_min_versions)

    if invalid_requirements or missing_min_versions:
        report_sections = _failure_report_sections(
            files_scanned=len(requirement_files),
            invalid_requirements=invalid_requirements,
            missing_min_versions=missing_min_versions,
        )
        emit_report(
            render_report_payload('Dependency floor', report_sections),
            level='error',
            report_type='dependency_floor',
            report_title='Dependency floor',
            report_sections=report_sections,
        )
        return 1

    emit_check_success(
        'Dependency floor',
        detail='validated {0} requirement file(s)'.format(len(requirement_files)),
    )
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
