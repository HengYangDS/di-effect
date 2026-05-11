"""Provider work-item description helpers for task adapters.

Responsibility: Render deterministic provider-agnostic work-item descriptions for external task surfaces.
Usage: Import from provider clients that create or update external work items.
Boundary: Pure markdown rendering only; no provider state loading, environment access, or routing.
"""

# ============================================================================
# Imports
# ============================================================================

import json
import re
from typing import Dict
from typing import List

from di_effect_contracts.repo.metadata.task_kernel import TASK_KERNEL_METADATA_BOOL_FIELDS
from di_effect_contracts.repo.metadata.task_kernel import TASK_KERNEL_METADATA_LIST_FIELDS
from di_effect_contracts.repo.metadata.task_kernel import TASK_KERNEL_METADATA_TEXT_FIELDS
from di_effect_contracts.repo.metadata.task_kernel import normalize_task_kernel_metadata_bool
from di_effect_contracts.repo.metadata.task_kernel import normalize_task_kernel_metadata_patch
from di_effect_contracts.repo.metadata.task_kernel import normalize_task_kernel_metadata_snapshot
from di_effect_contracts.repo.metadata.task_kernel import normalize_task_kernel_metadata_tokens
from di_effect_contracts.repo.tasks.acceptance import normalize_task_acceptance_rows
from di_effect_contracts.repo.transitions.contract.normalization import (
    normalize_transition_contract_rows,
)
from di_effect_tooling.work_tracking.tasks.providers.payloads import payload_responsible_agent_id

# ============================================================================
# Types and Constants
# ============================================================================

_WRAPPED_MARKDOWN_TOKEN_MIN_LENGTH = 2

# ============================================================================
# Public API
# ============================================================================


def build_gitlab_description(
    *,
    payload: object,
    task_id: str,
    status: str,
) -> str:
    """Build deterministic GitLab issue description for one task payload."""
    return build_work_item_description(
        provider='gitlab',
        payload=payload,
        task_id=task_id,
        status=status,
    )


def build_work_item_description(
    *,
    provider: str,
    payload: object,
    task_id: str,
    status: str,
) -> str:
    """Build deterministic issue description for one task payload/provider."""
    goal = str(getattr(payload, 'goal', '') or '').strip() or 'No explicit goal provided.'
    acceptance_rows = normalize_task_acceptance_rows(getattr(payload, 'acceptance', []))
    files = str(getattr(payload, 'files', '') or '').strip()
    provider_token = str(provider).strip().lower() or 'unknown'
    lines = [
        f'<!-- di-effect-work-item:{task_id} -->',
        '',
        '## Goal',
        goal,
        '',
        '## Acceptance',
    ]
    if acceptance_rows:
        for item in acceptance_rows:
            lines.append(f'- {item}')
    else:
        lines.append('- No explicit acceptance criteria provided.')
    lines.extend(
        ['', '## Metadata', *_work_item_metadata_lines(payload, provider_token, task_id, status)]
    )
    transition_lines = _work_item_transition_lines(payload)
    if files:
        if transition_lines:
            lines.extend(['', '## Transitions', *transition_lines])
        lines.extend(['', '## Files', f'- `{files}`'])
    elif transition_lines:
        lines.extend(['', '## Transitions', *transition_lines])
    return '\n'.join(lines).rstrip() + '\n'


def parse_task_description(description: str) -> Dict[str, object]:
    """Parse generated provider work-item markdown into stable task fields."""
    metadata: Dict[str, object] = {
        'scope': _description_metadata_value(description, 'scope').lower(),
        'status': _description_metadata_value(description, 'status').lower(),
        'priority': _description_metadata_value(description, 'priority'),
        'risk_budget': _description_metadata_value(description, 'risk_budget').lower(),
        'commit_type': _description_metadata_value(description, 'commit_type').lower(),
        'responsible_agent_id': _description_metadata_value(
            description,
            'responsible_agent_id',
        ),
    }
    for field in TASK_KERNEL_METADATA_TEXT_FIELDS:
        metadata[field] = _description_metadata_value(description, field)
    for field in TASK_KERNEL_METADATA_BOOL_FIELDS:
        metadata[field] = _description_metadata_bool(description, field)
    for field in TASK_KERNEL_METADATA_LIST_FIELDS:
        metadata[field] = _description_metadata_tokens(description, field)
    return {
        'goal': '\n'.join(_description_section_lines(description, 'Goal')).strip(),
        'acceptance': normalize_task_acceptance_rows(
            _description_bullets(description, 'Acceptance')
        ),
        'files': _description_files(description),
        'transitions': _description_transition_rows(description),
        **metadata,
    }


def build_task_description_state_fields(description_fields: Dict[str, object]) -> Dict[str, object]:
    """Build common provider task-state fields from parsed description fields."""
    responsible_agent_id = str(description_fields.get('responsible_agent_id') or '').strip()
    acceptance = description_fields.get('acceptance')
    files = description_fields.get('files')
    transitions = description_fields.get('transitions')
    return {
        'goal': str(description_fields.get('goal') or ''),
        'acceptance': normalize_task_acceptance_rows(acceptance),
        'risk_budget': str(description_fields.get('risk_budget') or ''),
        'commit_type': str(description_fields.get('commit_type') or ''),
        'responsible_agent_id': responsible_agent_id,
        'owner': responsible_agent_id,
        'files': list(files) if isinstance(files, list) else [],
        'transitions': list(transitions) if isinstance(transitions, list) else [],
        **normalize_task_kernel_metadata_snapshot(description_fields),
    }


