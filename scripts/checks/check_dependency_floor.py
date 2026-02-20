"""Check dependency floor coverage for requirements files."""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from typing import Iterable
from typing import List

from scripts._shared._bootstrap import configure_pycache_prefix
from scripts._shared._script_utils import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))
configure_pycache_prefix(SCRIPT_ROOT)


try:
    from packaging.requirements import InvalidRequirement
    from packaging.requirements import Requirement
except ImportError as exc:  # pragma: no cover - optional in minimal envs
    raise SystemExit('packaging is required to validate dependency specifiers') from exc


MIN_VERSION_OPERATORS = {'>=', '>', '==', '~=', '==='}

# ============================================================================
# Helpers
# ============================================================================


def iter_requirement_files(root: Path) -> List[Path]:
    files: List[Path] = []
    for path in sorted(root.glob('requirements*.txt')):
        if path.name.endswith('.lock'):
            continue
        files.append(path)
    return files


def iter_requirements(path: Path) -> Iterable[str]:
    for line in path.read_text(encoding='utf-8-sig').splitlines():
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


def has_min_version(requirement: Requirement) -> bool:
    if requirement.url:
        return True
    if not requirement.specifier:
        return False
    return any(spec.operator in MIN_VERSION_OPERATORS for spec in requirement.specifier)


def main() -> int:
    root = repo_root()
    missing_min_versions: List[str] = []
    invalid_requirements: List[str] = []

    for req_file in iter_requirement_files(root):
        for requirement in iter_requirements(req_file):
            try:
                parsed = Requirement(requirement)
            except InvalidRequirement:
                invalid_requirements.append('{0}: {1}'.format(req_file.name, requirement))
                continue
            if not has_min_version(parsed):
                missing_min_versions.append('{0}: {1}'.format(req_file.name, requirement))

    if invalid_requirements:
        print('Invalid dependency entries detected:')
        for entry in sorted(invalid_requirements):
            print('- {0}'.format(entry))
        print('')

    if missing_min_versions:
        print('Dependencies missing minimum versions:')
        for entry in sorted(missing_min_versions):
            print('- {0}'.format(entry))
        print('')

    if invalid_requirements or missing_min_versions:
        return 1

    print('Dependency floor check passed.')
    return 0


# ============================================================================
# Main
# ============================================================================

if __name__ == '__main__':
    raise SystemExit(main())
