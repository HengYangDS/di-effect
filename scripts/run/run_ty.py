"""Run ty type checking with repository defaults.

Responsibility: run ty as a supplemental type checker alongside mypy.
Usage: python -m scripts.run.run_ty [paths...]
Boundary: only check Python sources; skip gracefully on unsupported Python runtime.
"""

# ============================================================================
# Imports
# ============================================================================

import json
import re
import sys
from pathlib import Path
from pathlib import PureWindowsPath
from types import SimpleNamespace
from typing import Any
from typing import Dict
from typing import List
from typing import Optional
from typing import Set
from typing import Tuple

from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.git.commands import git_changed_files
from di_effect_tooling.process.commands import require_executable
from di_effect_tooling.process.commands import run_command
from di_effect_tooling.python.policy import load_python_config
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.packages import package_src_paths
from di_effect_tooling.repo.paths.formatting import normalize_path
from di_effect_tooling.repo.pythonpath import apply_pythonpath
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.repo.target_batches import batch_python_targets_by_package

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
DEFAULT_BASELINE = Path('rules/lint/baselines/ty-baseline.json')
DIAGNOSTIC_LINE_LEGACY = re.compile(
    r'^(?P<path>.+):(?P<line>\d+):(?P<column>\d+):\s+'
    r'(?P<severity>error|warning)\[(?P<rule>[^\]]+)\]\s+'
    r'(?P<message>.+)$'
)
DIAGNOSTIC_LINE_CURRENT = re.compile(
    r'^(?P<severity>error|warning)\[(?P<rule>[^\]]+)\]\s+'
    r'(?P<path>.+):(?P<line>\d+):(?P<column>\d+):\s+'
    r'(?P<message>.+)$'
)
MAX_NEW_DIAGNOSTICS = 200
WINDOWS_MAX_COMMAND_CHARS = 7600

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Run ty type checks with repository defaults.', add_completion=False)

PATHS_ARGUMENT = typer.Argument(
    None,
    help='Files or directories to type-check (defaults to changed package Python files).',
)
BASELINE_OPTION = typer.Option(
    str(DEFAULT_BASELINE),
    '--baseline',
    help='Baseline JSON path for fail-on-new mode.',
)
REFRESH_BASELINE_OPTION = typer.Option(
    False,
    '--refresh-baseline',
    help='Rewrite the ty baseline from current diagnostics.',
)
FAIL_ON_NEW_OPTION = typer.Option(
    True,
    '--fail-on-new/--warn-only',
    help='Fail only on diagnostics not captured in baseline.',
)


