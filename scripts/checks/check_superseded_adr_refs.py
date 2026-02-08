#!/usr/bin/env python
"""Fail if superseded ADRs are referenced without annotation."""

import argparse
import re
import sys
from pathlib import Path

SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))

sys.dont_write_bytecode = True
_PYCACHE_ROOT = SCRIPT_ROOT / 'var' / 'cache' / 'pycache'
if hasattr(sys, 'pycache_prefix') and sys.version_info < (3, 14):
    if sys.pycache_prefix:
        sys.dont_write_bytecode = False
    else:
        try:
            _PYCACHE_ROOT.mkdir(parents=True, exist_ok=True)
        except OSError:
            pass
        else:
            try:
                sys.pycache_prefix = str(_PYCACHE_ROOT)
            except Exception:
                pass
            else:
                sys.dont_write_bytecode = False


from scripts._shared._script_utils import repo_root  # noqa: E402


EXCLUDE_DIRS = {'adr', 'archives'}
SUPERSEDED_LINE_RE = re.compile(r'\|\s*(ADR-\d+)\s*\|.*\|\s*Superseded\s*\|', re.IGNORECASE)


def resolve_path(value: str, base: Path) -> Path:
    path = Path(value)
    if path.is_absolute():
        return path
    return (base / path).resolve()


def load_superseded_ids(index_path: Path) -> list:
    if not index_path.exists():
        raise FileNotFoundError(f'Missing ADR index at {index_path}')
    text = index_path.read_text(encoding='utf-8-sig')
    ids = []
    for line in text.splitlines():
        match = SUPERSEDED_LINE_RE.match(line.strip())
        if match:
            ids.append(match.group(1))
    return ids


def is_excluded(path: Path) -> bool:
    return any(part in EXCLUDE_DIRS for part in path.parts)


def main() -> int:
    parser = argparse.ArgumentParser(description='Check superseded ADR references.')
    parser.add_argument('--root', default='docs/ssot', help='Root directory to scan.')
    parser.add_argument('--index', default='docs/ssot/adr/ADR_INDEX.md', help='ADR index path.')
    args = parser.parse_args()

    root = repo_root()
    scan_root = resolve_path(args.root, root)
    index_path = resolve_path(args.index, root)

    try:
        superseded_ids = load_superseded_ids(index_path)
    except FileNotFoundError as exc:
        print(f'[superseded-adr] ERROR: {exc}', file=sys.stderr)
        return 2

    if not superseded_ids:
        print('[superseded-adr] No superseded ADRs found; skip.')
        return 0

    issues = []
    for path in scan_root.rglob('*.md'):
        if is_excluded(path):
            continue
        try:
            text = path.read_text(encoding='utf-8-sig')
        except OSError:
            continue
        for idx, line in enumerate(text.splitlines(), start=1):
            lower_line = line.lower()
            for adr_id in superseded_ids:
                if adr_id in line and 'superseded' not in lower_line:
                    issues.append(f'{path}:{idx}: {line.strip()}')

    if issues:
        print('[superseded-adr] Superseded ADR references without annotation:')
        for issue in issues:
            print(f'  - {issue}')
        return 1

    print('[superseded-adr] PASS')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