# ============================================================================
# Private Helpers
# ============================================================================


def _description_metadata_value(description: str, key: str) -> str:
    target = str(key or '').strip().lower()
    if not target:
        return ''
    pattern = re.compile(
        rf'^\s*-\s*{re.escape(target)}\s*:\s*`?(.+?)`?\s*$',
        re.IGNORECASE,
    )
    for lines in (
        _description_section_lines(description, 'Metadata'),
        str(description or '').splitlines(),
    ):
        for line in lines:
            match = pattern.match(line)
            if match:
                return str(match.group(1)).strip()
    return ''


def _description_metadata_bool(description: str, key: str) -> bool:
    return normalize_task_kernel_metadata_bool(_description_metadata_value(description, key))


def _description_metadata_tokens(description: str, key: str) -> List[str]:
    raw = _description_metadata_value(description, key)
    if not raw:
        return []
    token = str(raw).strip()
    if token.startswith('[') and token.endswith(']'):
        try:
            decoded = json.loads(token)
        except ValueError:
            decoded = None
        if isinstance(decoded, list):
            return normalize_task_kernel_metadata_tokens(decoded)
    return normalize_task_kernel_metadata_tokens(token)


def _description_files(description: str) -> List[str]:
    rows: List[str] = []
    for item in _description_bullets(description, 'Files'):
        for token in str(item).split(','):
            candidate = _strip_wrapped_backticks(token)
            if candidate:
                rows.append(candidate)
    return rows


def _description_transition_rows(description: str) -> List[Dict[str, object]]:
    lines = _description_section_lines(description, 'Transitions')
    json_lines: List[str] = []
    in_json_fence = False
    for line in lines:
        stripped = str(line).strip()
        if stripped == '```json':
            in_json_fence = True
            continue
        if stripped == '```' and in_json_fence:
            break
        if in_json_fence:
            json_lines.append(line)
    if not json_lines:
        return []
    try:
        decoded = json.loads('\n'.join(json_lines))
    except ValueError:
        return []
    return normalize_transition_contract_rows(decoded)


def _description_bullets(description: str, section: str) -> List[str]:
    rows: List[str] = []
    for line in _description_section_lines(description, section):
        stripped = str(line).strip()
        if not stripped.startswith('- '):
            continue
        candidate = _strip_wrapped_backticks(stripped[2:].strip())
        if candidate and candidate != 'No explicit acceptance criteria provided.':
            rows.append(candidate)
    return rows


def _description_section_lines(description: str, section: str) -> List[str]:
    lines = str(description or '').splitlines()
    target = '## {}'.format(str(section or '').strip()).strip().lower()
    if not target:
        return []
    start = -1
    for index, line in enumerate(lines):
        if str(line).strip().lower() == target:
            start = index + 1
            break
    if start < 0:
        return []
    collected: List[str] = []
    for line in lines[start:]:
        if str(line).strip().startswith('## '):
            break
        collected.append(str(line).rstrip())
    while collected and not str(collected[0]).strip():
        collected.pop(0)
    while collected and not str(collected[-1]).strip():
        collected.pop()
    return collected


def _strip_wrapped_backticks(value: str) -> str:
    token = str(value or '').strip()
    if (
        len(token) >= _WRAPPED_MARKDOWN_TOKEN_MIN_LENGTH
        and token.startswith('`')
        and token.endswith('`')
    ):
        token = token[1:-1].strip()
    return token


def _work_item_metadata_lines(
    payload: object,
    provider_token: str,
    task_id: str,
    status: str,
) -> List[str]:
    lines = [
        f'- provider: {provider_token}',
        f'- task_id: `{task_id}`',
        f'- status: `{status}`',
    ]
    for key in ('scope', 'risk_budget', 'commit_type', 'priority'):
        _append_metadata_line(lines, key, getattr(payload, key, ''))
    _append_metadata_line(
        lines,
        'responsible_agent_id',
        payload_responsible_agent_id(payload),
    )
    metadata = normalize_task_kernel_metadata_patch(payload)
    for key in TASK_KERNEL_METADATA_TEXT_FIELDS:
        _append_metadata_line(lines, key, metadata.get(key, ''))
    for key in TASK_KERNEL_METADATA_BOOL_FIELDS:
        _append_metadata_bool(lines, key, metadata.get(key, False))
    for key in TASK_KERNEL_METADATA_LIST_FIELDS:
        _append_metadata_tokens(lines, key, metadata.get(key, []))
    return lines


def _append_metadata_line(lines: List[str], key: str, value: object) -> None:
    token = str(value or '').strip()
    if token:
        lines.append(f'- {key}: `{token}`')


def _append_metadata_bool(lines: List[str], key: str, value: object) -> None:
    if bool(value):
        lines.append(f'- {key}: `true`')


def _append_metadata_tokens(lines: List[str], key: str, raw: object) -> None:
    tokens = normalize_task_kernel_metadata_tokens(raw)
    if tokens:
        lines.append('- {}: `{}`'.format(key, ', '.join(tokens)))


def _work_item_transition_lines(payload: object) -> List[str]:
    transition_rows = normalize_transition_contract_rows(getattr(payload, 'transitions', None))
    if not transition_rows:
        return []
    return [
        '```json',
        json.dumps(
            transition_rows,
            ensure_ascii=True,
            indent=2,
            sort_keys=True,
        ),
        '```',
    ]
