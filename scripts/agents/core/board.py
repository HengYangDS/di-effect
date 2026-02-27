"""ACP-2 board rendering."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List
from typing import Optional

from scripts.agents.core.claims import _load_claims
from scripts.agents.core.constants import STATUS_LABELS
from scripts.agents.core.constants import STATUS_ORDER
from scripts.agents.core.events import _load_events
from scripts.agents.core.paths import _paths
from scripts.agents.core.presence import _load_agent_heartbeats
from scripts.agents.core.state import _build_state
from scripts.agents.core.time import _now_ts

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    '_sync_board',
]

# ============================================================================
# Helpers
# ============================================================================


def _sync_board() -> None:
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
    lines.append('## Agents')
    lines.extend(_render_agents())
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


def _render_agents() -> List[str]:
    heartbeats = _load_agent_heartbeats()
    if not heartbeats:
        return ['- (empty)']
    lines: List[str] = []
    for heartbeat in heartbeats:
        agent_id = heartbeat.get('agent_id') or 'unknown'
        meta: List[str] = []
        provider = heartbeat.get('provider')
        if provider:
            meta.append('provider: {0}'.format(provider))
        model = heartbeat.get('model')
        if model:
            meta.append('model: {0}'.format(model))
        capabilities = heartbeat.get('capabilities')
        if capabilities:
            meta.append('caps: {0}'.format(capabilities))
        age_seconds = heartbeat.get('age_seconds')
        if isinstance(age_seconds, int):
            meta.append('age: {0}m'.format(max(0, int(age_seconds / 60))))
        host = heartbeat.get('host')
        if host:
            meta.append('host: {0}'.format(host))
        pid = heartbeat.get('pid')
        if pid:
            meta.append('pid: {0}'.format(pid))
        line = '- {0}'.format(agent_id)
        if meta:
            line += ' ({0})'.format(', '.join(meta))
        lines.append(line)
    return lines
