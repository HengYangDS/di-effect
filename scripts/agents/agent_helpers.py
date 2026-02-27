"""ACP-2 helper utilities."""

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
    from di_effect_core.exceptions.config import ConfigError
    from di_effect_stdlib.config.loaders.files import load_json_file
    from di_effect_stdlib.config.loaders.files import load_toml_file
except ModuleNotFoundError:
    repo_root = Path(__file__).resolve().parents[2]
    sys.path.insert(0, str(repo_root))
    packages_dir = repo_root / 'packages'
    if packages_dir.is_dir():
        for entry in sorted(packages_dir.iterdir()):
            src = entry / 'src'
            if src.is_dir():
                sys.path.insert(0, str(src))
    from di_effect_core.exceptions.config import ConfigError
    from di_effect_stdlib.config.loaders.files import load_json_file
    from di_effect_stdlib.config.loaders.files import load_toml_file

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
MIN_DIFF_PARTS = 3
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
    'require_index_clean': True,
    'allow_untracked': False,
    'max_files': 15,
    'max_lines': 200,
    'sync_files_on_commit': True,
    'pre_commit_commands': [],
    'push': False,
    'remote': 'origin',
    'auto_commit': False,
    'auto_push': False,
    'auto_commit_plan': False,
    'commit_on_status': ['now', 'next', 'done'],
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


def _load_config_mapping(path: Path) -> Optional[Dict[str, Any]]:
    try:
        if path.suffix.lower() == '.toml':
            return load_toml_file(str(path))
        return load_json_file(str(path))
    except (OSError, ValueError, ConfigError):
        return None


def _load_score_config(config_path: Optional[str]) -> Dict[str, Any]:
    candidate_paths: List[Path] = []
    if config_path:
        candidate_paths.append(Path(config_path).expanduser())
    candidate_paths.append(_paths().root / '.config' / 'tooling' / 'agents' / 'score.toml')
    for path in candidate_paths:
        try:
            resolved = path.resolve()
        except OSError:
            continue
        if not resolved.is_file():
            continue
        data = _load_config_mapping(resolved)
        if data is None:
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
    candidate_paths.append(_paths().root / '.config' / 'tooling' / 'agents' / 'git.toml')
    for path in candidate_paths:
        try:
            resolved = path.resolve()
        except OSError:
            continue
        if not resolved.is_file():
            continue
        data = _load_config_mapping(resolved)
        if data is None:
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


def _git_run(args: List[str]) -> Optional[subprocess.CompletedProcess]:
    try:
        return subprocess.run(
            ['git', *args],
            cwd=str(_paths().root),
            capture_output=True,
            text=True,
            check=False,
        )
    except (OSError, ValueError):
        return None


def _git_status_entries() -> List[Dict[str, Any]]:
    result = _git_run(['status', '--porcelain', '-z'])
    if not result or result.returncode != 0:
        return []
    data = result.stdout
    if not data:
        return []
    entries: List[Dict[str, Any]] = []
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
        rename_from = None
        if ('R' in status or 'C' in status) and idx < len(parts) and parts[idx]:
            rename_from = _normalize_file_entry(payload)
            payload = parts[idx]
            idx += 1
        normalized = _normalize_file_entry(payload)
        if not normalized:
            continue
        staged = status[0] not in (' ', '?')
        unstaged = status[1] not in (' ', '?')
        untracked = status == '??'
        entries.append(
            {
                'path': normalized,
                'status': status,
                'staged': staged,
                'unstaged': unstaged,
                'untracked': untracked,
                'rename_from': rename_from,
            }
        )
    return entries


def _git_status_files() -> List[str]:
    entries = _git_status_entries()
    files: List[str] = []
    seen = set()
    for entry in entries:
        path = entry.get('path')
        if not path or path in seen:
            continue
        seen.add(path)
        files.append(path)
    return files


def _git_is_clean(
    entries: Optional[List[Dict[str, Any]]] = None, allow_untracked: bool = False
) -> bool:
    if entries is None:
        entries = _git_status_entries()
    for entry in entries:
        if entry.get('untracked') and allow_untracked:
            continue
        return False
    return True


def _git_has_staged_changes() -> bool:
    result = _git_run(['diff', '--cached', '--name-only', '-z'])
    if not result or result.returncode != 0:
        return False
    return bool(result.stdout.strip('\x00'))


def _git_current_branch() -> Optional[str]:
    result = _git_run(['rev-parse', '--abbrev-ref', 'HEAD'])
    if not result or result.returncode != 0:
        return None
    value = result.stdout.strip()
    return value or None


def _git_branch_exists(branch: str) -> bool:
    result = _git_run(['show-ref', '--verify', '--quiet', 'refs/heads/{0}'.format(branch)])
    return bool(result and result.returncode == 0)


def _normalize_branch_name(value: str) -> str:
    safe = re.sub(r'[^A-Za-z0-9._-]+', '-', value.strip())
    safe = re.sub(r'-{2,}', '-', safe).strip('-')
    return safe or 'work'


def _git_checkout_branch(branch: str) -> bool:
    if _git_branch_exists(branch):
        result = _git_run(['checkout', branch])
    else:
        result = _git_run(['checkout', '-b', branch])
    return bool(result and result.returncode == 0)


def _git_diff_numstat(paths: List[str]) -> Dict[str, Tuple[Optional[int], Optional[int]]]:
    if not paths:
        return {}
    result = _git_run(['diff', '--numstat', '--', *paths])
    if not result or result.returncode != 0:
        return {}
    stats: Dict[str, Tuple[Optional[int], Optional[int]]] = {}
    for line in result.stdout.splitlines():
        parts = line.split('\t')
        if len(parts) < MIN_DIFF_PARTS:
            continue
        added_raw, deleted_raw, path = parts[0], parts[1], _normalize_file_entry(parts[2])
        added: Optional[int] = None
        deleted: Optional[int] = None
        if added_raw.isdigit():
            added = int(added_raw)
        if deleted_raw.isdigit():
            deleted = int(deleted_raw)
        stats[path] = (added, deleted)
    return stats


def _git_count_file_lines(path: Path) -> int:
    try:
        data = path.read_bytes()
    except OSError:
        return 0
    if not data:
        return 0
    return data.count(b'\n') + 1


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


__all__ = [
    name
    for name in globals()
    if (name.startswith('_') and not name.startswith('__')) or name.isupper()
]
