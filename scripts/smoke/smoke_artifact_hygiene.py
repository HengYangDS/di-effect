"""Smoke check for artifact hygiene (root artifact guard)."""

import sys
from pathlib import Path
from typing import List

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
from scripts.checks import check_root_artifacts  # noqa: E402


def _collect_offenders(root: Path) -> List[Path]:
    offenders = [root / name for name in check_root_artifacts.ROOT_ARTIFACTS if (root / name).exists()]
    for pattern in check_root_artifacts.ROOT_GLOBS:
        offenders.extend(root.glob(pattern))
    seen = set()
    unique = []
    for path in offenders:
        resolved = path.resolve()
        if resolved in seen:
            continue
        seen.add(resolved)
        unique.append(path)
    return unique


def main() -> int:
    root = repo_root()
    offenders = _collect_offenders(root)
    if offenders:
        print('Artifact hygiene smoke failed:')
        for path in offenders:
            print(f'- {path.relative_to(root)}')
        print('Use var/ for artifacts and clean root with RUN-51 when needed.')
        return 1
    print('Artifact hygiene smoke passed.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
