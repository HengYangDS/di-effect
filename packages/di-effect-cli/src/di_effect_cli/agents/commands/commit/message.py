"""Commit message assembly for ACP-2 git commits.

Responsibility: Build commit subject/body from task metadata and templates.
Usage: Call build_commit_message(...) to format subject/body for commit.
Boundary: Does not perform git operations or state mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Dict
from typing import List
from typing import Tuple

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'build_commit_message',
]

# ============================================================================
# Public API
# ============================================================================


def build_commit_message(  # noqa: C901
    args: Any, config: Dict[str, Any], values: Dict[str, Any]
) -> Tuple[str, str]:
    """Build the commit subject and body from templates and task data.

    Args:
        args (Any): CLI argument namespace for commit options.
        config (Dict[str, Any]): Git config settings.
        values (Dict[str, Any]): Template values for message formatting.

    Returns:
        Tuple[str, str]: Commit subject and body (body may be empty).

    Raises:
        ValueError: If the template is missing keys or the subject is empty.
    """
    safe_values = {key: _safe_format_value(value) for key, value in values.items()}
    template = args.message_template or config.get('commit_message_template') or '{task_id}'
    if args.message:
        subject_raw = args.message
    else:
        commit_types = _normalize_commit_types(config.get('commit_types'))
        commit_type = str(values.get('type') or values.get('commit_type') or '').strip().lower()
        if commit_types and _template_requires_type(template):
            if not commit_type:
                raise ValueError('Commit type is required. Set it via task update --type.')
            if commit_type not in commit_types:
                preview = ', '.join(sorted(commit_types))
                message = 'Unsupported commit type: {0}. Allowed: {1}.'.format(
                    commit_type,
                    preview,
                )
                raise ValueError(message)
        try:
            subject_raw = template.format_map(safe_values)
        except KeyError as exc:
            message = 'Commit template missing key: {0}'.format(exc)
            raise ValueError(message) from exc
    subject_raw = subject_raw.strip()
    if not subject_raw:
        raise ValueError('Commit message cannot be empty.')
    subject_lines = subject_raw.splitlines()
    subject = subject_lines[0].strip()
    body_lines: List[str] = []
    if len(subject_lines) > 1:
        extra_body = '\n'.join(line.rstrip() for line in subject_lines[1:]).strip()
        if extra_body:
            body_lines.append(extra_body)
    footers: List[str] = []
    for footer in config.get('footers') or []:
        if not footer:
            continue
        try:
            formatted = footer.format_map(safe_values).strip()
        except KeyError as exc:
            message = 'Commit footer missing key: {0}'.format(exc)
            raise ValueError(message) from exc
        if formatted:
            footers.append(formatted)
    if footers:
        body_lines.extend(footers)
    body = '\n'.join(body_lines).strip()
    return subject, body


# ============================================================================
# Private Helpers
# ============================================================================


def _safe_format_value(value: object) -> str:
    """Escape format braces in user-provided values.

    Args:
        value (object): Value to format safely.

    Returns:
        str: Escaped string value.

    Notes:
        Private helper.
    """
    text = str(value)
    return text.replace('{', '{{').replace('}', '}}')


def _normalize_commit_types(raw: Any) -> List[str]:
    if not raw:
        return []
    if not isinstance(raw, (list, tuple)):
        raw = [raw]
    values: List[str] = []
    for item in raw:
        if item is None:
            continue
        text = str(item).strip().lower()
        if text:
            values.append(text)
    return values


def _template_requires_type(template: str) -> bool:
    return '{type' in template or '{commit_type' in template
