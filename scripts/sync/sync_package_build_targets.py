#!/usr/bin/env python
"""Sync Hatch wheel build targets in package pyproject.toml files."""

import argparse
import sys
from pathlib import Path
from typing import Dict
from typing import Iterable
from typing import List
from typing import Tuple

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

try:
    import tomllib
except ImportError:  # pragma: no cover - Python < 3.11
    try:
        import tomli as tomllib  # type: ignore
    except ImportError as exc:  # pragma: no cover
        raise SystemExit('tomllib or tomli is required to parse pyproject.toml') from exc


SECTION_WHEEL = 'tool.hatch.build.targets.wheel'


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description='Sync Hatch wheel build targets across packages.'
    )
    parser.add_argument(
        '--check',
        action='store_true',
        help='Check whether build targets are in sync without writing.',
    )
    return parser.parse_args()


def load_pyproject(path: Path) -> Dict[str, object]:
    return tomllib.loads(path.read_text(encoding='utf-8-sig'))


def iter_package_pyprojects(root: Path) -> Iterable[Tuple[str, Path]]:
    packages_dir = root / 'packages'
    for pyproject in sorted(packages_dir.glob('*/pyproject.toml')):
        data = load_pyproject(pyproject)
        project = data.get('project')
        if not isinstance(project, dict):
            continue
        name = project.get('name')
        if isinstance(name, str) and name:
            yield name, pyproject


def read_text(path: Path) -> str:
    return path.read_text(encoding='utf-8-sig')


def write_text(path: Path, content: str) -> None:
    with path.open('w', encoding='utf-8', newline='\n') as handle:
        handle.write(content)


def find_section(lines: List[str], section: str) -> Tuple[int, int]:
    start = None
    for idx, line in enumerate(lines):
        if line.strip() == f'[{section}]':
            start = idx
            break
    if start is None:
        return -1, -1
    end = len(lines)
    for idx in range(start + 1, len(lines)):
        if lines[idx].startswith('['):
            end = idx
            break
    return start, end


def render_wheel_block(module: str) -> List[str]:
    return [
        f'[{SECTION_WHEEL}]',
        f'include = ["/src/{module}"]',
        'sources = ["src"]',
    ]


def replace_or_append_section(lines: List[str], block: List[str]) -> List[str]:
    start, end = find_section(lines, SECTION_WHEEL)
    if start == -1:
        if lines and lines[-1].strip():
            lines.append('')
        return lines + block
    return lines[:start] + block + lines[end:]


def format_path(path: Path, root: Path) -> str:
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return str(path)


def sync_targets(root: Path, check: bool) -> int:
    touched: List[Path] = []
    for name, path in iter_package_pyprojects(root):
        module = name.replace('-', '_')
        content = read_text(path)
        lines = content.splitlines()
        updated_lines = replace_or_append_section(lines, render_wheel_block(module))
        updated = '\n'.join(updated_lines)
        if content.endswith('\n'):
            updated += '\n'
        if updated != content:
            if not check:
                write_text(path, updated)
            touched.append(path)

    if touched and check:
        print('Package build targets out of sync:')
        for path in touched:
            print(f'- {format_path(path, root)}')
        return 1
    if touched:
        for path in touched:
            print(f'Updated {format_path(path, root)}')
    else:
        print('Package build targets already in sync.')
    return 0


def main() -> int:
    args = parse_args()
    root = repo_root()
    return sync_targets(root, args.check)


if __name__ == '__main__':
    raise SystemExit(main())
