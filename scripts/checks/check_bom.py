"""Fail if UTF-8 BOM markers are present in source files."""

import sys
from pathlib import Path

SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))

from scripts._shared._bootstrap import configure_pycache_prefix  # noqa: E402

configure_pycache_prefix(SCRIPT_ROOT)

from scripts._shared._script_utils import repo_root  # noqa: E402


EXCLUDED_PARTS = {
    '.git',
    '.tox',
    '.venv',
    'venv',
    'var',
}


def should_scan(path: Path) -> bool:
    return path.suffix.lower() in {'.py', '.md', '.toml'}


def main() -> int:
    root = repo_root()
    offenders = []
    for path in root.rglob('*'):
        rel_parts = path.relative_to(root).parts
        if any(part in EXCLUDED_PARTS for part in rel_parts):
            continue
        try:
            if not path.is_file():
                continue
        except OSError:
            continue
        if not should_scan(path):
            continue
        try:
            data = path.read_bytes()
        except OSError:
            continue
        if data.startswith(b'\xef\xbb\xbf'):
            offenders.append(path.relative_to(root))

    if offenders:
        print('UTF-8 BOM markers detected:')
        for path in offenders:
            print(f'- {path}')
        return 1

    print('BOM check passed.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
