"""Fail if tool state directories exist under tools/."""

import sys
from pathlib import Path
from typing import Iterable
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


from scripts._shared._artifact_policy import TOOLS_STATE_PATTERNS  # noqa: E402
from scripts._shared._script_utils import repo_root  # noqa: E402


def _expand_patterns(root: Path, patterns: Iterable[str]) -> List[Path]:
    targets: List[Path] = []
    seen = set()
    for pattern in patterns:
        if any(char in pattern for char in '*?['):
            matches = list(root.glob(pattern))
        else:
            candidate = root / pattern
            matches = [candidate] if candidate.exists() else []
        for path in matches:
            if path == root or not path.exists():
                continue
            resolved = path.resolve()
            if resolved in seen:
                continue
            seen.add(resolved)
            targets.append(path)
    return targets


def main() -> int:
    root = repo_root()
    targets = _expand_patterns(root, TOOLS_STATE_PATTERNS)
    if not targets:
        print('Tools state check passed.')
        return 0

    print('Tool state detected under tools/:')
    for path in targets:
        print(f'- {path.relative_to(root)}')
    print('Move tool state under var/tools or run RUN-51 with --include-tools.')
    return 1


if __name__ == '__main__':
    raise SystemExit(main())
