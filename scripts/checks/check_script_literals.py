"""Fail if hard-coded script literals appear in repo files."""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from typing import Iterable
from typing import List
from typing import Tuple

from di_effect_cli.output import emit_line
from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix
from di_effect_stdlib.io.text import read_text
from scripts._shared._bootstrap import bootstrap_script
from scripts._shared._script_utils import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

SCAN_SUFFIXES = (
    '.py',
    '.pyi',
    '.md',
    '.rst',
    '.toml',
    '.json',
    '.yml',
    '.yaml',
)

ALLOWED_PATHS = frozenset(
    {
        'packages/di-effect-db/src/di_effect_db/script_paths.py',
        'packages/di-effect-db/src/di_effect_db/sql_keys.py',
        'packages/di-effect-data/src/di_effect_data/metadata_keys.py',
        'packages/di-effect-data/src/di_effect_data/policy/registry.json',
        'packages/di-effect-data/src/di_effect_data/policy/registry.toml',
        'resources/registry/resources.json',
        'docs/ssot/guides/data-platform/90_APPENDIX.md',
        'packages/di-effect-stdlib/src/di_effect_stdlib/resources/resolver.py',
        'tests/unit/di_effect_data/test_metadata.py',
        'tests/unit/di_effect_stdlib/test_resources.py',
        'scripts/checks/check_script_literals.py',
    }
)

KEY_PATTERNS: Tuple[Tuple[str, re.Pattern], ...] = (
    ('sql.path', re.compile(r'\bsql\.path\b')),
    ('ddb.script.path', re.compile(r'\bddb\.script\.path\b')),
)

PATH_PATTERNS: Tuple[Tuple[str, re.Pattern], ...] = (
    (
        'sql script path',
        re.compile(r'(?<![A-Za-z0-9_])sql[\\/][^\s"\'`]+\.sql'),
    ),
    (
        'ddb script path',
        re.compile(r'(?<![A-Za-z0-9_])ddb[\\/][^\s"\'`]+\.dos'),
    ),
)

PATTERNS: Tuple[Tuple[str, re.Pattern], ...] = KEY_PATTERNS + PATH_PATTERNS

# ============================================================================
# Helpers
# ============================================================================


def _iter_scan_paths(root: Path) -> Iterable[Path]:
    return iter_repo_paths_by_suffix(root, suffixes=SCAN_SUFFIXES)


def _is_allowed(path: Path, root: Path) -> bool:
    try:
        rel = path.relative_to(root).as_posix()
    except ValueError:
        return False
    return rel in ALLOWED_PATHS


def _collect_path_issues(path: Path, root: Path) -> List[str]:
    try:
        rel = path.relative_to(root).as_posix()
    except ValueError:
        return []
    if rel in ALLOWED_PATHS:
        return []
    try:
        lines = read_text(path, encoding='utf-8-sig', errors='replace').splitlines()
    except OSError:
        return []
    issues: List[str] = []
    for idx, line in enumerate(lines, 1):
        for label, pattern in PATTERNS:
            if pattern.search(line):
                issues.append(f"{rel}:{idx} contains hard-coded '{label}'")
    return issues


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    root = repo_root()
    offenders: List[str] = []
    for path in _iter_scan_paths(root):
        if _is_allowed(path, root):
            continue
        offenders.extend(_collect_path_issues(path, root))

    if offenders:
        emit_line('Hard-coded script literals detected:')
        for item in offenders:
            emit_line(f'- {item}')
        emit_line('Use resource.uri (res://) and resource pack entries instead of literal paths.')
        return 1

    emit_line('Script literal check passed.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
