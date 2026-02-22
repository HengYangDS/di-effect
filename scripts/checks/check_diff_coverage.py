"""Check coverage on changed lines using a coverage JSON report."""

# ============================================================================
# Imports
# ============================================================================

import json
import subprocess
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional
from typing import Set
from typing import Tuple

from di_effect_stdlib.config.env import get_env
from scripts._shared._bootstrap import bootstrap_script
from scripts._shared._config import CONFIG_OPTION
from scripts._shared._config import CONFIG_SECTION_OPTION
from scripts._shared._config import LOG_JSON_OPTION
from scripts._shared._config import apply_cli_options
from scripts._shared._script_utils import repo_root
from scripts._shared._text_io import read_text
from scripts._shared._typer import run_app
from scripts._shared._typer import typer

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

_DEFAULTS = SimpleNamespace(
    coverage_json='coverage.json',
    base=None,
    head='HEAD',
    fail_under=95.0,
    show_missing=False,
)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Check diff coverage using coverage JSON.', add_completion=False)


@app.command()
def run(
    ctx: typer.Context,
    coverage_json: str = typer.Option(
        _DEFAULTS.coverage_json,
        '--coverage-json',
        help='Coverage JSON report path.',
    ),
    base: Optional[str] = typer.Option(
        _DEFAULTS.base,
        '--base',
        help='Base git ref for diff.',
    ),
    head: str = typer.Option(
        _DEFAULTS.head,
        '--head',
        help='Head git ref for diff.',
    ),
    fail_under: float = typer.Option(
        _DEFAULTS.fail_under,
        '--fail-under',
        help='Fail when coverage percentage is below this value.',
    ),
    show_missing: bool = typer.Option(
        _DEFAULTS.show_missing,
        '--show-missing',
        help='Show missing lines for changed files.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    args = SimpleNamespace(
        coverage_json=coverage_json,
        base=base,
        head=head,
        fail_under=fail_under,
        show_missing=show_missing,
    )
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return _run(args)


# ============================================================================
# Helpers
# ============================================================================


def _git_ref_exists(root: Path, ref: str) -> bool:
    """Return git ref exists."""
    result = subprocess.run(
        ['git', 'rev-parse', '--verify', ref],
        cwd=str(root),
        check=False,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        universal_newlines=True,
        encoding='utf-8',
        errors='replace',
    )
    return result.returncode == 0


def _resolve_upstream(root: Path) -> Optional[str]:
    """Resolve upstream."""
    result = subprocess.run(
        ['git', 'rev-parse', '--abbrev-ref', '--symbolic-full-name', '@{u}'],
        cwd=str(root),
        check=False,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        universal_newlines=True,
        encoding='utf-8',
        errors='replace',
    )
    if result.returncode != 0:
        return None
    upstream = result.stdout.strip()
    return upstream or None


def _resolve_base(root: Path, base: Optional[str]) -> str:
    """Resolve base."""
    if base:
        return base
    env_base = get_env('DI_EFFECT_DIFF_BASE', default=None)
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
    """Return git diff."""
    result = subprocess.run(
        ['git', 'diff', '--unified=0', f'{base}...{head}'],
        cwd=str(root),
        check=False,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        universal_newlines=True,
        encoding='utf-8',
        errors='replace',
    )
    if result.returncode != 0:
        return ''
    return result.stdout


def _parse_hunks(diff_text: str) -> Dict[str, Set[int]]:
    """Parse hunks."""
    changed: Dict[str, Set[int]] = {}
    current_file: Optional[str] = None
    for line in diff_text.splitlines():
        if line.startswith('+++ '):
            path = line[4:].strip()
            if path.startswith('b/'):
                path = path[2:]
            current_file = None if path == '/dev/null' else path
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


def _load_coverage(
    root: Path, coverage_json: Path
) -> Tuple[Dict[str, Set[int]], Dict[str, Set[int]]]:
    """Load coverage."""
    if not coverage_json.exists():
        raise FileNotFoundError(str(coverage_json))
    payload = json.loads(read_text(coverage_json, encoding='utf-8'))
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
    """Normalize path."""
    resolved = (root / path).resolve()
    return str(resolved)


def _summarize(
    changed: Dict[str, Set[int]],
    executed_map: Dict[str, Set[int]],
    measured_map: Dict[str, Set[int]],
    root: Path,
    show_missing: bool,
) -> Tuple[int, int, List[str]]:
    """Return summarize."""
    ignored_prefixes = (
        'tests/',
        'docs/',
        'examples/',
        'scripts/',
        'tools/',
        '.config/ci/',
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


def _run(args) -> int:
    """Run."""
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


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
