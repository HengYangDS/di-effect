"""Check dependency floor coverage for requirements files."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Iterable
from typing import List

from scripts._shared._bootstrap import bootstrap_script
from scripts._shared._logging import emit_line
from scripts._shared._script_utils import repo_root
from scripts._shared._text_io import read_text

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
    files: List[Path] = []
    for path in sorted(root.glob('requirements*.txt')):
        if path.name.endswith('.lock'):
            continue
        files.append(path)
    return files


def _iter_requirements(path: Path) -> Iterable[str]:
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
    if requirement.url:
        return True
    if not requirement.specifier:
        return False
    return any(spec.operator in MIN_VERSION_OPERATORS for spec in requirement.specifier)


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    root = repo_root()
    missing_min_versions: List[str] = []
    invalid_requirements: List[str] = []

    for req_file in _iter_requirement_files(root):
        for requirement in _iter_requirements(req_file):
            try:
                parsed = Requirement(requirement)
            except InvalidRequirement:
                invalid_requirements.append('{0}: {1}'.format(req_file.name, requirement))
                continue
            if not _has_min_version(parsed):
                missing_min_versions.append('{0}: {1}'.format(req_file.name, requirement))

    if invalid_requirements:
        emit_line('Invalid dependency entries detected:')
        for entry in sorted(invalid_requirements):
            emit_line('- {0}'.format(entry))
        emit_line('')

    if missing_min_versions:
        emit_line('Dependencies missing minimum versions:')
        for entry in sorted(missing_min_versions):
            emit_line('- {0}'.format(entry))
        emit_line('')

    if invalid_requirements or missing_min_versions:
        return 1

    emit_line('Dependency floor check passed.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
