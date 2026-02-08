"""Normalize tool state from tools/ into var/tools."""

import argparse
import shutil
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
    return sorted(targets)


def _unique_path(path: Path) -> Path:
    if not path.exists():
        return path
    stem = path.stem
    suffix = path.suffix
    for idx in range(1, 1000):
        candidate = path.with_name(f'{stem}_{idx}{suffix}')
        if not candidate.exists():
            return candidate
    return path


def _merge_dir(src: Path, dst: Path, actions: List[str], apply: bool) -> None:
    if not apply:
        actions.append(f'MOVE {src} -> {dst} (merge)')
        return
    dst.mkdir(parents=True, exist_ok=True)
    for entry in src.iterdir():
        target = dst / entry.name
        if entry.is_dir() and target.exists():
            _merge_dir(entry, target, actions, apply=True)
        else:
            target = _unique_path(target)
            try:
                shutil.move(str(entry), str(target))
                actions.append(f'MOVE {entry} -> {target}')
            except OSError as exc:
                actions.append(f'SKIP {entry} -> {target} ({exc})')
    try:
        src.rmdir()
    except OSError:
        return


def _move_path(src: Path, dst: Path, actions: List[str], apply: bool) -> None:
    if not src.exists():
        return
    if src.is_dir():
        if dst.exists():
            _merge_dir(src, dst, actions, apply)
            return
        if not apply:
            actions.append(f'MOVE {src} -> {dst}')
            return
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(src), str(dst))
        actions.append(f'MOVE {src} -> {dst}')
        return
    target = _unique_path(dst)
    if not apply:
        actions.append(f'MOVE {src} -> {target}')
        return
    target.parent.mkdir(parents=True, exist_ok=True)
    try:
        shutil.move(str(src), str(target))
        actions.append(f'MOVE {src} -> {target}')
    except OSError as exc:
        actions.append(f'SKIP {src} -> {target} ({exc})')


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description='Normalize tools/ state into var/tools.')
    parser.add_argument('--apply', action='store_true')
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    root = repo_root()
    tools_root = root / 'tools'
    var_tools_root = root / 'var' / 'tools'
    actions: List[str] = []

    if not tools_root.exists():
        print('tools/ directory not found.')
        return 0

    targets = _expand_patterns(root, TOOLS_STATE_PATTERNS)
    if not targets:
        print('No tool state to normalize.')
        return 0

    for src in targets:
        try:
            rel = src.relative_to(tools_root)
        except ValueError:
            continue
        dst = var_tools_root / rel
        _move_path(src, dst, actions, args.apply)

    if not actions:
        print('No normalization needed.')
        return 0

    if not args.apply:
        print('Planned moves (use --apply to execute):')
        for action in actions:
            print(f'- {action}')
        return 0

    print('Applied moves:')
    for action in actions:
        print(f'- {action}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
