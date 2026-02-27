"""Agent coordination CLI (ACP-2)."""

# ============================================================================
# Imports
# ============================================================================

import json
import os
import re
import subprocess
import sys
import time
from contextlib import suppress
from datetime import datetime
from datetime import timezone
from functools import lru_cache
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from typing import Dict
from typing import List
from typing import Optional
from typing import Tuple

try:
    from di_effect_cli.runtime import run_app
    from di_effect_cli.runtime import typer
except ModuleNotFoundError:
    repo_root = Path(__file__).resolve().parents[2]
    sys.path.insert(0, str(repo_root))
    packages_dir = repo_root / 'packages'
    if packages_dir.is_dir():
        for entry in sorted(packages_dir.iterdir()):
            src = entry / 'src'
            if src.is_dir():
                sys.path.insert(0, str(src))
    from di_effect_cli.runtime import run_app
    from di_effect_cli.runtime import typer

# ============================================================================
# Config
# ============================================================================

STATUS_ORDER = ('now', 'next', 'blocked', 'done')
STATUS_LABELS = {
    'now': 'Now',
    'next': 'Next',
    'blocked': 'Blocked',
    'done': 'Done',
}

TASK_ID_RE = re.compile(r'^[a-z0-9][a-z0-9_-]*$')

DEFAULT_CLAIM_TTL_MIN = 120
LOCK_TTL_SECONDS = 30
LOCK_WAIT_SECONDS = 5
LOCK_POLL_SECONDS = 0.1

MIN_ENTRY_PARTS = 3
OVERLAP_PREVIEW_LIMIT = 3
PRIORITY_MIN = 0
PRIORITY_MAX = 5

DEFAULT_SCORE_CONFIG = {
    'status_weight': {
        'now': 100,
        'next': 80,
        'blocked': 20,
        'done': -1000,
    },
    'priority_weight': 20,
    'unclaimed_bonus': 10,
    'now_without_claim_bonus': 25,
    'stale_claim_bonus': 15,
    'overlap_penalty': 30,
    'missing_title_penalty': 10,
    'missing_files_penalty': 5,
    'blocked_missing_reason_penalty': 15,
    'age_minutes_weight': 0.05,
    'max_age_bonus': 30,
}

DEFAULT_GIT_CONFIG = {
    'enabled': False,
    'branch_strategy': 'agent',
    'branch_prefix': 'agents',
    'commit_message_template': '{task_id}: {title}',
    'footers': [
        'Task: {task_id}',
        'Agent: {agent_id}',
    ],
    'require_claim': True,
    'require_clean': True,
    'allow_untracked': False,
    'max_files': 15,
    'max_lines': 200,
    'sync_files_on_commit': True,
    'pre_commit_commands': [],
    'push': False,
    'remote': 'origin',
}


def _repo_root() -> Path:
    candidate = Path(__file__).resolve()
    if candidate.is_file():
        candidate = candidate.parent
    for parent in (candidate, *candidate.parents):
        if (parent / 'pyproject.toml').is_file() or (parent / '.git').exists():
            return parent
    return candidate


@lru_cache(maxsize=1)
def _paths() -> SimpleNamespace:
    root = _repo_root()
    base_dir = Path(os.environ.get('AGENTS_DIR') or (root / 'var' / 'tools' / 'agents'))
    return SimpleNamespace(
        root=root,
        base_dir=base_dir,
        events_file=base_dir / 'events.log',
        board_file=base_dir / 'board.md',
        claims_dir=base_dir / 'claims',
        lock_file=base_dir / '.lock',
        git_lock_file=base_dir / 'git.lock',
    )


# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Agent coordination CLI (ACP-2).',
    add_completion=False,
    no_args_is_help=True,
)
task_app = typer.Typer(
    help='Create or update tasks.',
    add_completion=False,
    no_args_is_help=True,
)
_ = app.add_typer(task_app, name='task')

AGENT_OPT = typer.Option(None, '--agent', '-a', help='Agent id (or set AGENT_ID).')


def _status_option(value: str) -> str:
    if value not in STATUS_ORDER:
        message = 'Status must be one of: {0}.'.format(', '.join(STATUS_ORDER))
        raise typer.BadParameter(message)
    return value


def _priority_option(value: int) -> int:
    if value < PRIORITY_MIN or value > PRIORITY_MAX:
        message = 'Priority must be between {0} and {1}.'.format(PRIORITY_MIN, PRIORITY_MAX)
        raise typer.BadParameter(message)
    return value


def _release_status_option(value: str) -> str:
    if value == 'keep':
        return value
    return _status_option(value)


def _ctx_args(ctx: typer.Context, **kwargs) -> SimpleNamespace:
    agent = None
    if ctx.obj and hasattr(ctx.obj, 'agent'):
        agent = ctx.obj.agent
    return SimpleNamespace(agent=agent, **kwargs)


@app.callback()
def _callback(ctx: typer.Context, agent: Optional[str] = AGENT_OPT) -> None:
    ctx.obj = SimpleNamespace(agent=agent)


@app.command()
def init(ctx: typer.Context) -> int:
    return _cmd_init(_ctx_args(ctx))


@task_app.command('add')
def _task_add(
    ctx: typer.Context,
    task_id: str,
    title: str,
    status: str = typer.Option('next', '--status', callback=_status_option),
    scope: str = typer.Option('', '--scope'),
    files: str = typer.Option('', '--files'),
    files_from_git: bool = typer.Option(False, '--files-from-git'),
    priority: int = typer.Option(0, '--priority', callback=_priority_option),
) -> int:
    return _cmd_task_add(
        _ctx_args(
            ctx,
            task_id=task_id,
            title=title,
            status=status,
            scope=scope,
            files=files,
            files_from_git=files_from_git,
            priority=priority,
        )
    )


@task_app.command('update')
def _task_update(
    ctx: typer.Context,
    task_id: str,
    title: str = typer.Option('', '--title'),
    scope: Optional[str] = typer.Option(None, '--scope'),
    files: str = typer.Option('', '--files'),
    files_from_git: bool = typer.Option(False, '--files-from-git'),
    priority: Optional[int] = typer.Option(None, '--priority', callback=_priority_option),
) -> int:
    return _cmd_task_update(
        _ctx_args(
            ctx,
            task_id=task_id,
            title=title,
            scope=scope,
            files=files,
            files_from_git=files_from_git,
            priority=priority,
        )
    )


