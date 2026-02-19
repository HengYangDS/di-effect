"""Reject legacy di_effect_compat import paths."""

# ============================================================================
# Imports
# ============================================================================

import re
import sys
from pathlib import Path
from typing import Iterable
from typing import List
from typing import Tuple

from scripts._shared._bootstrap import configure_pycache_prefix
from scripts._shared._script_utils import package_src_paths
from scripts._shared._script_utils import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))
configure_pycache_prefix(SCRIPT_ROOT)

DISALLOWED_MODULES = {
    'patches',
}

LEGACY_DOT_PATTERN = re.compile(r'di_effect_compat\.(%s)\b' % '|'.join(sorted(DISALLOWED_MODULES)))
IMPORT_LINE_PATTERN = re.compile(r'^\s*from\s+di_effect_compat\s+import\s+(.+)$')

DISALLOWED_BACKPORTS = {
    'async_generator',
    'backports',
    'backports.cached_property',
    'backports.zoneinfo',
    'graphlib_backport',
    'importlib_metadata',
    'importlib_resources',
    'singledispatchmethod',
    'tomli',
}

BACKPORT_IMPORT_PATTERN = re.compile(
    r'^\s*(from|import)\s+({0})(\s+|\.|$)'.format('|'.join(sorted(DISALLOWED_BACKPORTS)))
)

# ============================================================================
# Helpers
# ============================================================================


def iter_python_files(root: Path) -> Iterable[Path]:
    for path in root.rglob('*.py'):
        yield path


def check_line_imports(line: str) -> List[str]:
    match = IMPORT_LINE_PATTERN.match(line)
    if not match:
        return []
    payload = match.group(1)
    raw = payload.split('#', 1)[0]
    offenders = []
    for chunk in raw.split(','):
        name = chunk.strip().split(' as ', 1)[0].strip()
        if name in DISALLOWED_MODULES:
            offenders.append(name)
    return offenders


def scan_file(path: Path) -> List[Tuple[int, str]]:
    hits: List[Tuple[int, str]] = []
    if 'di_effect_compat' in path.parts:
        return hits
    try:
        content = path.read_text(encoding='utf-8')
    except UnicodeDecodeError:
        content = path.read_text(encoding='utf-8', errors='ignore')
    for idx, line in enumerate(content.splitlines(), start=1):
        if LEGACY_DOT_PATTERN.search(line):
            hits.append((idx, line.rstrip()))
            continue
        offenders = check_line_imports(line)
        if offenders:
            hits.append((idx, line.rstrip()))
            continue
        if BACKPORT_IMPORT_PATTERN.match(line):
            hits.append((idx, line.rstrip()))
    return hits


def main() -> int:
    root = repo_root()
    targets: List[Path] = []
    for src in package_src_paths(root):
        targets.append(src)
    for extra in ('tests', 'scripts', 'benchmarks'):
        extra_path = root / extra
        if extra_path.exists():
            targets.append(extra_path)

    violations: List[Tuple[Path, int, str]] = []
    for base in targets:
        for path in iter_python_files(base):
            for line_no, line in scan_file(path):
                violations.append((path, line_no, line))

    if violations:
        print('Compat import violations detected:', file=sys.stderr)
        for path, line_no, line in violations:
            rel = path.relative_to(root)
            print(f'- {rel}:{line_no}: {line}', file=sys.stderr)
        print('Use di_effect_compat.<capability> modules instead.', file=sys.stderr)
        print('Do not import backport packages directly outside compat.', file=sys.stderr)
        return 1

    print('Compat import check passed.')
    return 0


# ============================================================================
# Main
# ============================================================================

if __name__ == '__main__':
    raise SystemExit(main())