@app.command()
def run(
    ctx: typer.Context,
    paths: Optional[List[Path]] = PATHS_ARGUMENT,
    baseline: str = BASELINE_OPTION,
    refresh_baseline: bool = REFRESH_BASELINE_OPTION,
    fail_on_new: bool = FAIL_ON_NEW_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the command."""
    args = SimpleNamespace(
        paths=paths,
        baseline=baseline,
        refresh_baseline=refresh_baseline,
        fail_on_new=fail_on_new,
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


def _run(args: SimpleNamespace) -> int:
    """Run ty checks."""
    root = repo_root()
    baseline_path = normalize_path(Path(getattr(args, 'baseline', DEFAULT_BASELINE)), root)
    refresh_baseline = bool(getattr(args, 'refresh_baseline', False))
    fail_on_new = bool(getattr(args, 'fail_on_new', True))
    min_supported = _load_min_supported_python(root)
    if sys.version_info < min_supported:
        emit_line(
            'Skipping ty: current Python {0}.{1} is below required {2}.{3}.'.format(
                sys.version_info[0],
                sys.version_info[1],
                min_supported[0],
                min_supported[1],
            )
        )
        return 0

    explicit_paths = list(args.paths or [])
    if explicit_paths:
        targets = _resolve_targets(root, explicit_paths)
    else:
        targets = _resolve_default_targets(root)
    if not targets:
        emit_line(
            'Skipping ty: no Python targets resolved (pass paths or make working-tree changes).'
        )
        return 0

    executable = require_executable('ty', install_hint='Install ty first (e.g. pip install ty).')
    if not executable:
        return 1

    env = apply_pythonpath()
    returncode, diagnostics = _run_ty_command_with_target_batches(
        executable=executable,
        root=root,
        targets=targets,
        env=env,
    )
    if refresh_baseline:
        _write_baseline(baseline_path, diagnostics)
        emit_line(
            f'Ty baseline written to {baseline_path.as_posix()} ({len(diagnostics)} entries).'
        )
        return 0

    if not fail_on_new:
        return returncode

    if returncode == 0:
        return 0

    if baseline_path.exists():
        baseline_keys = _load_baseline(baseline_path)
        if baseline_keys is None:
            return 1
    elif _uses_default_baseline(baseline_path, root):
        baseline_keys = set()
    else:
        emit_line(f'Ty baseline {baseline_path.as_posix()} not found.', file=sys.stderr)
        return 1
    if not diagnostics:
        return returncode
    new_diagnostics = [diag for diag in diagnostics if _diagnostic_key(diag) not in baseline_keys]
    if not new_diagnostics:
        emit_line('Ty diagnostics matched baseline; no new findings.')
        return 0

    emit_line('Ty findings not in baseline:')
    for diag in new_diagnostics[:MAX_NEW_DIAGNOSTICS]:
        emit_line(
            '{path}:{line}:{column}: {severity}[{rule}] {message}'.format(
                path=diag['path'],
                line=diag['line'],
                column=diag['column'],
                severity=diag['severity'],
                rule=diag['rule'],
                message=diag['message'],
            )
        )
    if len(new_diagnostics) > MAX_NEW_DIAGNOSTICS:
        emit_line(
            '... {0} additional finding(s) omitted.'.format(
                len(new_diagnostics) - MAX_NEW_DIAGNOSTICS
            )
        )
    return 1


def _run_ty_command(
    command: List[str], *, root: Path, env: Dict[str, str]
) -> Tuple[int, List[Dict[str, Any]]]:
    """Run ty command and return exit code with parsed diagnostics."""
    emit_line('Running ty...')
    result = run_command(command, cwd=root, env=env, check=False, capture_output=True)
    stdout = result.stdout or ''
    stderr = result.stderr or ''
    if stdout:
        sys.stdout.write(stdout)
    if stderr:
        sys.stderr.write(stderr)
    combined = '\n'.join(part for part in (stdout, stderr) if part)
    diagnostics = _parse_concise_diagnostics(combined)
    return result.returncode, diagnostics


def _run_ty_command_with_target_batches(
    *,
    executable: str,
    root: Path,
    targets: List[str],
    env: Dict[str, str],
) -> Tuple[int, List[Dict[str, Any]]]:
    """Run ty in stable package batches before any Windows command splitting."""
    package_batches = batch_python_targets_by_package(targets) or [targets]
    if len(package_batches) == 1:
        command = _build_command(executable=executable, root=root, targets=targets)
        return _run_ty_command_with_windows_batches(
            command=command,
            executable=executable,
            root=root,
            targets=targets,
            env=env,
        )
    emit_line(
        'Running ty in {0} package batches (targets={1}).'.format(
            len(package_batches),
            len(targets),
        )
    )
    combined_diagnostics: List[Dict[str, Any]] = []
    combined_code = 0
    for index, batch in enumerate(package_batches, start=1):
        emit_line(
            'Running ty package batch {0}/{1} ({2} targets)...'.format(
                index,
                len(package_batches),
                len(batch),
            )
        )
        batch_command = _build_command(executable=executable, root=root, targets=batch)
        batch_code, batch_diagnostics = _run_ty_command_with_windows_batches(
            command=batch_command,
            executable=executable,
            root=root,
            targets=batch,
            env=env,
        )
        combined_diagnostics.extend(batch_diagnostics)
        if batch_code != 0 and combined_code == 0:
            combined_code = batch_code
    return combined_code, combined_diagnostics


def _run_ty_command_with_windows_batches(
    *,
    command: List[str],
    executable: str,
    root: Path,
    targets: List[str],
    env: Dict[str, str],
) -> Tuple[int, List[Dict[str, Any]]]:
    """Run ty command, chunking targets on Windows when command length is too long."""
    if not _should_batch_windows_targets(command=command, target_count=len(targets)):
        return _run_ty_command(command, root=root, env=env)

    command_prefix = _build_command(executable=executable, root=root, targets=[])
    batches = _batch_targets_for_windows(command_prefix=command_prefix, targets=targets)
    emit_line(
        'Running ty in {0} Windows-safe batches (targets={1}).'.format(
            len(batches),
            len(targets),
        )
    )
    combined_diagnostics: List[Dict[str, Any]] = []
    combined_code = 0
    for index, batch in enumerate(batches, start=1):
        emit_line(
            'Running ty batch {0}/{1} ({2} targets)...'.format(index, len(batches), len(batch))
        )
        batch_command = list(command_prefix)
        batch_command.extend(batch)
        batch_code, batch_diagnostics = _run_ty_command(batch_command, root=root, env=env)
        combined_diagnostics.extend(batch_diagnostics)
        if batch_code != 0 and combined_code == 0:
            combined_code = batch_code
    return combined_code, combined_diagnostics


def _should_batch_windows_targets(*, command: List[str], target_count: int) -> bool:
    """Return True when Windows command-line length likely exceeds safety limit."""
    if sys.platform != 'win32':
        return False
    if target_count < 2:
        return False
    return _estimate_command_chars(command) > WINDOWS_MAX_COMMAND_CHARS


def _estimate_command_chars(parts: List[str]) -> int:
    """Estimate command line character usage for subprocess invocation."""
    return sum(len(part) + 1 for part in parts)


def _batch_targets_for_windows(*, command_prefix: List[str], targets: List[str]) -> List[List[str]]:
    """Split target list into Windows-safe batches by command length."""
    if not targets:
        return [[]]
    max_chars = WINDOWS_MAX_COMMAND_CHARS
    prefix_chars = _estimate_command_chars(command_prefix)
    if prefix_chars >= max_chars:
        return [list(targets)]

    batches: List[List[str]] = []
    current: List[str] = []
    current_chars = prefix_chars
    for target in targets:
        target_chars = len(target) + 1
        if current and current_chars + target_chars > max_chars:
            batches.append(current)
            current = []
            current_chars = prefix_chars
        current.append(target)
        current_chars += target_chars

    if current:
        batches.append(current)
    return batches


def _parse_concise_diagnostics(output: str) -> List[Dict[str, Any]]:
    """Parse ty concise diagnostics into structured entries."""
    diagnostics: List[Dict[str, Any]] = []
    for line in output.splitlines():
        text = line.strip()
        match = None
        for pattern in (DIAGNOSTIC_LINE_CURRENT, DIAGNOSTIC_LINE_LEGACY):
            match = pattern.match(text)
            if match is not None:
                break
        if match is None:
            continue
        diagnostics.append(
            {
                'path': PureWindowsPath(str(match.group('path') or '')).as_posix(),
                'line': int(match.group('line')),
                'column': int(match.group('column')),
                'severity': match.group('severity'),
                'rule': match.group('rule'),
                'message': match.group('message'),
            }
        )
    return diagnostics


def _diagnostic_key(item: Dict[str, Any]) -> Tuple[str, int, int, str, str]:
    """Return stable key for baseline comparison."""
    return (
        str(item['path']),
        int(item['line']),
        int(item['column']),
        str(item['severity']),
        str(item['rule']),
    )


def _uses_default_baseline(path: Path, root: Path) -> bool:
    """Return True when the baseline path is the tracked default location."""
    return path == normalize_path(DEFAULT_BASELINE, root)


def _load_baseline(path: Path) -> Optional[Set[Tuple[str, int, int, str, str]]]:
    """Load baseline keys from JSON payload."""
    try:
        payload = json.loads(path.read_text(encoding='utf-8'))
    except OSError as exc:
        emit_line(f'Unable to read ty baseline {path.as_posix()}: {exc}', file=sys.stderr)
        return None
    except ValueError as exc:
        emit_line(f'Unable to parse ty baseline {path.as_posix()}: {exc}', file=sys.stderr)
        return None
    items: List[Dict[str, Any]]
    if isinstance(payload, dict):
        raw_items = payload.get('diagnostics')
        if not isinstance(raw_items, list):
            emit_line('Ty baseline payload must contain a diagnostics list.', file=sys.stderr)
            return None
        items = [item for item in raw_items if isinstance(item, dict)]
    elif isinstance(payload, list):
        items = [item for item in payload if isinstance(item, dict)]
    else:
        emit_line('Ty baseline payload must be a JSON object or list.', file=sys.stderr)
        return None
    baseline: Set[Tuple[str, int, int, str, str]] = set()
    for item in items:
        normalized = _coerce_baseline_diagnostic(item)
        if normalized is None:
            continue
        baseline.add(_diagnostic_key(normalized))
    return baseline


def _coerce_baseline_diagnostic(item: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Normalize one baseline diagnostic entry."""
    try:
        return {
            'path': str(item.get('path')),
            'line': int(item.get('line')),
            'column': int(item.get('column')),
            'severity': str(item.get('severity')),
            'rule': str(item.get('rule')),
            'message': str(item.get('message') or ''),
        }
    except (TypeError, ValueError):
        return None


def _write_baseline(path: Path, diagnostics: List[Dict[str, Any]]) -> None:
    """Write ty baseline JSON payload."""
    deduplicated: Dict[Tuple[str, int, int, str, str], Dict[str, Any]] = {}
    for item in diagnostics:
        deduplicated[_diagnostic_key(item)] = {
            'path': item['path'],
            'line': int(item['line']),
            'column': int(item['column']),
            'severity': item['severity'],
            'rule': item['rule'],
            'message': item['message'],
        }
    entries = [deduplicated[key] for key in sorted(deduplicated)]
    payload = {
        'version': 1,
        'tool': 'ty',
        'format': 'concise',
        'diagnostics': entries,
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')


def _resolve_targets(root: Path, paths: List[Path]) -> List[str]:
    """Resolve CLI paths into ty targets."""
    if not paths:
        return []
    targets: List[str] = []
    seen = set()
    for path in paths:
        resolved = normalize_path(path, root)
        if resolved.is_dir():
            try:
                target = resolved.relative_to(root).as_posix()
            except ValueError:
                target = str(resolved)
            if target in seen:
                continue
            seen.add(target)
            targets.append(target)
            continue
        if resolved.suffix.lower() in {'.py', '.pyi'}:
            try:
                target = resolved.relative_to(root).as_posix()
            except ValueError:
                target = str(resolved)
            if target in seen:
                continue
            seen.add(target)
            targets.append(target)
        else:
            continue
    return targets


def _resolve_default_targets(root: Path) -> List[str]:
    """Resolve default ty targets from working-tree Python changes."""
    changed = git_changed_files(root, base=None, head=None)
    if changed is None:
        return []
    package_changed = []
    for item in changed:
        path = Path(item)
        if not str(item).startswith('packages/'):
            continue
        if path.suffix.lower() not in {'.py', '.pyi'}:
            continue
        package_changed.append(path)
    return _resolve_targets(root, package_changed)


def _build_command(*, executable: str, root: Path, targets: List[str]) -> List[str]:
    """Build the ty command using pyproject settings plus dynamic search paths."""
    command = [executable, 'check', '--project', str(root), '--output-format', 'concise']
    for search_path in _resolve_extra_search_paths(root):
        command.extend(['--extra-search-path', search_path])
    command.extend(targets)
    return command


def _load_min_supported_python(root: Path) -> Tuple[int, int]:
    """Load the minimum Python version for ty from tool.di_effect.python."""
    config = load_python_config(root)
    target = config.get('ty')
    if not target:
        emit_line('tool.di_effect.python.ty is required', file=sys.stderr)
        raise SystemExit(1)
    return _parse_python_version(target)


def _parse_python_version(value: str) -> Tuple[int, int]:
    """Parse major.minor Python version text into a tuple."""
    parts = [int(item) for item in re.findall(r'\d+', value)[:2]]
    if not parts:
        emit_line('Invalid python version in tool.di_effect.python.ty', file=sys.stderr)
        raise SystemExit(1)
    if len(parts) == 1:
        parts.append(0)
    return parts[0], parts[1]


def _resolve_extra_search_paths(root: Path) -> List[str]:
    """Return package src paths for ty module resolution."""
    paths: List[str] = []
    seen = set()
    for src_path in package_src_paths(root):
        normalized = str(src_path.resolve())
        if normalized in seen:
            continue
        seen.add(normalized)
        paths.append(normalized)
    return paths


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
