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

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.check_reporting import emit_check_error
from di_effect_tooling.cli.check_reporting import emit_check_failure_report
from di_effect_tooling.cli.check_reporting import emit_check_skip
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.git.commands import resolve_diff_base
from di_effect_tooling.process.commands import run_command
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.diff_coverage_policy import DIFF_COVERAGE_DEFAULT_COVERAGE_JSON
from di_effect_tooling.repo.diff_coverage_policy import DIFF_COVERAGE_DEFAULT_FAIL_UNDER
from di_effect_tooling.repo.diff_coverage_policy import DIFF_COVERAGE_DEFAULT_HEAD
from di_effect_tooling.repo.diff_coverage_policy import DIFF_COVERAGE_DEFAULT_SHOW_MISSING
from di_effect_tooling.repo.diff_coverage_policy import DIFF_COVERAGE_IGNORED_PREFIXES
from di_effect_tooling.repo.paths.strings import normalize_slash_path
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

_DEFAULTS = SimpleNamespace(
    coverage_json=DIFF_COVERAGE_DEFAULT_COVERAGE_JSON,
    base=None,
    head=DIFF_COVERAGE_DEFAULT_HEAD,
    fail_under=DIFF_COVERAGE_DEFAULT_FAIL_UNDER,
    show_missing=DIFF_COVERAGE_DEFAULT_SHOW_MISSING,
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
    """Check diff coverage using a coverage JSON report.

    Args:
        ctx: Typer context.
        coverage_json: Path to the coverage JSON report.
        base: Base git ref for diff.
        head: Head git ref for diff.
        fail_under: Minimum allowed coverage percentage.
        show_missing: Whether to list missing lines.
        config_path: Optional config path override.
        config_section: Optional config section override.
        log_json: Whether to emit JSON logs.

    Returns:
        Exit code.
    """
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


def _resolve_base(root: Path, base: Optional[str]) -> str:
    """Resolve base."""
    return resolve_diff_base(root, base, use_upstream=True)


def _git_diff(base: str, head: str) -> str:
    """Return git diff."""
    result = run_command(
        ['git', 'diff', '--unified=0', f'{base}...{head}'],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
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
    """Load coverage.

    Returns:
        Tuple[Dict[str, Set[int]], Dict[str, Set[int]]]: Executed and measured lines.

    Raises:
        FileNotFoundError: When the coverage JSON file is missing.
    """
    if not coverage_json.exists():
        raise FileNotFoundError(str(coverage_json))
    payload = json.loads(read_text(coverage_json, encoding='utf-8'))
    if not isinstance(payload, dict):
        reason = 'coverage report must be a JSON object: {0}'.format(coverage_json)
        raise TypeError(reason)
    files = payload.get('files', {})
    if not isinstance(files, dict):
        reason = 'coverage report "files" must be a JSON object: {0}'.format(coverage_json)
        raise TypeError(reason)
    executed_map: Dict[str, Set[int]] = {}
    measured_map: Dict[str, Set[int]] = {}
    for path, info in files.items():
        if not isinstance(info, dict):
            continue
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
) -> Tuple[int, int, List[str]]:
    """Return summarize.

    Notes:
        Filters out non-source paths and non-Python changes before counting.
    """
    ignored_prefixes = DIFF_COVERAGE_IGNORED_PREFIXES
    covered = 0
    total = 0
    missing_lines = []
    for rel_path, lines in changed.items():
        if not rel_path.endswith('.py'):
            continue
        normalized = normalize_slash_path(rel_path)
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
            else:
                missing_lines.append('{0}:{1}'.format(normalize_slash_path(rel_path), line_no))
    return covered, total, missing_lines


def _render_percentage(value: float) -> str:
    """Render one coverage percentage."""
    return '{0:.2f}%'.format(value)


def _run(args) -> int:
    """Run."""
    root = repo_root()
    base = _resolve_base(root, args.base)
    diff_text = _git_diff(base, args.head)
    changed = _parse_hunks(diff_text)
    if not changed:
        emit_check_skip('Diff coverage', reason='no changed lines detected')
        return 0
    coverage_path = Path(args.coverage_json)
    if not coverage_path.is_absolute():
        coverage_path = root / coverage_path
    try:
        executed_map, measured_map = _load_coverage(root, coverage_path)
    except FileNotFoundError:
        emit_check_error(
            'Diff coverage',
            reason='coverage report not found: {0}'.format(coverage_path),
        )
        return 2
    except json.JSONDecodeError as exc:
        emit_check_error(
            'Diff coverage',
            reason='invalid coverage JSON: {0} ({1}: line {2} column {3})'.format(
                coverage_path,
                exc.msg,
                exc.lineno,
                exc.colno,
            ),
        )
        return 2
    except (OSError, TypeError, ValueError) as exc:
        emit_check_error('Diff coverage', reason=str(exc))
        return 2
    covered, total, missing_lines = _summarize(changed, executed_map, measured_map, root)
    if total == 0:
        emit_check_skip('Diff coverage', reason='no executable Python lines changed')
        return 0
    percentage = (covered / total) * 100.0
    if percentage < args.fail_under:
        emit_check_failure_report(
            'Diff coverage',
            rows=[
                ('Coverage', _render_percentage(percentage)),
                ('Covered lines', covered),
                ('Changed lines', total),
                ('Threshold', _render_percentage(args.fail_under)),
                ('Missing lines', len(missing_lines)),
            ],
            issues=missing_lines if args.show_missing else (),
            hint=(
                None
                if args.show_missing or not missing_lines
                else 'rerun with --show-missing to list uncovered changed lines'
            ),
            issue_title='Missing lines',
        )
        return 1
    emit_check_success(
        'Diff coverage',
        detail='{0} ({1}/{2} lines) against threshold {3}'.format(
            _render_percentage(percentage),
            covered,
            total,
            _render_percentage(args.fail_under),
        ),
    )
    return 0


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entry point."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
