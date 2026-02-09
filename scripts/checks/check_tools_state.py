"""Fail if tool state directories exist under tools/."""

import sys
from pathlib import Path
from typing import Iterable
from typing import List

SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))

from scripts._shared._bootstrap import configure_pycache_prefix  # noqa: E402

configure_pycache_prefix(SCRIPT_ROOT)

from scripts._shared._artifact_policy import TOOLS_CACHE_PATTERNS  # noqa: E402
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
    state_targets = _expand_patterns(root, TOOLS_STATE_PATTERNS)
    cache_targets = _expand_patterns(root, TOOLS_CACHE_PATTERNS)
    if not state_targets and not cache_targets:
        print('Tools state check passed.')
        return 0

    if state_targets:
        print('Tool state detected under tools/:')
        for path in state_targets:
            print(f'- {path.relative_to(root)}')
        print('Move tool state under var/tools or run RUN-52 to normalize tool state.')
    if cache_targets:
        print('Tool cache detected under tools/:')
        for path in cache_targets:
            print(f'- {path.relative_to(root)}')
        print('Remove tool cache directories (use RUN-51).')
    return 1


if __name__ == '__main__':
    raise SystemExit(main())
