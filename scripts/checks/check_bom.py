"""Fail if UTF-8 BOM markers or CRLF line endings are present in source files."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Iterable
from typing import Tuple

from scripts._shared._bootstrap import bootstrap_script
from scripts._shared._logging import emit_line
from scripts._shared._script_utils import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))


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


def _should_scan(path: Path) -> bool:
    return path.suffix.lower() in TEXT_SUFFIXES


def _iter_scan_paths(root: Path) -> Iterable[Path]:
    for path in root.rglob('*'):
        rel_parts = path.relative_to(root).parts
        if any(part in EXCLUDED_PARTS for part in rel_parts):
            continue
        try:
            if not path.is_file():
                continue
        except OSError:
            continue
        if not _should_scan(path):
            continue
        yield path


def _scan_file(path: Path) -> Tuple[bool, bool]:
    try:
        data = path.read_bytes()
    except OSError:
        return False, False
    return data.startswith(b'\xef\xbb\xbf'), b'\r\n' in data


def _print_offenders(title: str, offenders: Iterable[Path]) -> None:
    emit_line(title)
    for path in offenders:
        emit_line(f'- {path}')


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    root = repo_root()
    offenders = []
    crlf_offenders = []
    for path in _iter_scan_paths(root):
        has_bom, has_crlf = _scan_file(path)
        if has_bom:
            offenders.append(path.relative_to(root))
        if has_crlf:
            crlf_offenders.append(path.relative_to(root))

    failed = False
    if offenders:
        failed = True
        _print_offenders('UTF-8 BOM markers detected:', offenders)
    if crlf_offenders:
        failed = True
        _print_offenders('CRLF line endings detected:', crlf_offenders)
    if failed:
        return 1

    emit_line('BOM/line ending check passed.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