@app.command()
def move(
    ctx: typer.Context,
    task_id: str,
    status: str = typer.Argument(..., callback=_status_option),
    reason: str = typer.Option('', '--reason'),
) -> int:
    return _cmd_move(_ctx_args(ctx, task_id=task_id, status=status, reason=reason))


@app.command()
def claim(
    ctx: typer.Context,
    task_id: str,
    ttl_min: int = typer.Option(DEFAULT_CLAIM_TTL_MIN, '--ttl-min'),
    force: bool = typer.Option(False, '--force'),
    sync_files: bool = typer.Option(False, '--sync-files'),
) -> int:
    return _cmd_claim(
        _ctx_args(
            ctx,
            task_id=task_id,
            ttl_min=ttl_min,
            force=force,
            sync_files=sync_files,
        )
    )


@app.command()
def release(
    ctx: typer.Context,
    task_id: str,
    status: str = typer.Option('next', '--status', callback=_status_option),
) -> int:
    return _cmd_release(_ctx_args(ctx, task_id=task_id, status=status))


@app.command()
def note(
    ctx: typer.Context,
    message: str,
    task_id: str = typer.Option('', '--task'),
) -> int:
    return _cmd_note(_ctx_args(ctx, message=message, task_id=task_id))


@app.command()
def touch(ctx: typer.Context, task_id: str) -> int:
    return _cmd_touch(_ctx_args(ctx, task_id=task_id))


@app.command()
def files(
    ctx: typer.Context,
    task_id: str = typer.Option('', '--task'),
    all_tasks: bool = typer.Option(False, '--all'),
    files: str = typer.Option('', '--files'),
    from_git: bool = typer.Option(True, '--from-git/--no-from-git'),
    force: bool = typer.Option(False, '--force'),
    quiet: bool = typer.Option(False, '--quiet'),
) -> int:
    return _cmd_files(
        _ctx_args(
            ctx,
            task_id=task_id,
            all=all_tasks,
            files=files,
            from_git=from_git,
            force=force,
            quiet=quiet,
        )
    )


@app.command()
def doctor(
    ctx: typer.Context,
    json_output: bool = typer.Option(False, '--json'),
) -> int:
    return _cmd_doctor(_ctx_args(ctx, json=json_output))


@app.command()
def focus(
    ctx: typer.Context,
    include_stale: bool = typer.Option(False, '--include-stale'),
    allow_overlap: bool = typer.Option(False, '--allow-overlap'),
    json_output: bool = typer.Option(False, '--json'),
    explain: bool = typer.Option(False, '--explain'),
    score_config: str = typer.Option('', '--score-config'),
    claim_task: bool = typer.Option(False, '--claim'),
    force: bool = typer.Option(False, '--force'),
    ttl_min: int = typer.Option(DEFAULT_CLAIM_TTL_MIN, '--ttl-min'),
) -> int:
    return _cmd_focus(
        _ctx_args(
            ctx,
            include_stale=include_stale,
            avoid_overlap=not allow_overlap,
            json=json_output,
            explain=explain,
            score_config=score_config,
            claim=claim_task,
            force=force,
            ttl_min=ttl_min,
        )
    )


@app.command()
def pulse(
    ctx: typer.Context,
    silent: bool = typer.Option(False, '--silent'),
) -> int:
    return _cmd_pulse(_ctx_args(ctx, silent=silent))


@app.command()
def sync(ctx: typer.Context) -> int:
    return _cmd_sync(_ctx_args(ctx))


@app.command()
def status(ctx: typer.Context) -> int:
    return _cmd_status(_ctx_args(ctx))


@app.command()
def watch(  # noqa: PLR0913
    ctx: typer.Context,
    interval: int = typer.Option(300, '--interval'),
    max_cycles: int = typer.Option(0, '--max-cycles'),
    pulse: bool = typer.Option(False, '--pulse'),
    doctor: bool = typer.Option(False, '--doctor'),
    focus: bool = typer.Option(False, '--focus'),
    focus_claim: bool = typer.Option(False, '--focus-claim'),
    include_stale: bool = typer.Option(False, '--include-stale'),
    allow_overlap: bool = typer.Option(False, '--allow-overlap'),
    score_config: str = typer.Option('', '--score-config'),
    force: bool = typer.Option(False, '--force'),
    ttl_min: int = typer.Option(DEFAULT_CLAIM_TTL_MIN, '--ttl-min'),
    board: bool = typer.Option(False, '--board'),
    quiet: bool = typer.Option(False, '--quiet'),
    daemon: bool = typer.Option(False, '--daemon'),
) -> int:
    return _cmd_watch(
        _ctx_args(
            ctx,
            interval=interval,
            max_cycles=max_cycles,
            pulse=pulse,
            doctor=doctor,
            focus=focus,
            focus_claim=focus_claim,
            include_stale=include_stale,
            avoid_overlap=not allow_overlap,
            score_config=score_config,
            force=force,
            ttl_min=ttl_min,
            board=board,
            quiet=quiet,
            daemon=daemon,
        )
    )


@app.command()
def autopilot(  # noqa: PLR0913
    ctx: typer.Context,
    interval: int = typer.Option(300, '--interval'),
    max_cycles: int = typer.Option(0, '--max-cycles'),
    include_stale: bool = typer.Option(False, '--include-stale'),
    allow_overlap: bool = typer.Option(False, '--allow-overlap'),
    score_config: str = typer.Option('', '--score-config'),
    force: bool = typer.Option(False, '--force'),
    ttl_min: int = typer.Option(DEFAULT_CLAIM_TTL_MIN, '--ttl-min'),
    max_claims: int = typer.Option(1, '--max-claims'),
    sync_files: bool = typer.Option(True, '--sync-files/--no-sync-files'),
    quiet: bool = typer.Option(True, '--quiet/--verbose'),
    auto_release_idle: bool = typer.Option(False, '--auto-release-idle'),
    release_after_min: int = typer.Option(240, '--release-after-min'),
    release_status: str = typer.Option('keep', '--release-status', callback=_release_status_option),
) -> int:
    return _cmd_autopilot(
        _ctx_args(
            ctx,
            interval=interval,
            max_cycles=max_cycles,
            include_stale=include_stale,
            avoid_overlap=not allow_overlap,
            score_config=score_config,
            force=force,
            ttl_min=ttl_min,
            max_claims=max_claims,
            sync_files=sync_files,
            quiet=quiet,
            auto_release_idle=auto_release_idle,
            release_after_min=release_after_min,
            release_status=release_status,
        )
    )


