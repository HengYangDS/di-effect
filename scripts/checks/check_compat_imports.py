"""Reject legacy di_effect_compat import paths."""

import re
import sys
from pathlib import Path
from typing import Iterable
from typing import List
from typing import Tuple

SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))

from scripts._shared._bootstrap import configure_pycache_prefix  # noqa: E402

configure_pycache_prefix(SCRIPT_ROOT)

from scripts._shared._script_utils import package_src_paths  # noqa: E402
from scripts._shared._script_utils import repo_root  # noqa: E402

LEGACY_MODULES = {
    'attrs',
    'cache',
    'contextlib',
    'dispatch',
    'resources',
    'tomllib',
    'zoneinfo',
}

LEGACY_DOT_PATTERN = re.compile(
    r'di_effect_compat\.(%s)\b' % '|'.join(sorted(LEGACY_MODULES))
)
IMPORT_LINE_PATTERN = re.compile(r'^\s*from\s+di_effect_compat\s+import\s+(.+)$')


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
        if name in LEGACY_MODULES:
            offenders.append(name)
    return offenders


def scan_file(path: Path) -> List[Tuple[int, str]]:
    hits: List[Tuple[int, str]] = []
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
            if path.name == 'patches.py' and path.parent.name == 'di_effect_compat':
                continue
            for line_no, line in scan_file(path):
                violations.append((path, line_no, line))

    if violations:
        print('Legacy di_effect_compat import paths detected:', file=sys.stderr)
        for path, line_no, line in violations:
            rel = path.relative_to(root)
            print(f'- {rel}:{line_no}: {line}', file=sys.stderr)
        print('Use di_effect_compat.patches instead.', file=sys.stderr)
        return 1

    print('Compat import check passed.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
