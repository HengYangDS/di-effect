"""Fail if hard-coded script literals appear in repo files."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Iterable
from typing import List

from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.repo.script_literals_policy import SCRIPT_LITERALS_ALLOWED_PATHS
from di_effect_tooling.repo.script_literals_policy import SCRIPT_LITERALS_KEY_PATTERNS
from di_effect_tooling.repo.script_literals_policy import SCRIPT_LITERALS_PATH_PATTERNS
from di_effect_tooling.repo.script_literals_policy import SCRIPT_LITERALS_SCAN_SUFFIXES

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

SCAN_SUFFIXES = SCRIPT_LITERALS_SCAN_SUFFIXES
ALLOWED_PATHS = frozenset(SCRIPT_LITERALS_ALLOWED_PATHS)
PATTERNS = SCRIPT_LITERALS_KEY_PATTERNS + SCRIPT_LITERALS_PATH_PATTERNS

# ============================================================================
# Helpers
# ============================================================================


def _iter_scan_paths(root: Path) -> Iterable[Path]:
    """Iterate scan paths."""
    return iter_repo_paths_by_suffix(root, suffixes=SCAN_SUFFIXES)


def _is_allowed(path: Path, root: Path) -> bool:
    """Return whether allowed."""
    try:
        rel = path.relative_to(root).as_posix()
    except ValueError:
        return False
    return rel in ALLOWED_PATHS


def _collect_path_issues(path: Path, root: Path) -> List[str]:
    """Collect path issues."""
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
    """CLI entrypoint."""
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
