"""Fail if UTF-8 BOM markers or CRLF line endings are present in source files."""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path

SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))

from scripts._shared._bootstrap import configure_pycache_prefix  # noqa: E402

configure_pycache_prefix(SCRIPT_ROOT)

from scripts._shared._script_utils import repo_root  # noqa: E402

# ============================================================================
# Configuration
# ============================================================================

EXCLUDED_PARTS = {
    '.git',
    '.mypy_cache',
    '.pytest_cache',
    '.ruff_cache',
    '.tox',
    '.venv',
    'build',
    'dist',
    'htmlcov',
    'node_modules',
    'venv',
    'var',
}

TEXT_SUFFIXES = {
    '.py',
    '.pyi',
    '.md',
    '.rst',
    '.txt',
    '.toml',
    '.yaml',
    '.yml',
    '.json',
    '.cfg',
    '.ini',
    '.sh',
    '.bat',
    '.ps1',
}

# ============================================================================
# Helpers
# ============================================================================


def should_scan(path: Path) -> bool:
    return path.suffix.lower() in TEXT_SUFFIXES


# ============================================================================
# CLI
# ============================================================================


def main() -> int:  # noqa: C901
    root = repo_root()
    offenders = []
    crlf_offenders = []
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
        if b'\r\n' in data:
            crlf_offenders.append(path.relative_to(root))

    failed = False
    if offenders:
        failed = True
        print('UTF-8 BOM markers detected:')
        for path in offenders:
            print(f'- {path}')
    if crlf_offenders:
        failed = True
        print('CRLF line endings detected:')
        for path in crlf_offenders:
            print(f'- {path}')
    if failed:
        return 1

    print('BOM/line ending check passed.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
