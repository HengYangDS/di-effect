"""Run Vale prose lint with baseline support."""

# ============================================================================
# Imports
# ============================================================================

import json
import os
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_stdlib.io.path_scan import DEFAULT_SKIP_PARTS
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.docs.changed import collect_changed_markdown_targets
from di_effect_tooling.docs.paths import resolve_doc_paths
from di_effect_tooling.git.commands import git_changed_files
from di_effect_tooling.git.commands import resolve_diff_base
from di_effect_tooling.lint.gate_policy import VALE_BATCH_SIZE
from di_effect_tooling.lint.gate_policy import VALE_DEFAULT_PATHS
from di_effect_tooling.lint.gate_policy import VALE_DOC_EXTENSIONS
from di_effect_tooling.lint.gate_policy import VALE_EXCLUDE_PREFIXES
from di_effect_tooling.lint.gate_policy import VALE_INCLUDE_SSOT_DEFAULT
from di_effect_tooling.lint.paths import VALE_CONFIG
from di_effect_tooling.process.commands import find_executable
from di_effect_tooling.process.commands import run_command
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

DEFAULT_CONFIG = VALE_CONFIG
DEFAULT_BASELINE = Path('rules/lint/baselines/vale-baseline.json')
DOC_EXTENSIONS = VALE_DOC_EXTENSIONS
EXCLUDE_PREFIXES = VALE_EXCLUDE_PREFIXES

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Run Vale prose lint with baseline support.', add_completion=False)

PATHS_ARGUMENT = typer.Argument(
    None,
    help='Files or directories to lint.',
)

VALE_CONFIG_OPTION = typer.Option(
    str(DEFAULT_CONFIG),
    '--vale-config',
    help='Path to vale.ini',
)

BASELINE_OPTION = typer.Option(
    str(DEFAULT_BASELINE),
    '--baseline',
    help='Baseline JSON path',
)

REFRESH_BASELINE_OPTION = typer.Option(
    False,
    '--refresh-baseline',
    help='Rewrite baseline',
)

INCLUDE_SSOT_OPTION = typer.Option(
    VALE_INCLUDE_SSOT_DEFAULT,
    '--include-ssot/--exclude-ssot',
    help='Include docs/ssot files',
)
_CHANGED_ONLY_OPTION = typer.Option(
    False,
    '--changed-only',
    help='Only lint markdown files changed in the current diff.',
)
_BASE_OPTION = typer.Option(
    None,
    '--base',
    help='Base git ref for diff when using --changed-only.',
)
_HEAD_OPTION = typer.Option(
    None,
    '--head',
    help='Head git ref for diff when using --changed-only.',
)


