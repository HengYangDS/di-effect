"""Fail if UTF-8 BOM markers are present in source files."""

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


def should_scan(path: Path) -> bool:
    return path.suffix.lower() in {'.py', '.md', '.toml'}


def main() -> int:
    root = repo_root()
    offenders = []
    for path in root.rglob('*'):
        if not path.is_file():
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
