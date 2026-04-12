"""Audit repo-named worktree residue and classify cleanup candidates conservatively."""

# ============================================================================
# Imports
# ============================================================================

import os
import subprocess
import tempfile
from datetime import datetime
from datetime import timedelta
from datetime import timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence

from di_effect_stdlib.config.loaders.files import write_json_document
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import prepare_cli_args
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.paths.resolution import resolve_repo_path
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
_DEFAULTS = SimpleNamespace(
    stale_age_hours=24,
    include_copilot_caches=True,
    output_json_path='var/artifacts/coordination/worktree_residue_audit.json',
    strict=False,
)

_CLASSIFICATION_RANK = {
    'protected': 0,
    'review': 1,
    'safe_to_delete': 2,
}

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Audit repo-named worktree residue and classify safe cleanup candidates.',
    add_completion=False,
)


@app.command()
def run(
    ctx: typer.Context,
    projects_root: Optional[str] = typer.Option(
        None,
        '--projects-root',
        help='Root containing sibling repo checkouts (default: parent of the current repo root).',
    ),
    temp_root: Optional[str] = typer.Option(
        None,
        '--temp-root',
        help='Temp root inspected for repo-named residue (default: platform temp dir).',
    ),
    stale_age_hours: int = typer.Option(
        _DEFAULTS.stale_age_hours,
        '--stale-age-hours',
        min=1,
        help='Minimum age before non-empty temp residue can be marked safe to delete.',
    ),
    include_copilot_caches: bool = typer.Option(
        _DEFAULTS.include_copilot_caches,
        '--include-copilot-caches/--no-include-copilot-caches',
        help='Inspect GitHub Copilot project caches under the temp root.',
    ),
    output_json_path: str = typer.Option(
        _DEFAULTS.output_json_path,
        '--output-json-path',
        help='JSON audit report path.',
    ),
    strict: bool = typer.Option(
        _DEFAULTS.strict,
        '--strict/--no-strict',
        help='Return non-zero when review candidates remain.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the worktree residue audit."""
    args = prepare_cli_args(
        ctx,
        projects_root=projects_root,
        temp_root=temp_root,
        stale_age_hours=stale_age_hours,
        include_copilot_caches=include_copilot_caches,
        output_json_path=output_json_path,
        strict=strict,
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
    """Execute the residue audit."""
    root = repo_root()
    projects_root = Path(str(args.projects_root)) if args.projects_root else root.parent
    temp_root = Path(str(args.temp_root)) if args.temp_root else Path(tempfile.gettempdir())

    worktrees = _collect_registered_worktrees(root)
    repo_family_name = _resolve_repo_family_name(root=root, worktrees=worktrees)
    process_commands = _list_process_command_lines()
    now = datetime.now(timezone.utc)

    candidates = _audit_projects_root(
        projects_root=projects_root,
        repo_name=repo_family_name,
        worktrees=worktrees,
    )
    candidates.extend(
        _audit_temp_root(
            repo_name=repo_family_name,
            temp_root=temp_root,
            stale_age_hours=int(args.stale_age_hours),
            process_commands=process_commands,
            include_copilot_caches=bool(args.include_copilot_caches),
            now=now,
        )
    )
    candidates.sort(
        key=lambda row: (
            _CLASSIFICATION_RANK.get(str(row.get('classification')), 99),
            str(row.get('scope') or ''),
            str(row.get('path') or ''),
        )
    )

    summary = _summarize_candidates(
        candidates,
        registered_worktree_count=len(worktrees),
        process_scan_available=process_commands is not None,
    )
    payload = {
        'generated_at': _utc_now(),
        'current_checkout_root': str(root),
        'current_checkout_name': root.name,
        'repo_family_name': repo_family_name,
        'projects_root': str(projects_root),
        'temp_root': str(temp_root),
        'stale_age_hours': int(args.stale_age_hours),
        'include_copilot_caches': bool(args.include_copilot_caches),
        'process_scan_available': process_commands is not None,
        'registered_worktrees': worktrees,
        'summary': summary,
        'candidates': candidates,
    }
    output_path = resolve_repo_path(root, str(args.output_json_path))
    output_path.parent.mkdir(parents=True, exist_ok=True)
    write_json_document(
        output_path,
        payload,
        indent=2,
        ensure_ascii=True,
        encoding='utf-8',
    )
    emit_line(
        'Worktree residue audit: protected={0} review={1} safe_to_delete={2} report={3}'.format(
            int(summary['protected']),
            int(summary['review']),
            int(summary['safe_to_delete']),
            output_path,
        )
    )
    if bool(args.strict) and int(summary['review']) > 0:
        return 1
    return 0


def _collect_registered_worktrees(root: Path) -> List[Dict[str, object]]:
    """Return registered worktrees from git worktree list --porcelain."""
    completed = subprocess.run(
        ['git', '-C', str(root), 'worktree', 'list', '--porcelain'],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        universal_newlines=True,
        check=False,
    )
    if completed.returncode != 0:
        raise RuntimeError(completed.stderr.strip() or 'git worktree list --porcelain failed')
    return _parse_worktree_list(completed.stdout)


def _parse_worktree_list(text: str) -> List[Dict[str, object]]:
    """Parse git worktree porcelain output."""
    rows: List[Dict[str, object]] = []
    current: Dict[str, object] = {}
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            if current:
                rows.append(current)
                current = {}
            continue
        if line.startswith('worktree '):
            if current:
                rows.append(current)
            current = {
                'path': _normalize_path(line.split(' ', 1)[1]),
                'display_path': line.split(' ', 1)[1],
            }
            continue
        if line.startswith('HEAD '):
            current['head'] = line.split(' ', 1)[1]
            continue
        if line.startswith('branch '):
            branch_ref = line.split(' ', 1)[1]
            current['branch'] = branch_ref.replace('refs/heads/', '')
            continue
        if line == 'bare':
            current['bare'] = True
            continue
        current.setdefault('extras', []).append(line)
    if current:
        rows.append(current)
    return rows


def _resolve_repo_family_name(
    *,
    root: Path,
    worktrees: Sequence[Dict[str, object]],
) -> str:
    """Resolve the repo-family prefix across task and primary worktrees."""
    for row in worktrees:
        if str(row.get('branch') or '') != 'dev':
            continue
        display_path = str(row.get('display_path') or '')
        if display_path:
            return Path(display_path).name
    return root.name


def _audit_projects_root(
    *,
    projects_root: Path,
    repo_name: str,
    worktrees: Sequence[Dict[str, object]],
) -> List[Dict[str, object]]:
    """Audit repo-named sibling directories under the projects root."""
    if not projects_root.exists():
        return []
    worktree_map = {str(row.get('path')): row for row in worktrees if row.get('path')}
    rows: List[Dict[str, object]] = []
    for child in sorted(projects_root.iterdir(), key=lambda path: path.name.lower()):
        if not child.is_dir():
            continue
        if not child.name.startswith(repo_name):
            continue
        normalized = _normalize_path(str(child))
        if normalized in worktree_map:
            worktree = worktree_map[normalized]
            rows.append(
                _candidate_row(
                    path=child,
                    scope='projects_sibling',
                    classification='protected',
                    reason_codes=['registered_worktree'],
                    recursive=False,
                    branch=str(worktree.get('branch') or ''),
                )
            )
            continue
        has_git = (child / '.git').exists()
        reason_codes = ['unregistered_git_checkout'] if has_git else ['repo_named_non_git_sibling']
        rows.append(
            _candidate_row(
                path=child,
                scope='projects_sibling',
                classification='review',
                reason_codes=reason_codes,
                recursive=False,
                has_git=has_git,
            )
        )
    return rows


def _audit_temp_root(
    *,
    repo_name: str,
    temp_root: Path,
    stale_age_hours: int,
    process_commands: Optional[Sequence[str]],
    include_copilot_caches: bool,
    now: datetime,
) -> List[Dict[str, object]]:
    """Audit repo-named temp residue under the temp root."""
    rows: List[Dict[str, object]] = []
    for item in _discover_temp_candidates(
        temp_root=temp_root,
        repo_name=repo_name,
        include_copilot_caches=include_copilot_caches,
    ):
        rows.append(
            _classify_temp_candidate(
                path=Path(str(item['path'])),
                scope=str(item['scope']),
                stale_age_hours=stale_age_hours,
                process_commands=process_commands,
                now=now,
            )
        )
    rows.sort(key=lambda row: (str(row.get('scope') or ''), str(row.get('path') or '')))
    return rows


def _discover_temp_candidates(
    *,
    temp_root: Path,
    repo_name: str,
    include_copilot_caches: bool,
) -> List[Dict[str, object]]:
    """Discover repo-named temp candidates."""
    roots = [(temp_root, 'temp_root')]
    if include_copilot_caches:
        roots.extend(
            [
                (temp_root / 'github-copilot' / 'project-context', 'copilot_project_context'),
                (temp_root / 'github-copilot' / 'project-index', 'copilot_project_index'),
            ]
        )
    seen = set()
    rows: List[Dict[str, object]] = []
    for base, scope in roots:
        if not base.exists():
            continue
        for child in sorted(base.iterdir(), key=lambda path: path.name.lower()):
            if not child.is_dir():
                continue
            if not child.name.startswith(repo_name):
                continue
            normalized = _normalize_path(str(child))
            if normalized in seen:
                continue
            seen.add(normalized)
            rows.append({'path': child, 'scope': scope})
    return rows


def _classify_temp_candidate(
    *,
    path: Path,
    scope: str,
    stale_age_hours: int,
    process_commands: Optional[Sequence[str]],
    now: datetime,
) -> Dict[str, object]:
    """Classify one temp candidate conservatively."""
    snapshot = _path_snapshot(path, recursive=True)
    latest_mtime = snapshot['latest_mtime']
    latest_dt = _parse_timestamp(latest_mtime)
    is_stale = latest_dt <= (now - timedelta(hours=stale_age_hours))
    has_git = (path / '.git').exists()
    process_referenced = None
    if process_commands is not None:
        process_referenced = _path_referenced_by_processes(
            path=path, process_commands=process_commands
        )

    reason_codes: List[str] = []
    classification = 'review'
    if int(snapshot['entry_count']) == 0:
        classification = 'safe_to_delete'
        reason_codes.append('empty_temp_directory')
    elif has_git:
        classification = 'review'
        reason_codes.append('git_metadata_present')
    elif process_referenced is True:
        classification = 'review'
        reason_codes.append('process_reference_detected')
    elif process_referenced is False and is_stale:
        classification = 'safe_to_delete'
        reason_codes.extend(['stale_temp_directory', 'no_process_reference'])
    elif process_referenced is None:
        classification = 'review'
        reason_codes.append('process_scan_unavailable')
    else:
        classification = 'review'
        reason_codes.append('recent_temp_activity')

    row = _candidate_row(
        path=path,
        scope=scope,
        classification=classification,
        reason_codes=reason_codes,
        recursive=True,
        has_git=has_git,
        process_referenced=process_referenced,
        snapshot=snapshot,
    )
    row['stale_age_hours'] = int(stale_age_hours)
    row['is_stale'] = is_stale
    return row


def _candidate_row(
    *,
    path: Path,
    scope: str,
    classification: str,
    reason_codes: Sequence[str],
    recursive: bool,
    has_git: Optional[bool] = None,
    process_referenced: Optional[bool] = None,
    branch: str = '',
    snapshot: Optional[Dict[str, object]] = None,
) -> Dict[str, object]:
    """Build one normalized candidate row."""
    snapshot = snapshot or _path_snapshot(path, recursive=recursive)
    row = {
        'path': str(path),
        'name': path.name,
        'scope': scope,
        'classification': classification,
        'reason_codes': list(reason_codes),
        'has_git': bool((path / '.git').exists()) if has_git is None else bool(has_git),
        'entry_count': int(snapshot['entry_count']),
        'bytes': int(snapshot['bytes']),
        'latest_mtime': str(snapshot['latest_mtime']),
    }
    if process_referenced is not None:
        row['process_referenced'] = bool(process_referenced)
    if branch:
        row['branch'] = branch
    return row


def _path_snapshot(path: Path, *, recursive: bool) -> Dict[str, object]:
    """Collect simple path metrics."""
    latest = path.stat().st_mtime if path.exists() else 0.0
    entry_count = 0
    total_bytes = 0

    if not path.exists():
        return {
            'entry_count': 0,
            'bytes': 0,
            'latest_mtime': _format_timestamp(latest),
        }

    if recursive:
        for current_root, dirnames, filenames in os.walk(str(path)):
            for dirname in dirnames:
                entry_count += 1
                latest = max(latest, _safe_stat_mtime(Path(current_root) / dirname))
            for filename in filenames:
                entry_count += 1
                file_path = Path(current_root) / filename
                latest = max(latest, _safe_stat_mtime(file_path))
                total_bytes += _safe_stat_size(file_path)
    else:
        for child in path.iterdir():
            entry_count += 1
            latest = max(latest, _safe_stat_mtime(child))
            if child.is_file():
                total_bytes += _safe_stat_size(child)

    return {
        'entry_count': entry_count,
        'bytes': total_bytes,
        'latest_mtime': _format_timestamp(latest),
    }


def _safe_stat_mtime(path: Path) -> float:
    """Return best-effort mtime for one path."""
    try:
        return path.stat().st_mtime
    except OSError:
        return 0.0


def _safe_stat_size(path: Path) -> int:
    """Return best-effort file size."""
    try:
        return int(path.stat().st_size)
    except OSError:
        return 0


def _list_process_command_lines() -> Optional[List[str]]:
    """Return running process command lines when available."""
    command: Sequence[str]
    if os.name == 'nt':
        command = [
            'powershell',
            '-NoProfile',
            '-Command',
            'Get-CimInstance Win32_Process | Select-Object -ExpandProperty CommandLine',
        ]
    else:
        command = ['ps', '-ax', '-o', 'command=']

    try:
        completed = subprocess.run(
            list(command),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            universal_newlines=True,
            check=False,
        )
    except OSError:
        return None
    if completed.returncode != 0:
        return None
    return [line.strip() for line in completed.stdout.splitlines() if line.strip()]


def _path_referenced_by_processes(*, path: Path, process_commands: Sequence[str]) -> bool:
    """Return true when a running command line references the path."""
    needle = _normalize_path(str(path))
    return any(needle in _normalize_path(command) for command in process_commands)


def _summarize_candidates(
    candidates: Sequence[Dict[str, object]],
    *,
    registered_worktree_count: int,
    process_scan_available: bool,
) -> Dict[str, object]:
    """Build aggregate counts."""
    summary = {
        'total': 0,
        'protected': 0,
        'review': 0,
        'safe_to_delete': 0,
        'registered_worktree_count': int(registered_worktree_count),
        'process_scan_available': bool(process_scan_available),
    }
    for row in candidates:
        summary['total'] += 1
        classification = str(row.get('classification') or 'review')
        if classification in summary:
            summary[classification] += 1
    return summary


def _normalize_path(value: str) -> str:
    """Normalize one path or command string for comparisons."""
    return os.path.normcase(os.path.normpath(str(value).replace('/', os.sep)))


def _format_timestamp(timestamp: float) -> str:
    """Format one timestamp as UTC ISO string."""
    return datetime.fromtimestamp(timestamp, tz=timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def _parse_timestamp(value: str) -> datetime:
    """Parse one UTC timestamp produced by _format_timestamp."""
    return datetime.strptime(value, '%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=timezone.utc)


def _utc_now() -> str:
    """Return UTC timestamp."""
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
