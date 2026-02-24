"""Enforce require_callable usage in adapters/plugins."""

# ============================================================================
# Imports
# ============================================================================

import re
import sys
from pathlib import Path
from typing import Iterable
from typing import List
from typing import Tuple

from di_effect_cli.output import emit_line
from di_effect_stdlib.io.path_scan import iter_paths_by_glob
from di_effect_stdlib.io.text import read_text
from scripts._shared._bootstrap import bootstrap_script
from scripts._shared._script_utils import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

_TARGET_FILENAMES = (
    'adapters.py',
    'contracts.py',
    'plugins.py',
)
_CALLABLE_PATTERN = re.compile(r'\bcallable\s*\(')

# ============================================================================
# Helpers
# ============================================================================


def _iter_targets(root: Path) -> Iterable[Path]:
    packages = root / 'packages'
    if not packages.is_dir():
        return []
    targets: List[Path] = []
    for filename in _TARGET_FILENAMES:
        targets.extend(iter_paths_by_glob(packages, [filename]))
    return targets


def _scan_file(path: Path) -> List[Tuple[int, str]]:
    try:
        content = read_text(path, encoding='utf-8')
    except UnicodeDecodeError:
        content = read_text(path, encoding='utf-8', errors='ignore')
    hits: List[Tuple[int, str]] = []
    for idx, line in enumerate(content.splitlines(), start=1):
        if _CALLABLE_PATTERN.search(line):
            hits.append((idx, line.rstrip()))
    return hits


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    root = repo_root()
    violations: List[Tuple[Path, int, str]] = []
    for path in _iter_targets(root):
        for line_no, line in _scan_file(path):
            violations.append((path, line_no, line))
    if violations:
        emit_line('Require callable violations detected:', file=sys.stderr)
        for path, line_no, line in violations:
            rel = path.relative_to(root)
            emit_line(f'- {rel}:{line_no}: {line}', file=sys.stderr)
        emit_line(
            'Use di_effect_core.optional.core.require_callable for callability checks.',
            file=sys.stderr,
        )
        return 1
    emit_line('Require callable check passed.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
