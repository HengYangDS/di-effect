"""Managed task-description parsing helpers.

Responsibility: Parse generated work-item markdown descriptions into normalized task contract fields for provider adapters.
Usage: Call from local-first sync adapters to read stable fields from markdown descriptions.
Boundary: Pure markdown-text interpretation only; no provider or filesystem IO.
"""

# ============================================================================
# Imports
# ============================================================================

import json
import re
from typing import Dict
from typing import List

from di_effect_contracts.repo.task_kernel_metadata import TASK_KERNEL_METADATA_BOOL_FIELDS
from di_effect_contracts.repo.task_kernel_metadata import TASK_KERNEL_METADATA_LIST_FIELDS
from di_effect_contracts.repo.task_kernel_metadata import TASK_KERNEL_METADATA_TEXT_FIELDS
from di_effect_contracts.repo.task_kernel_metadata import normalize_task_kernel_metadata_bool
from di_effect_contracts.repo.task_kernel_metadata import normalize_task_kernel_metadata_snapshot
from di_effect_contracts.repo.task_kernel_metadata import normalize_task_kernel_metadata_tokens

# ============================================================================
# Exports
# ============================================================================

__all__ = ['build_task_description_state_fields', 'parse_task_description']

# ============================================================================
# Public API
# ============================================================================

_WRAPPED_MARKDOWN_TOKEN_MIN_LENGTH = 2


def parse_task_description(description: str) -> Dict[str, object]:
    """Parse generated task markdown into stable contract fields.

    Args:
        description (str): Markdown task description.

    Returns:
        Dict[str, object]: Parsed contract fields.
    """
    acceptance = _description_bullets(description, 'Acceptance')
    if acceptance == ['No explicit acceptance criteria provided.']:
        acceptance = []
    metadata = {
        'scope': _description_metadata_value(description, 'scope').lower(),
        'status': _description_metadata_value(description, 'status').lower(),
        'priority': _description_metadata_value(description, 'priority'),
        'risk_budget': _description_metadata_value(description, 'risk_budget').lower(),
        'commit_type': _description_metadata_value(description, 'commit_type').lower(),
        'owner': _description_metadata_value(description, 'owner'),
    }
    for field in TASK_KERNEL_METADATA_TEXT_FIELDS:
        metadata[field] = _description_metadata_value(description, field)
    for field in TASK_KERNEL_METADATA_BOOL_FIELDS:
        metadata[field] = _description_metadata_bool(description, field)
    for field in TASK_KERNEL_METADATA_LIST_FIELDS:
        metadata[field] = _description_metadata_tokens(description, field)
    return {
        'goal': '\n'.join(_description_section_lines(description, 'Goal')).strip(),
        'acceptance': acceptance,
        'files': _description_files(description),
        **metadata,
    }


def build_task_description_state_fields(description_fields: Dict[str, object]) -> Dict[str, object]:
    """Build common task-state fields from parsed description content.

    Args:
        description_fields (Dict[str, object]): Parsed description fields.

    Returns:
        Dict[str, object]: Common task-state fields.
    """
    owner = str(description_fields.get('owner') or '')
    acceptance = description_fields.get('acceptance')
    files = description_fields.get('files')
    return {
        'goal': str(description_fields.get('goal') or ''),
        'acceptance': list(acceptance) if isinstance(acceptance, list) else [],
        'risk_budget': str(description_fields.get('risk_budget') or ''),
        'commit_type': str(description_fields.get('commit_type') or ''),
        'responsible_agent_id': owner,
        'owner': owner,
        'files': list(files) if isinstance(files, list) else [],
        **normalize_task_kernel_metadata_snapshot(description_fields),
    }


# ============================================================================
# Private Helpers
# ============================================================================


def _description_metadata_value(description: str, key: str) -> str:
    """Extract one metadata value from generated work-item markdown description.

    Args:
        description (str): Input description.
        key (str): Metadata key to extract.

    Returns:
        str: Parsed metadata value, or an empty string.
    """
    target = str(key or '').strip().lower()
    if not target:
        return ''
    pattern = re.compile(
        r'^\s*-\s*{0}\s*:\s*`?(.+?)`?\s*$'.format(re.escape(target)),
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
    """Extract one boolean metadata value from generated task markdown."""
    return normalize_task_kernel_metadata_bool(_description_metadata_value(description, key))


def _description_metadata_tokens(description: str, key: str) -> List[str]:
    """Extract one token-list metadata value from generated task markdown."""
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
    """Extract normalized file list from one task description.

    Args:
        description (str): Input description.

    Returns:
        List[str]: Parsed file list.
    """
    rows: List[str] = []
    for item in _description_bullets(description, 'Files'):
        for token in str(item).split(','):
            candidate = _strip_wrapped_backticks(token)
            if candidate:
                rows.append(candidate)
    return rows


def _description_bullets(description: str, section: str) -> List[str]:
    """Extract bullet values from one markdown section.

    Args:
        description (str): Input description.
        section (str): Target markdown section.

    Returns:
        List[str]: Parsed bullet values.
    """
    rows: List[str] = []
    for line in _description_section_lines(description, section):
        stripped = str(line).strip()
        if not stripped.startswith('- '):
            continue
        candidate = _strip_wrapped_backticks(stripped[2:].strip())
        if candidate:
            rows.append(candidate)
    return rows


def _description_section_lines(description: str, section: str) -> List[str]:
    """Return trimmed lines from one markdown section.

    Args:
        description (str): Input description.
        section (str): Target markdown section.

    Returns:
        List[str]: Trimmed section lines.
    """
    lines = str(description or '').splitlines()
    target = '## {0}'.format(str(section or '').strip()).strip().lower()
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
    """Remove one outer backtick pair and surrounding whitespace.

    Args:
        value (str): Input value.

    Returns:
        str: Normalized value.
    """
    token = str(value or '').strip()
    if (
        len(token) >= _WRAPPED_MARKDOWN_TOKEN_MIN_LENGTH
        and token.startswith('`')
        and token.endswith('`')
    ):
        token = token[1:-1].strip()
    return token
