"""Commit message assembly for control-plane git commits.

Responsibility: Build commit subject/body from task metadata and templates.
Usage: Call build_commit_message(...) to format subject/body for commit.
Boundary: Does not perform git operations or state mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List
from typing import Tuple

from di_effect_compat.typing.dynamic import DynamicValue

# ============================================================================
# Public API
# ============================================================================


def build_commit_message(
    args: DynamicValue, config: Dict[str, object], values: Dict[str, object]
) -> Tuple[str, str]:
    """Build the commit subject and body from templates and task data."""
    safe_values = {key: _safe_format_value(value) for key, value in values.items()}
    template = str(args.message_template or config.get('commit_message_template') or '{task_id}')
    subject_raw = _resolve_subject_raw(
        args,
        config=config,
        values=values,
        safe_values=safe_values,
        template=template,
    )
    subject, body_lines = _split_subject_and_body(subject_raw)
    body_lines.extend(_build_footer_lines(config.get('footers'), safe_values))
    body = '\n'.join(body_lines).strip()
    return subject, body


# ============================================================================
# Private Helpers
# ============================================================================


def _safe_format_value(value: object) -> str:
    """Escape format braces in user-provided values."""
    text = str(value)
    return text.replace('{', '{{').replace('}', '}}')


def _normalize_commit_types(raw: object) -> List[str]:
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


def _resolve_subject_raw(
    args: DynamicValue,
    *,
    config: Dict[str, object],
    values: Dict[str, object],
    safe_values: Dict[str, str],
    template: str,
) -> str:
    """Resolve the raw subject text from direct input or the configured template."""
    if args.message:
        return str(args.message).strip()
    _validate_commit_type_requirement(config=config, values=values, template=template)
    try:
        return template.format_map(safe_values).strip()
    except KeyError as exc:
        message = f'Commit template missing key: {exc}'
        raise ValueError(message) from exc


def _validate_commit_type_requirement(
    *,
    config: Dict[str, object],
    values: Dict[str, object],
    template: str,
) -> None:
    """Validate commit type requirements when the template depends on them."""
    commit_types = _normalize_commit_types(config.get('commit_types'))
    if not commit_types or not _template_requires_type(template):
        return
    commit_type = str(values.get('type') or values.get('commit_type') or '').strip().lower()
    if not commit_type:
        raise ValueError('Commit type is required. Set it via task update --type.')
    if commit_type in commit_types:
        return
    preview = ', '.join(sorted(commit_types))
    message = f'Unsupported commit type: {commit_type}. Allowed: {preview}.'
    raise ValueError(message)


def _split_subject_and_body(subject_raw: str) -> Tuple[str, List[str]]:
    """Return the first line as subject plus any additional body content."""
    if not subject_raw:
        raise ValueError('Commit message cannot be empty.')
    subject_lines = subject_raw.splitlines()
    subject = subject_lines[0].strip()
    if not subject:
        raise ValueError('Commit message cannot be empty.')
    if len(subject_lines) == 1:
        return subject, []
    extra_body = '\n'.join(line.rstrip() for line in subject_lines[1:]).strip()
    return subject, [extra_body] if extra_body else []


def _build_footer_lines(footers: object, safe_values: Dict[str, str]) -> List[str]:
    """Format configured footers and drop empty expansions."""
    if not footers:
        return []
    raw_footers = footers if isinstance(footers, (list, tuple)) else [footers]
    lines: List[str] = []
    for footer in raw_footers:
        if not footer:
            continue
        try:
            formatted = str(footer).format_map(safe_values).strip()
        except KeyError as exc:
            message = f'Commit footer missing key: {exc}'
            raise ValueError(message) from exc
        if formatted:
            lines.append(formatted)
    return lines
