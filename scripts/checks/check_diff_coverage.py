"""Check coverage on changed lines using a coverage JSON report."""

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Set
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


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description='Check diff coverage using coverage JSON.')
    parser.add_argument('--coverage-json', default='coverage.json')
    parser.add_argument('--base', default=None)
    parser.add_argument('--head', default='HEAD')
    parser.add_argument('--fail-under', type=float, default=80.0)
    parser.add_argument('--show-missing', action='store_true')
    return parser.parse_args()


def _git_ref_exists(root: Path, ref: str) -> bool:
    result = subprocess.run(
        ['git', 'rev-parse', '--verify', ref],
        cwd=str(root),
        check=False,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding='utf-8',
        errors='replace',
    )
    return result.returncode == 0


def _resolve_upstream(root: Path) -> Optional[str]:
    result = subprocess.run(
        ['git', 'rev-parse', '--abbrev-ref', '--symbolic-full-name', '@{u}'],
        cwd=str(root),
        check=False,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding='utf-8',
        errors='replace',
    )
    if result.returncode != 0:
        return None
    upstream = result.stdout.strip()
    return upstream or None


def _resolve_base(root: Path, base: Optional[str]) -> str:
    if base:
        return base
    env_base = os.getenv('DI_EFFECT_DIFF_BASE')
    if env_base:
        return env_base
    upstream = _resolve_upstream(root)
    if upstream:
        return upstream
    for candidate in ('origin/master', 'origin/main', 'master', 'main', 'HEAD~1'):
        if _git_ref_exists(root, candidate):
            return candidate
    return 'HEAD'


def _git_diff(root: Path, base: str, head: str) -> str:
    result = subprocess.run(
        ['git', 'diff', '--unified=0', f'{base}...{head}'],
        cwd=str(root),
        check=False,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding='utf-8',
        errors='replace',
    )
    if result.returncode != 0:
        return ''
    return result.stdout


def _parse_hunks(diff_text: str) -> Dict[str, Set[int]]:
    changed: Dict[str, Set[int]] = {}
    current_file: Optional[str] = None
    for line in diff_text.splitlines():
        if line.startswith('+++ '):
            path = line[4:].strip()
            if path.startswith('b/'):
                path = path[2:]
            if path == '/dev/null':
                current_file = None
            else:
                current_file = path
            continue
        if line.startswith('@@') and current_file:
            header = line.split('@@')[1].strip()
            if ' +' not in header:
                continue
            new_part = header.split(' +', 1)[1]
            if ' ' in new_part:
                new_part = new_part.split(' ', 1)[0]
            if ',' in new_part:
                start_str, count_str = new_part.split(',', 1)
                start = int(start_str)
                count = int(count_str)
            else:
                start = int(new_part)
                count = 1
            if count == 0:
                continue
            lines = changed.setdefault(current_file, set())
            for offset in range(count):
                lines.add(start + offset)
    return changed


def _load_coverage(root: Path, coverage_json: Path) -> Tuple[Dict[str, Set[int]], Dict[str, Set[int]]]:
    if not coverage_json.exists():
        raise FileNotFoundError(str(coverage_json))
    payload = json.loads(coverage_json.read_text(encoding='utf-8'))
    files = payload.get('files', {})
    executed_map: Dict[str, Set[int]] = {}
    measured_map: Dict[str, Set[int]] = {}
    for path, info in files.items():
        executed = set(info.get('executed_lines', []))
        missing = set(info.get('missing_lines', []))
        excluded = set(info.get('excluded_lines', []))
        measured = executed | missing | excluded
        executed_map[path] = executed
        measured_map[path] = measured
        if not Path(path).is_absolute():
            resolved = str((root / path).resolve())
            executed_map[resolved] = executed
            measured_map[resolved] = measured
    return executed_map, measured_map


def _normalize_path(root: Path, path: str) -> str:
    resolved = (root / path).resolve()
    return str(resolved)


def _summarize(
    changed: Dict[str, Set[int]],
    executed_map: Dict[str, Set[int]],
    measured_map: Dict[str, Set[int]],
    root: Path,
    show_missing: bool,
) -> Tuple[int, int, List[str]]:
    ignored_prefixes = (
        'tests/',
        'docs/',
        'examples/',
        'scripts/',
        'benchmarks/',
        'tools/',
        '.ci/',
        '.config/',
        '.idea/',
        'var/',
    )
    covered = 0
    total = 0
    missing_lines = []
    for rel_path, lines in changed.items():
        if not rel_path.endswith('.py'):
            continue
        normalized = rel_path.replace('\\', '/')
        if normalized.startswith(ignored_prefixes):
            continue
        abs_path = _normalize_path(root, rel_path)
        executed = executed_map.get(abs_path) or executed_map.get(rel_path)
        measured = measured_map.get(abs_path) or measured_map.get(rel_path)
        if executed is None:
            executed = set()
        if measured is None:
            relevant_lines = lines
        else:
            relevant_lines = {line_no for line_no in lines if line_no in measured}
        for line_no in relevant_lines:
            total += 1
            if line_no in executed:
                covered += 1
            elif show_missing:
                missing_lines.append(f'{rel_path}:{line_no}')
    return covered, total, missing_lines


def main() -> int:
    args = parse_args()
    root = repo_root()
    base = _resolve_base(root, args.base)
    diff_text = _git_diff(root, base, args.head)
    changed = _parse_hunks(diff_text)
    if not changed:
        print('No changed lines detected.')
        return 0
    coverage_path = Path(args.coverage_json)
    if not coverage_path.is_absolute():
        coverage_path = root / coverage_path
    executed_map, measured_map = _load_coverage(root, coverage_path)
    covered, total, missing_lines = _summarize(
        changed,
        executed_map,
        measured_map,
        root,
        args.show_missing,
    )
    if total == 0:
        print('No executable Python lines changed.')
        return 0
    percentage = (covered / total) * 100.0
    print(f'Diff coverage: {percentage:.2f}% ({covered}/{total} lines)')
    if missing_lines and args.show_missing:
        print('Missing lines:')
        for item in missing_lines:
            print(f'- {item}')
    if percentage < args.fail_under:
        print(f'FAIL: diff coverage {percentage:.2f}% is below {args.fail_under:.2f}%')
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