# ============================================================================
# Helpers
# ============================================================================


def _now_ts() -> str:
    return datetime.now(timezone.utc).isoformat(timespec='seconds').replace('+00:00', 'Z')


def _parse_ts(value: Optional[str]) -> Optional[datetime]:
    if not value:
        return None
    raw = value.strip()
    if raw.endswith('Z'):
        raw = raw[:-1] + '+00:00'
    try:
        return datetime.fromisoformat(raw)
    except ValueError:
        return None


def _load_score_config(config_path: Optional[str]) -> Dict[str, Any]:
    candidate_paths: List[Path] = []
    if config_path:
        candidate_paths.append(Path(config_path).expanduser())
    candidate_paths.append(_paths().root / '.config' / 'agents' / 'score.json')
    for path in candidate_paths:
        try:
            resolved = path.resolve()
        except OSError:
            continue
        if not resolved.is_file():
            continue
        try:
            data = json.loads(resolved.read_text(encoding='utf-8'))
        except (OSError, json.JSONDecodeError):
            continue
        return _merge_score_config(DEFAULT_SCORE_CONFIG, data)
    return dict(DEFAULT_SCORE_CONFIG)


def _merge_score_config(base: Dict[str, Any], override: Dict[str, Any]) -> Dict[str, Any]:
    merged: Dict[str, Any] = dict(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(base.get(key), dict):
            merged[key] = _merge_score_config(base[key], value)
        else:
            merged[key] = value
    return merged


def _load_git_config(config_path: Optional[str]) -> Dict[str, Any]:
    candidate_paths: List[Path] = []
    if config_path:
        candidate_paths.append(Path(config_path).expanduser())
    candidate_paths.append(_paths().root / '.config' / 'agents' / 'git.json')
    for path in candidate_paths:
        try:
            resolved = path.resolve()
        except OSError:
            continue
        if not resolved.is_file():
            continue
        try:
            data = json.loads(resolved.read_text(encoding='utf-8'))
        except (OSError, json.JSONDecodeError):
            continue
        return _merge_score_config(DEFAULT_GIT_CONFIG, data)
    return dict(DEFAULT_GIT_CONFIG)


def _safe_format_value(value: object) -> str:
    text = str(value)
    return text.replace('{', '{{').replace('}', '}}')


def _ensure_layout() -> None:
    paths = _paths()
    paths.base_dir.mkdir(parents=True, exist_ok=True)
    paths.claims_dir.mkdir(parents=True, exist_ok=True)
    if not paths.events_file.exists():
        paths.events_file.write_text('', encoding='utf-8')


def _fail(message: str, code: int = 1) -> int:
    print(message, file=sys.stderr)
    return code


def _validate_task_id(task_id: str) -> Optional[str]:
    if not TASK_ID_RE.match(task_id):
        return 'Invalid task id. Use lowercase letters, digits, dash, or underscore.'
    return None


class _FileLock:
    def __init__(self, path: Path, timeout: int = LOCK_WAIT_SECONDS) -> None:
        self._path = path
        self._timeout = timeout
        self._acquired = False

    def __enter__(self):
        self.acquire()
        return self

    def __exit__(self, exc_type, exc, tb):
        self.release()

    def acquire(self) -> None:
        deadline = time.time() + self._timeout
        while True:
            try:
                fd = os.open(str(self._path), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            except FileExistsError:
                if time.time() > deadline:
                    raise TimeoutError('Lock timeout') from None
                if _lock_is_stale(self._path):
                    with suppress(OSError):
                        os.unlink(str(self._path))
                time.sleep(LOCK_POLL_SECONDS)
                continue
            with os.fdopen(fd, 'w', encoding='ascii') as handle:
                payload = {'pid': os.getpid(), 'ts': _now_ts()}
                handle.write(json.dumps(payload, ensure_ascii=True) + '\n')
            self._acquired = True
            return

    def release(self) -> None:
        if not self._acquired:
            return
        with suppress(OSError):
            os.unlink(str(self._path))
        self._acquired = False


def _lock_is_stale(path: Path) -> bool:
    try:
        age = time.time() - path.stat().st_mtime
    except FileNotFoundError:
        return False
    return age > LOCK_TTL_SECONDS


def _append_event(event: Dict) -> None:
    _ensure_layout()
    event.setdefault('ts', _now_ts())
    paths = _paths()
    with _FileLock(paths.lock_file), paths.events_file.open('a', encoding='utf-8') as handle:
        handle.write(json.dumps(event, ensure_ascii=True, separators=(',', ':')) + '\n')


def _load_events() -> List[Dict]:
    paths = _paths()
    if not paths.events_file.exists():
        return []
    events: List[Dict] = []
    for raw in paths.events_file.read_text(encoding='utf-8').splitlines():
        line = raw.strip()
        if not line:
            continue
        try:
            events.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return events


def _normalize_files(value) -> List[str]:
    if not value:
        return []
    if isinstance(value, list):
        return [_normalize_file_entry(item) for item in value if _normalize_file_entry(item)]
    text = str(value)
    return [_normalize_file_entry(item) for item in text.split(',') if _normalize_file_entry(item)]


def _normalize_file_entry(value) -> str:
    return str(value).strip().replace('\\', '/')


def _merge_files(*values: List[str]) -> List[str]:
    merged: List[str] = []
    seen = set()
    for items in values:
        for item in items:
            if not item:
                continue
            if item in seen:
                continue
            seen.add(item)
            merged.append(item)
    return merged


def _git_status_files() -> List[str]:
    try:
        result = subprocess.run(
            ['git', 'status', '--porcelain', '-z'],
            cwd=str(_paths().root),
            capture_output=True,
            text=True,
            check=False,
        )
    except (OSError, ValueError):
        return []
    if result.returncode != 0:
        return []
    data = result.stdout
    if not data:
        return []
    files: List[str] = []
    parts = data.split('\x00')
    idx = 0
    while idx < len(parts):
        entry = parts[idx]
        idx += 1
        if not entry:
            continue
        if len(entry) < MIN_ENTRY_PARTS:
            continue
        status = entry[:2]
        payload = entry[3:]
        if ('R' in status or 'C' in status) and idx < len(parts) and parts[idx]:
            payload = parts[idx]
            idx += 1
        normalized = _normalize_file_entry(payload)
        if normalized:
            files.append(normalized)
    return files


def _task_entry(task_id: str) -> Dict:
    return {
        'id': task_id,
        'title': 'UNDEFINED',
        'status': 'next',
        'scope': '',
        'files': [],
        'reason': '',
        'priority': 0,
        'updated': None,
        'last_agent': None,
    }


def _apply_task_fields(task: Dict, event: Dict) -> None:
    if 'title' in event and event.get('title'):
        task['title'] = str(event['title'])
    if 'scope' in event:
        task['scope'] = str(event.get('scope') or '')
    if 'files' in event:
        task['files'] = _normalize_files(event.get('files'))
    if 'status' in event and event.get('status') in STATUS_ORDER:
        task['status'] = event['status']
    if 'reason' in event:
        task['reason'] = str(event.get('reason') or '')
    if 'priority' in event:
        try:
            task['priority'] = int(event.get('priority') or 0)
        except (TypeError, ValueError):
            task['priority'] = 0


def _build_state(  # noqa: C901
    events: List[Dict],
) -> Tuple[Dict[str, Dict], List[Dict]]:
    tasks: Dict[str, Dict] = {}
    notes: List[Dict] = []
    for event in events:
        event_type = event.get('type')
        task_id = event.get('task_id')
        if event_type == 'task.add':
            if not task_id:
                continue
            task = tasks.get(task_id, _task_entry(task_id))
            _apply_task_fields(task, event)
            task['updated'] = event.get('ts')
            task['last_agent'] = event.get('agent')
            tasks[task_id] = task
            continue
        if event_type == 'task.update':
            if not task_id:
                continue
            task = tasks.get(task_id, _task_entry(task_id))
            _apply_task_fields(task, event)
            task['updated'] = event.get('ts')
            task['last_agent'] = event.get('agent')
            tasks[task_id] = task
            continue
        if event_type == 'task.move':
            if not task_id:
                continue
            task = tasks.get(task_id, _task_entry(task_id))
            _apply_task_fields(task, event)
            task['updated'] = event.get('ts')
            task['last_agent'] = event.get('agent')
            tasks[task_id] = task
            continue
        if event_type == 'claim':
            if not task_id:
                continue
            task = tasks.get(task_id, _task_entry(task_id))
            task['status'] = 'now'
            task['updated'] = event.get('ts')
            task['last_agent'] = event.get('agent')
            tasks[task_id] = task
            continue
        if event_type == 'release':
            if not task_id:
                continue
            task = tasks.get(task_id, _task_entry(task_id))
            if event.get('status') in STATUS_ORDER:
                task['status'] = event['status']
            task['updated'] = event.get('ts')
            task['last_agent'] = event.get('agent')
            tasks[task_id] = task
            continue
        if event_type == 'note':
            notes.append(event)
            continue
    return tasks, notes


def _task_exists(task_id: str) -> bool:
    tasks, _ = _build_state(_load_events())
    return task_id in tasks


def _read_json(path: Path) -> Optional[Dict]:
    try:
        return json.loads(path.read_text(encoding='utf-8'))
    except (OSError, json.JSONDecodeError):
        return None


def _load_claims() -> Dict[str, Dict]:
    claims: Dict[str, Dict] = {}
    claims_dir = _paths().claims_dir
    if not claims_dir.exists():
        return claims
    for path in sorted(claims_dir.glob('*.lock')):
        data = _read_json(path) or {}
        task_id = data.get('task_id') or path.stem
        agent = data.get('agent') or 'unknown'
        ttl = int(data.get('ttl_minutes') or DEFAULT_CLAIM_TTL_MIN)
        try:
            age = int(time.time() - path.stat().st_mtime)
        except OSError:
            age = 0
        stale = age > ttl * 60
        claims[task_id] = {
            'task_id': task_id,
            'agent': agent,
            'ttl_minutes': ttl,
            'age_seconds': age,
            'stale': stale,
            'path': path,
        }
    return claims


def _claims_for_agent(agent_id: str, claims: Dict[str, Dict]) -> List[Dict]:
    return [claim for claim in claims.values() if claim.get('agent') == agent_id]


def _status_counts(tasks: Dict[str, Dict]) -> Dict[str, int]:
    counts = dict.fromkeys(STATUS_ORDER, 0)
    for task in tasks.values():
        status = task.get('status') or 'next'
        if status not in counts:
            continue
        counts[status] += 1
    return counts


def _analyze_state(  # noqa: C901
    tasks: Dict[str, Dict],
    claims: Dict[str, Dict],
) -> Dict[str, List[str]]:
    warnings: List[str] = []
    suggestions: List[str] = []
    file_map: Dict[str, List[str]] = {}
    for task in sorted(tasks.values(), key=lambda item: item['id']):
        task_id = task['id']
        status = task.get('status')
        title = task.get('title')
        claim = claims.get(task_id)
        if title == 'UNDEFINED':
            warnings.append('Task {0} has no title.'.format(task_id))
        if status == 'now' and not claim:
            warnings.append('Task {0} is in now without a claim.'.format(task_id))
            suggestions.append('Claim {0} (now without claim).'.format(task_id))
        if status == 'blocked' and not task.get('reason'):
            warnings.append('Task {0} is blocked without a reason.'.format(task_id))
        if claim and status != 'now':
            warnings.append('Task {0} has a claim but status is {1}.'.format(task_id, status))
        if status == 'next' and not claim:
            suggestions.append('Claim {0} (next unclaimed).'.format(task_id))
        if status != 'done':
            for file_path in task.get('files') or []:
                if not file_path:
                    continue
                file_map.setdefault(file_path, []).append(task_id)
    for task_id, claim in sorted(claims.items(), key=lambda item: item[0]):
        if claim.get('stale'):
            warnings.append('Claim for {0} is stale (agent: {1}).'.format(task_id, claim['agent']))
            suggestions.append('Take over stale claim {0} with --force.'.format(task_id))
        if task_id not in tasks:
            warnings.append('Claim {0} has no matching task.'.format(task_id))
    for file_path, task_ids in sorted(file_map.items()):
        if len(task_ids) > 1:
            warnings.append(
                'File overlap {0} in tasks: {1}.'.format(
                    file_path,
                    ', '.join(task_ids),
                )
            )
    return {'warnings': warnings, 'suggestions': suggestions}


def _select_candidate(
    tasks: Dict[str, Dict],
    claims: Dict[str, Dict],
    include_stale: bool,
    avoid_overlap: bool,
    score_config: Dict[str, Any],
) -> Optional[Dict]:
    active_files = set()
    for task_id, claim in claims.items():
        if claim.get('stale'):
            continue
        task = tasks.get(task_id)
        if not task:
            continue
        for file_path in task.get('files') or []:
            if file_path:
                active_files.add(file_path)
    now = datetime.now(timezone.utc)
    candidates: List[Dict] = []
    for task in tasks.values():
        scored = _score_task(
            task=task,
            claim=claims.get(task['id']),
            include_stale=include_stale,
            avoid_overlap=avoid_overlap,
            active_files=active_files,
            score_config=score_config,
            now=now,
        )
        if not scored:
            continue
        candidates.append(scored)
    if not candidates:
        return None
    candidates.sort(key=lambda item: (-item['score'], item['task_id']))
    return candidates[0]


def _score_task(  # noqa: C901, PLR0912
    *,
    task: Dict[str, Any],
    claim: Optional[Dict[str, Any]],
    include_stale: bool,
    avoid_overlap: bool,
    active_files: set,
    score_config: Dict[str, Any],
    now: datetime,
) -> Optional[Dict[str, Any]]:
    status = task.get('status') or 'next'
    if status == 'done':
        return None
    if claim and not claim.get('stale'):
        return None
    if claim and claim.get('stale') and not include_stale:
        return None
    if not claim and status not in ('now', 'next', 'blocked'):
        return None

    overlap_files: List[str] = []
    if avoid_overlap:
        for file_path in task.get('files') or []:
            if file_path and file_path in active_files:
                overlap_files.append(file_path)

    reasons: List[str] = []
    score = float(score_config.get('status_weight', {}).get(status, 0))
    reasons.append('status {0}'.format(status))

    if not claim:
        score += float(score_config.get('unclaimed_bonus', 0))
        reasons.append('unclaimed bonus')
        if status == 'now':
            score += float(score_config.get('now_without_claim_bonus', 0))
            reasons.append('now without claim bonus')
    if claim and claim.get('stale'):
        score += float(score_config.get('stale_claim_bonus', 0))
        reasons.append('stale claim bonus')

    if overlap_files:
        penalty = float(score_config.get('overlap_penalty', 0)) * len(overlap_files)
        score -= penalty
        reasons.append('overlap penalty')

    priority_value = 0
    try:
        priority_value = int(task.get('priority') or 0)
    except (TypeError, ValueError):
        priority_value = 0
    if priority_value:
        score += priority_value * float(score_config.get('priority_weight', 0))
        reasons.append('priority weight')

    if task.get('title') == 'UNDEFINED':
        score -= float(score_config.get('missing_title_penalty', 0))
        reasons.append('missing title penalty')

    if not (task.get('files') or []):
        score -= float(score_config.get('missing_files_penalty', 0))
        reasons.append('missing files penalty')

    if status == 'blocked' and not task.get('reason'):
        score -= float(score_config.get('blocked_missing_reason_penalty', 0))
        reasons.append('blocked missing reason penalty')

    updated = _parse_ts(task.get('updated'))
    if updated:
        age_min = max(0.0, (now - updated).total_seconds() / 60.0)
        age_bonus = min(
            float(score_config.get('max_age_bonus', 0)),
            age_min * float(score_config.get('age_minutes_weight', 0)),
        )
        if age_bonus:
            score += age_bonus
            reasons.append('age bonus')

    return {
        'task_id': task['id'],
        'score': round(score, 2),
        'reasons': reasons,
        'stale': bool(claim and claim.get('stale')),
        'overlap': overlap_files,
        'status': status,
    }


def _touch_claim_file(path: Path) -> None:
    data = _read_json(path) or {}
    data['touched'] = _now_ts()
    path.write_text(json.dumps(data, ensure_ascii=True, indent=2) + '\n', encoding='utf-8')
    with suppress(OSError):
        os.utime(str(path), None)


def _render_task_line(task: Dict, claim: Optional[Dict]) -> str:
    meta: List[str] = []
    if claim:
        meta.append('agent: {0}'.format(claim['agent']))
        meta.append('claim: {0}'.format('stale' if claim['stale'] else 'active'))
    elif task.get('status') == 'now':
        meta.append('claim: none')
    if task.get('scope'):
        meta.append('scope: {0}'.format(task['scope']))
    if task.get('priority'):
        meta.append('priority: {0}'.format(task['priority']))
    if task.get('status') == 'blocked' and task.get('reason'):
        meta.append('reason: {0}'.format(task['reason']))
    files = task.get('files') or []
    if files:
        meta.append('files: {0}'.format(', '.join(files)))
    line = '- [{0}] {1}'.format(task['id'], task['title'])
    if meta:
        line += ' ({0})'.format(', '.join(meta))
    return line


def _render_notes(notes: List[Dict]) -> List[str]:
    if not notes:
        return ['- (empty)']
    tail = notes[-5:]
    lines: List[str] = []
    for note in tail:
        ts = note.get('ts') or ''
        agent = note.get('agent') or 'unknown'
        task_id = note.get('task_id')
        message = note.get('message') or ''
        prefix = '[{0}] '.format(task_id) if task_id else ''
        lines.append('- {0} {1} {2}{3}'.format(ts, agent, prefix, message).strip())
    return lines


def _sync_board() -> None:
    _ensure_layout()
    events = _load_events()
    tasks, notes = _build_state(events)
    claims = _load_claims()
    paths = _paths()
    lines: List[str] = []
    lines.append('# Agent Board (ACP-2)')
    lines.append('Last updated: {0} UTC'.format(_now_ts().replace('Z', '')))
    for status in STATUS_ORDER:
        lines.append('')
        lines.append('## {0}'.format(STATUS_LABELS[status]))
        bucket = [task for task in tasks.values() if task.get('status') == status]
        bucket.sort(key=lambda item: item['id'])
        if not bucket:
            lines.append('- (empty)')
            continue
        for task in bucket:
            claim = claims.get(task['id'])
            lines.append(_render_task_line(task, claim))
    untracked = [claim for task_id, claim in claims.items() if task_id not in tasks]
    lines.append('')
    lines.append('## Notes')
    if untracked:
        lines.append(
            '- Untracked claims detected: {0}'.format(
                ', '.join(sorted([c['task_id'] for c in untracked]))
            )
        )
    lines.extend(_render_notes(notes))
    paths.board_file.write_text('\n'.join(lines) + '\n', encoding='utf-8')


def _get_agent_id(args) -> Optional[str]:
    return args.agent or os.environ.get('AGENT_ID')


def _cmd_init(_args) -> int:
    _ensure_layout()
    _sync_board()
    return 0


def _cmd_task_add(args) -> int:
    error = _validate_task_id(args.task_id)
    if error:
        return _fail(error)
    agent_id = _get_agent_id(args)
    if not agent_id:
        return _fail('Missing agent id. Set AGENT_ID or pass --agent.')
    tasks, _ = _build_state(_load_events())
    if args.task_id in tasks:
        return _fail('Task already exists. Use task update instead.')
    files = _normalize_files(args.files)
    if args.files_from_git:
        files = _merge_files(files, _git_status_files())
    event = {
        'type': 'task.add',
        'agent': agent_id,
        'task_id': args.task_id,
        'title': args.title,
        'status': args.status,
        'scope': args.scope,
        'priority': args.priority,
        'files': files,
    }
    _append_event(event)
    _sync_board()
    return 0


def _cmd_task_update(args) -> int:  # noqa: C901
    error = _validate_task_id(args.task_id)
    if error:
        return _fail(error)
    agent_id = _get_agent_id(args)
    if not agent_id:
        return _fail('Missing agent id. Set AGENT_ID or pass --agent.')
    if not _task_exists(args.task_id):
        return _fail('Task not found. Use task add first.')
    files: List[str] = []
    files_changed = False
    if args.files_from_git:
        files = _merge_files(files, _git_status_files())
        files_changed = True
    if args.files:
        files = _merge_files(files, _normalize_files(args.files))
        files_changed = True
    if not (args.title or args.scope or files_changed or args.priority is not None):
        return _fail('No updates provided. Use --title, --scope, or --files.')
    event = {
        'type': 'task.update',
        'agent': agent_id,
        'task_id': args.task_id,
    }
    if args.title:
        event['title'] = args.title
    if args.scope is not None:
        event['scope'] = args.scope
    if args.priority is not None:
        event['priority'] = args.priority
    if files_changed:
        event['files'] = files
    _append_event(event)
    _sync_board()
    return 0


def _cmd_move(args) -> int:
    error = _validate_task_id(args.task_id)
    if error:
        return _fail(error)
    agent_id = _get_agent_id(args)
    if not agent_id:
        return _fail('Missing agent id. Set AGENT_ID or pass --agent.')
    if not _task_exists(args.task_id):
        return _fail('Task not found. Use task add first.')
    event = {
        'type': 'task.move',
        'agent': agent_id,
        'task_id': args.task_id,
        'status': args.status,
    }
    if args.reason:
        event['reason'] = args.reason
    _append_event(event)
    _sync_board()
    return 0


def _claim_task(task_id: str, agent_id: str, ttl_min: int, force: bool) -> int:
    _ensure_layout()
    claim_path = _paths().claims_dir / '{0}.lock'.format(task_id)
    if claim_path.exists():
        data = _read_json(claim_path) or {}
        if not force:
            return _fail('Task already claimed. Use --force only for stale claims.')
        if not _claim_is_stale(claim_path, data):
            return _fail('Claim is active. Takeover allowed only for stale claims.')
        try:
            claim_path.unlink()
        except OSError:
            return _fail('Failed to remove stale claim.')
    claim = {
        'task_id': task_id,
        'agent': agent_id,
        'created': _now_ts(),
        'touched': _now_ts(),
        'ttl_minutes': ttl_min,
    }
    try:
        with claim_path.open('x', encoding='utf-8') as handle:
            handle.write(json.dumps(claim, ensure_ascii=True, indent=2) + '\n')
    except FileExistsError:
        return _fail('Task already claimed.')
    _append_event(
        {
            'type': 'claim',
            'agent': agent_id,
            'task_id': task_id,
            'ttl_minutes': ttl_min,
        }
    )
    _sync_board()
    return 0


def _release_task(task_id: str, agent_id: str, status: str) -> int:
    claim_path = _paths().claims_dir / '{0}.lock'.format(task_id)
    if not claim_path.exists():
        return _fail('Claim not found.')
    try:
        claim_path.unlink()
    except OSError:
        return _fail('Failed to release claim.')
    event = {
        'type': 'release',
        'agent': agent_id,
        'task_id': task_id,
        'status': status,
    }
    _append_event(event)
    _sync_board()
    return 0


def _cmd_claim(args) -> int:
    error = _validate_task_id(args.task_id)
    if error:
        return _fail(error)
    agent_id = _get_agent_id(args)
    if not agent_id:
        return _fail('Missing agent id. Set AGENT_ID or pass --agent.')
    if not _task_exists(args.task_id):
        return _fail('Task not found. Use task add first.')
    result = _claim_task(args.task_id, agent_id, args.ttl_min, args.force)
    if result != 0 or not args.sync_files:
        return result
    files = _git_status_files()
    if not files:
        print('No git status files found for sync.')
        return result
    event = {
        'type': 'task.update',
        'agent': agent_id,
        'task_id': args.task_id,
        'files': files,
    }
    _append_event(event)
    _sync_board()
    return result


def _cmd_release(args) -> int:
    error = _validate_task_id(args.task_id)
    if error:
        return _fail(error)
    agent_id = _get_agent_id(args)
    if not agent_id:
        return _fail('Missing agent id. Set AGENT_ID or pass --agent.')
    return _release_task(args.task_id, agent_id, args.status)


def _cmd_note(args) -> int:
    agent_id = _get_agent_id(args)
    if not agent_id:
        return _fail('Missing agent id. Set AGENT_ID or pass --agent.')
    event = {
        'type': 'note',
        'agent': agent_id,
        'message': args.message,
    }
    if args.task_id:
        event['task_id'] = args.task_id
    _append_event(event)
    _sync_board()
    return 0


def _cmd_touch(args) -> int:
    error = _validate_task_id(args.task_id)
    if error:
        return _fail(error)
    claim_path = _paths().claims_dir / '{0}.lock'.format(args.task_id)
    if not claim_path.exists():
        return _fail('Claim not found.')
    try:
        _touch_claim_file(claim_path)
    except OSError:
        return _fail('Failed to touch claim.')
    _append_event(
        {
            'type': 'note',
            'agent': _get_agent_id(args) or 'unknown',
            'task_id': args.task_id,
            'message': 'touched claim',
        }
    )
    _sync_board()
    return 0


def _cmd_files(args) -> int:  # noqa: C901, PLR0911
    agent_id = _get_agent_id(args)
    if not agent_id:
        return _fail('Missing agent id. Set AGENT_ID or pass --agent.')
    tasks, _ = _build_state(_load_events())
    claims = _load_claims()
    target_task_ids: List[str] = []
    if args.task_id:
        target_task_ids = [args.task_id]
    else:
        agent_claims = _claims_for_agent(agent_id, claims)
        if not agent_claims:
            return _fail('No claims found for agent {0}.'.format(agent_id))
        if not args.all and len(agent_claims) > 1:
            summary = ', '.join(sorted([claim['task_id'] for claim in agent_claims]))
            return _fail('Multiple claims found. Use --task or --all. Claims: {0}'.format(summary))
        target_task_ids = [claim['task_id'] for claim in agent_claims]
    if args.from_git and len(target_task_ids) > 1:
        return _fail('Refusing to apply git status files to multiple tasks. Use --task.')
    updated = 0
    for task_id in target_task_ids:
        error = _validate_task_id(task_id)
        if error:
            return _fail(error)
        if task_id not in tasks:
            return _fail('Task {0} not found. Use task add first.'.format(task_id))
        claim = claims.get(task_id)
        if claim and claim.get('agent') != agent_id and not args.force:
            return _fail(
                'Task {0} is claimed by {1}. Use --force to proceed.'.format(
                    task_id,
                    claim.get('agent'),
                )
            )
        if claim and claim.get('stale') and not args.force:
            return _fail('Claim for {0} is stale. Use --force to proceed.'.format(task_id))
        files = _normalize_files(args.files)
        if args.from_git:
            files = _merge_files(files, _git_status_files())
        if not files:
            return _fail('No files to record. Provide --files or use --from-git.')
        existing = tasks[task_id].get('files') or []
        files = _merge_files(existing, files)
        event = {
            'type': 'task.update',
            'agent': agent_id,
            'task_id': task_id,
            'files': files,
        }
        _append_event(event)
        updated += 1
    _sync_board()
    if not args.quiet:
        print('Updated files for {0} task(s).'.format(updated))
    return 0


def _cmd_sync(_args) -> int:
    _sync_board()
    return 0


def _cmd_status(_args) -> int:
    _sync_board()
    board_file = _paths().board_file
    if board_file.exists():
        print(board_file.read_text(encoding='utf-8'))
    return 0


def _cmd_doctor(args) -> int:
    _sync_board()
    tasks, _ = _build_state(_load_events())
    claims = _load_claims()
    counts = _status_counts(tasks)
    analysis = _analyze_state(tasks, claims)
    if args.json:
        payload = {
            'summary': {
                'total': sum(counts.values()),
                'now': counts['now'],
                'next': counts['next'],
                'blocked': counts['blocked'],
                'done': counts['done'],
                'claims': len(claims),
                'stale_claims': len([c for c in claims.values() if c.get('stale')]),
            },
            'warnings': analysis['warnings'],
            'suggestions': analysis['suggestions'],
        }
        print(json.dumps(payload, ensure_ascii=True, indent=2))
        return 0

    print('Summary')
    print('- tasks: {0}'.format(sum(counts.values())))
    print('- now: {0}'.format(counts['now']))
    print('- next: {0}'.format(counts['next']))
    print('- blocked: {0}'.format(counts['blocked']))
    print('- done: {0}'.format(counts['done']))
    print(
        '- claims: {0} (stale: {1})'.format(
            len(claims),
            len([c for c in claims.values() if c.get('stale')]),
        )
    )
    print('Warnings')
    if analysis['warnings']:
        for line in analysis['warnings'][:10]:
            print('- {0}'.format(line))
    else:
        print('- (none)')
    print('Suggestions')
    if analysis['suggestions']:
        for line in analysis['suggestions'][:10]:
            print('- {0}'.format(line))
    else:
        print('- (none)')
    return 0


def _cmd_focus(args) -> int:  # noqa: C901
    tasks, _ = _build_state(_load_events())
    if not tasks:
        print('No tasks available.')
        return 1
    claims = _load_claims()
    score_config = _load_score_config(args.score_config)
    candidate = _select_candidate(
        tasks,
        claims,
        include_stale=args.include_stale,
        avoid_overlap=args.avoid_overlap,
        score_config=score_config,
    )
    if not candidate:
        print('No eligible tasks found.')
        return 1
    overlap = candidate.get('overlap') or []
    if args.json:
        payload = dict(candidate)
        payload['claimed'] = False
    else:
        summary = 'score {0}'.format(candidate['score'])
        if overlap:
            preview = ', '.join(overlap[:OVERLAP_PREVIEW_LIMIT])
            if len(overlap) > OVERLAP_PREVIEW_LIMIT:
                preview = '{0}, ...'.format(preview)
            summary = '{0}; overlap: {1}'.format(summary, preview)
        print('Recommended: {0} ({1})'.format(candidate['task_id'], summary))
        if args.explain:
            for reason in candidate.get('reasons') or []:
                print('- {0}'.format(reason))
    if not args.claim:
        if args.json:
            print(json.dumps(payload, ensure_ascii=True, indent=2))
        return 0
    agent_id = _get_agent_id(args)
    if not agent_id:
        return _fail('Missing agent id. Set AGENT_ID or pass --agent.')
    if candidate['stale'] and not args.force:
        return _fail('Recommended task has a stale claim. Use --force to take over.')
    result = _claim_task(candidate['task_id'], agent_id, args.ttl_min, args.force)
    if args.json:
        payload['claimed'] = result == 0
        print(json.dumps(payload, ensure_ascii=True, indent=2))
    return result


def _cmd_pulse(args) -> int:
    agent_id = _get_agent_id(args)
    if not agent_id:
        return _fail('Missing agent id. Set AGENT_ID or pass --agent.')
    return _pulse_agent(agent_id, silent=args.silent, quiet=False)


def _pulse_agent(agent_id: str, silent: bool, quiet: bool = False) -> int:
    claims = _load_claims()
    touched: List[str] = []
    for claim in claims.values():
        if claim.get('agent') != agent_id:
            continue
        path = claim['path']
        try:
            _touch_claim_file(path)
        except OSError:
            continue
        touched.append(claim['task_id'])
    if not touched:
        if not quiet:
            print('No claims found for agent {0}.'.format(agent_id))
        return 0
    if not silent:
        _append_event(
            {
                'type': 'note',
                'agent': agent_id,
                'message': 'pulse: {0}'.format(', '.join(sorted(touched))),
            }
        )
    _sync_board()
    return 0


def _cmd_watch(args) -> int:  # noqa: C901, PLR0912
    interval = max(1, int(args.interval))
    agent_id = _get_agent_id(args)
    quiet = args.quiet or args.daemon
    pulse_enabled = args.pulse
    doctor_enabled = args.doctor
    focus_enabled = args.focus
    board_enabled = args.board
    if args.daemon and not (pulse_enabled or doctor_enabled or focus_enabled or board_enabled):
        pulse_enabled = True
        doctor_enabled = True
    if (args.pulse or args.focus_claim) and not agent_id:
        return _fail('Missing agent id. Set AGENT_ID or pass --agent.')
    cycles = 0
    try:
        while True:
            if pulse_enabled and agent_id:
                _pulse_agent(agent_id, silent=True, quiet=quiet)
            if doctor_enabled:
                if quiet:
                    tasks, _ = _build_state(_load_events())
                    claims = _load_claims()
                    analysis = _analyze_state(tasks, claims)
                    for line in analysis['warnings'][:10]:
                        print('WARN: {0}'.format(line))
                else:
                    _cmd_doctor(SimpleNamespace(json=False))
            if focus_enabled:
                if quiet:
                    tasks, _ = _build_state(_load_events())
                    claims = _load_claims()
                    score_config = _load_score_config(args.score_config)
                    candidate = _select_candidate(
                        tasks,
                        claims,
                        include_stale=args.include_stale,
                        avoid_overlap=args.avoid_overlap,
                        score_config=score_config,
                    )
                    if candidate and args.focus_claim:
                        if candidate['stale'] and not args.force:
                            return _fail(
                                'Recommended task has a stale claim. Use --force to take over.'
                            )
                        if not agent_id:
                            return _fail('Missing agent id. Set AGENT_ID or pass --agent.')
                        _claim_task(candidate['task_id'], agent_id, args.ttl_min, args.force)
                else:
                    focus_args = SimpleNamespace(
                        include_stale=args.include_stale,
                        avoid_overlap=args.avoid_overlap,
                        json=False,
                        explain=False,
                        score_config=args.score_config,
                        claim=args.focus_claim,
                        force=args.force,
                        ttl_min=args.ttl_min,
                        agent=agent_id,
                    )
                    _cmd_focus(focus_args)
            if board_enabled:
                _sync_board()
                board_file = _paths().board_file
                if board_file.exists() and not quiet:
                    print(board_file.read_text(encoding='utf-8'))
            cycles += 1
            if args.max_cycles and cycles >= args.max_cycles:
                break
            time.sleep(interval)
    except KeyboardInterrupt:
        return 0
    return 0


def _cmd_autopilot(args) -> int:  # noqa: C901, PLR0912, PLR0915
    interval = max(1, int(args.interval))
    agent_id = _get_agent_id(args)
    if not agent_id:
        return _fail('Missing agent id. Set AGENT_ID or pass --agent.')
    max_claims = max(1, int(args.max_claims))
    quiet = args.quiet
    cycles = 0
    try:
        while True:
            tasks, _ = _build_state(_load_events())
            claims = _load_claims()
            agent_claims = _claims_for_agent(agent_id, claims)

            if len(agent_claims) < max_claims:
                score_config = _load_score_config(args.score_config)
                candidate = _select_candidate(
                    tasks,
                    claims,
                    include_stale=args.include_stale,
                    avoid_overlap=args.avoid_overlap,
                    score_config=score_config,
                )
                if candidate:
                    if candidate['stale'] and not args.force:
                        if not quiet:
                            print(
                                'Skipped stale claim without --force: {0}'.format(
                                    candidate['task_id']
                                )
                            )
                    else:
                        _claim_task(candidate['task_id'], agent_id, args.ttl_min, args.force)
                elif not quiet:
                    print('No eligible tasks found.')

            _pulse_agent(agent_id, silent=True, quiet=quiet)

            git_files: List[str] = []
            if args.sync_files or args.auto_release_idle:
                git_files = _git_status_files()
            git_clean = not git_files

            if args.sync_files and git_files:
                agent_claims = _claims_for_agent(agent_id, _load_claims())
                if len(agent_claims) == 1:
                    _cmd_files(
                        SimpleNamespace(
                            agent=agent_id,
                            task_id=agent_claims[0]['task_id'],
                            all=False,
                            files='',
                            from_git=True,
                            force=args.force,
                            quiet=True,
                        )
                    )
                elif len(agent_claims) > 1 and not quiet:
                    print('Skipping sync-files with multiple claims.')

            if args.auto_release_idle and git_clean:
                current_tasks, _ = _build_state(_load_events())
                current_claims = _load_claims()
                now = datetime.now(timezone.utc)
                for claim in _claims_for_agent(agent_id, current_claims):
                    task = current_tasks.get(claim['task_id'])
                    if not task:
                        continue
                    updated = _parse_ts(task.get('updated'))
                    if not updated:
                        continue
                    age_min = (now - updated).total_seconds() / 60.0
                    if age_min < args.release_after_min:
                        continue
                    status = task.get('status') or 'next'
                    if args.release_status != 'keep':
                        status = args.release_status
                    _release_task(task['id'], agent_id, status)
                    _append_event(
                        {
                            'type': 'note',
                            'agent': agent_id,
                            'task_id': task['id'],
                            'message': 'auto-release idle ({0:.0f}m)'.format(age_min),
                        }
                    )
                    if not quiet:
                        print('Auto-released idle task {0}.'.format(task['id']))

            if quiet:
                current_tasks, _ = _build_state(_load_events())
                current_claims = _load_claims()
                analysis = _analyze_state(current_tasks, current_claims)
                for line in analysis['warnings'][:10]:
                    print('WARN: {0}'.format(line))
            else:
                _cmd_doctor(SimpleNamespace(json=False))

            cycles += 1
            if args.max_cycles and cycles >= args.max_cycles:
                break
            time.sleep(interval)
    except KeyboardInterrupt:
        return 0
    return 0


def _claim_is_stale(path: Path, data: Dict) -> bool:
    ttl = int(data.get('ttl_minutes') or DEFAULT_CLAIM_TTL_MIN)
    try:
        age = time.time() - path.stat().st_mtime
    except OSError:
        return False
    return age > ttl * 60


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