@app.command()
def run(  # noqa: PLR0913, C901 - CLI options surface
    ctx: typer.Context,
    paths: List[Path] = PATHS_ARGUMENT,
    config: str = VALE_CONFIG_OPTION,
    baseline: str = BASELINE_OPTION,
    refresh_baseline: bool = REFRESH_BASELINE_OPTION,
    include_ssot: bool = INCLUDE_SSOT_OPTION,
    changed_only: bool = _CHANGED_ONLY_OPTION,
    base: Optional[str] = _BASE_OPTION,
    head: Optional[str] = _HEAD_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run Vale with optional baseline comparison."""
    args = SimpleNamespace(
        paths=paths or [],
        config=config,
        baseline=baseline,
        refresh_baseline=refresh_baseline,
        include_ssot=include_ssot,
        changed_only=changed_only,
        base=base,
        head=head,
    )
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    root = repo_root()
    vale_bin = _resolve_vale_bin()
    if vale_bin is None:
        emit_line('Vale CLI not found. Install via winget/brew or set DI_EFFECT_VALE_BIN.')
        return 1

    config_path = _normalize_path(Path(args.config), root)
    baseline_path = _normalize_path(Path(args.baseline), root)
    resolved_paths = list(args.paths)
    if not resolved_paths:
        resolved_paths = [root / rel_path for rel_path in VALE_DEFAULT_PATHS]
    targets = None
    if args.changed_only and not args.refresh_baseline:
        base = resolve_diff_base(root, args.base)
        changed = git_changed_files(root, base, args.head)
        if changed is None:
            emit_line('Unable to resolve git diff; running full Vale.')
        else:
            targets = _collect_changed_targets(
                changed,
                root,
                include_ssot=args.include_ssot,
                roots=resolved_paths,
            )
            if not targets:
                emit_line('No documentation changes detected; skipping Vale.')
                return 0
    if targets is None:
        targets = _collect_targets(resolved_paths, root, args.include_ssot)
    if not targets:
        emit_line('No documentation files found for Vale.')
        return 0

    _, alerts = _run_vale(vale_bin, config_path, targets, root)
    if args.refresh_baseline:
        _write_baseline(baseline_path, alerts)
        emit_line(f'Vale baseline written to {baseline_path.as_posix()}')
        return 0

    if not baseline_path.exists():
        emit_line('Vale baseline missing. Run with --refresh-baseline to generate it.')
        return 1

    baseline = _load_baseline(baseline_path)
    new_alerts = _diff_alerts(alerts, baseline)
    if not new_alerts:
        return 0

    emit_line('Vale findings not in baseline:')
    for item in new_alerts:
        line = item.get('line') or 0
        check = item.get('check') or 'vale'
        message = item.get('message') or ''
        emit_line(f'- {item.get("path")}:{line} {check}: {message}')
    return 1


# ============================================================================
# Helpers
# ============================================================================


def _resolve_vale_bin() -> Optional[Path]:
    """Resolve the Vale executable path."""
    env_override = os.getenv('DI_EFFECT_VALE_BIN')
    if env_override:
        path = Path(env_override).expanduser()
        if path.exists():
            return path
    which_path = find_executable('vale')
    if which_path:
        return Path(which_path)
    local_app = os.getenv('LOCALAPPDATA')
    if local_app:
        winget_link = Path(local_app) / 'Microsoft' / 'WinGet' / 'Links' / 'vale.exe'
        if winget_link.exists():
            return winget_link
    return None


def _normalize_path(path: Path, root: Path) -> Path:
    """Resolve a path relative to the repo root."""
    if path.is_absolute():
        return path
    return (root / path).resolve()


def _should_include(path: Path, root: Path, include_ssot: bool) -> bool:
    """Return True when a file should be linted by Vale."""
    rel = path.relative_to(root).as_posix()
    if not include_ssot and rel.startswith('docs/ssot/'):
        return False
    return not any(rel.startswith(prefix) for prefix in EXCLUDE_PREFIXES)


def _collect_changed_targets(
    changed_files: Iterable[str],
    root: Path,
    *,
    include_ssot: bool,
    roots: Iterable[Path],
) -> List[Path]:
    """Collect changed markdown targets under requested roots."""
    root_paths = [_normalize_path(path, root) for path in roots]

    def _include(path: Path, _rel: str) -> bool:
        return _should_include(path, root, include_ssot)

    return collect_changed_markdown_targets(
        changed_files,
        root=root,
        include_ssot=include_ssot,
        roots=root_paths,
        include_path=_include,
    )


def _collect_targets(paths: Iterable[Path], root: Path, include_ssot: bool) -> List[Path]:
    """Collect markdown targets from paths."""
    targets: List[Path] = []
    for path in paths:
        resolved = _normalize_path(path, root)
        if resolved.is_dir():
            for file_path in resolve_doc_paths(
                resolved,
                repo_root=resolved,
                extensions=DOC_EXTENSIONS,
                skip_parts=DEFAULT_SKIP_PARTS,
            ):
                if not _should_include(file_path, root, include_ssot):
                    continue
                targets.append(file_path)
        elif (
            resolved.is_file()
            and resolved.suffix.lower() in DOC_EXTENSIONS
            and _should_include(resolved, root, include_ssot)
        ):
            targets.append(resolved)
    return sorted({path.resolve() for path in targets})


def _chunk_targets(targets: List[Path], batch_size: int) -> Iterable[List[Path]]:
    """Yield targets in batches."""
    for idx in range(0, len(targets), batch_size):
        yield targets[idx : idx + batch_size]


def _maybe_print_stderr(result: Any) -> None:
    """Emit stderr content when the command failed."""
    if result.returncode == 0:
        return
    stderr = result.stderr.strip()
    if stderr:
        emit_line(stderr)


def _run_vale(
    vale_bin: Path,
    config_path: Path,
    targets: List[Path],
    root: Path,
) -> Tuple[int, List[Dict[str, object]]]:
    """Run Vale and return (exit_code, alerts)."""
    if not targets:
        return 0, []
    exit_code = 0
    alerts: List[Dict[str, object]] = []
    for batch in _chunk_targets(targets, batch_size=VALE_BATCH_SIZE):
        command = [
            str(vale_bin),
            '--output=JSON',
            '--config',
            str(config_path),
        ]
        command.extend(str(path) for path in batch)
        result = run_command(command, cwd=root, capture_output=True)
        exit_code = max(exit_code, result.returncode)
        stdout = result.stdout.strip()
        if not stdout:
            _maybe_print_stderr(result)
            continue
        try:
            payload = json.loads(stdout)
        except json.JSONDecodeError:
            emit_line(stdout)
            stderr = result.stderr.strip()
            if stderr:
                emit_line(stderr)
            return 1, []
        alerts.extend(_normalize_alerts(payload, root))
    return exit_code, alerts


def _normalize_alerts(payload: Dict[str, object], root: Path) -> List[Dict[str, object]]:
    """Normalize Vale JSON output to a list of alerts."""
    alerts: List[Dict[str, object]] = []
    for path, entries in payload.items():
        if not isinstance(entries, list):
            continue
        try:
            path_obj = Path(path)
        except TypeError:
            continue
        if path_obj.is_absolute():
            rel_path = path_obj.relative_to(root).as_posix()
        else:
            rel_path = path_obj.as_posix()
        for entry in entries:
            if not isinstance(entry, dict):
                continue
            alerts.append(
                {
                    'path': rel_path,
                    'line': entry.get('Line'),
                    'check': entry.get('Check'),
                    'message': entry.get('Message') or entry.get('Description'),
                }
            )
    alerts.sort(key=lambda item: (item['path'], item.get('line') or 0, item.get('check') or ''))
    return alerts


def _load_baseline(path: Path) -> List[Dict[str, object]]:
    """Load the Vale baseline alerts."""
    if not path.exists():
        return []
    data = json.loads(path.read_text(encoding='utf-8'))
    alerts = data.get('alerts')
    if isinstance(alerts, list):
        return alerts
    return []


def _write_baseline(path: Path, alerts: List[Dict[str, object]]) -> None:
    """Write a Vale baseline file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {'version': 1, 'alerts': alerts}
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + '\n', encoding='utf-8')


def _diff_alerts(
    alerts: List[Dict[str, object]], baseline: List[Dict[str, object]]
) -> List[Dict[str, object]]:
    """Return alerts missing from the baseline."""

    def _key(item: Dict[str, object]) -> Tuple[object, ...]:
        return (item.get('path'), item.get('line'), item.get('check'), item.get('message'))

    baseline_keys = {_key(item) for item in baseline}
    return [item for item in alerts if _key(item) not in baseline_keys]


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
