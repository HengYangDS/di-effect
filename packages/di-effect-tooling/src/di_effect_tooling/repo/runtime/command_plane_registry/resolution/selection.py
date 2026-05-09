"""Command-plane changed-scope selection helpers.

Responsibility: normalize changed-scope source inputs and select one canonical source from tracked
command-plane contracts.
Usage: import from runtime code, CLI shells, and command builders that must obey the command-plane
changed-scope contract instead of open-coding source precedence.
Boundary: pure normalization and selection only; changed-scope execution stays in consumer modules.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import Sequence
from typing import Tuple

from .lookup import resolve_command_plane_changed_scope_guidance_for_tool
from .lookup import validate_command_plane_changed_scope_sources

# ============================================================================
# Types and Constants
# ============================================================================

_KNOWN_SOURCE_KEYS = {
    'diff',
    'frontloaded_scope',
    'governance_facts_manifest',
    'paths',
    'working_tree_scope',
}

# ============================================================================
# Public API
# ============================================================================


def normalized_changed_scope_bool_flag(value: object) -> bool:
    """Return one explicit boolean flag value."""
    return value if isinstance(value, bool) else False


def normalized_changed_scope_text_arg(value: object) -> str:
    """Return one explicit text token for CLI/runtime args."""
    if value is None:
        return ''
    if isinstance(value, Path):
        return value.as_posix().strip()
    if isinstance(value, str):
        return value.strip()
    return ''


def changed_scope_explicit_diff_requested(
    *,
    base: object,
    head: object,
    default_head: str = '',
) -> bool:
    """Return whether the provided base/head pair declares one explicit diff window."""
    normalized_base = normalized_changed_scope_text_arg(base)
    normalized_head = normalized_changed_scope_text_arg(head)
    if normalized_base:
        return True
    if not normalized_head:
        return False
    return normalized_head != str(default_head or '').strip()


def build_command_plane_changed_scope_source_states(
    tool_id: str,
    *,
    governance_facts_manifest: object = None,
    paths: Sequence[object] = (),
    working_tree_scope: object = False,
    diff: bool = False,
    frontloaded_scope: bool = False,
) -> Dict[str, bool]:
    """Return canonical changed-scope source states for one tool contract."""
    guidance = resolve_command_plane_changed_scope_guidance_for_tool(tool_id)
    if guidance is None:
        message = f'tool is not registered with a changed-scope contract: {tool_id}'
        raise RuntimeError(message)
    unknown = tuple(
        source for source in guidance.normalized_source_keys if source not in _KNOWN_SOURCE_KEYS
    )
    if unknown:
        message = 'tool publishes unsupported changed-scope source keys: {}: {}'.format(
            tool_id,
            ', '.join(unknown),
        )
        raise RuntimeError(message)
    source_values = {
        'governance_facts_manifest': bool(
            normalized_changed_scope_text_arg(governance_facts_manifest)
        ),
        'paths': bool(tuple(paths or ())),
        'working_tree_scope': normalized_changed_scope_bool_flag(working_tree_scope),
        'diff': bool(diff),
        'frontloaded_scope': bool(frontloaded_scope),
    }
    unsupported = tuple(
        source
        for source, enabled in source_values.items()
        if enabled and source not in guidance.normalized_source_keys
    )
    if unsupported:
        raise ValueError(guidance.render_unsupported_source_message(unsupported))
    return {source: source_values[source] for source in guidance.normalized_source_keys}


def build_command_plane_changed_scope_source_states_from_args(
    tool_id: str,
    args: object,
    *,
    diff: bool = False,
    frontloaded_scope: bool = False,
) -> Dict[str, bool]:
    """Return canonical changed-scope source states for one args namespace."""
    removed_sources = _removed_manifest_sources(args)
    if removed_sources:
        guidance = resolve_command_plane_changed_scope_guidance_for_tool(tool_id)
        if guidance is None:
            message = f'tool is not registered with a changed-scope contract: {tool_id}'
            raise RuntimeError(message)
        raise ValueError(guidance.render_unsupported_source_message(removed_sources))
    return build_command_plane_changed_scope_source_states(
        tool_id,
        governance_facts_manifest=getattr(args, 'governance_facts_manifest', None),
        paths=getattr(args, 'paths', ()) or (),
        working_tree_scope=getattr(args, 'working_tree_scope', False),
        diff=diff,
        frontloaded_scope=frontloaded_scope,
    )


def select_command_plane_changed_scope_source(
    tool_id: str,
    *,
    source_states: Dict[str, bool],
    require_scope: bool,
    missing_subject: str = '',
    conflict_subject: str = '',
) -> str:
    """Validate one changed-scope selection and return one canonical source key."""
    selected = validate_command_plane_changed_scope_sources(
        tool_id,
        source_states=source_states,
        require_scope=require_scope,
        missing_subject=missing_subject,
        conflict_subject=conflict_subject,
    )
    return selected[0] if selected else ''


# ============================================================================
# Private Helpers
# ============================================================================


def _removed_manifest_sources(args: object) -> Tuple[str, ...]:
    items = []
    for name in dir(args):
        if not (name.startswith('changed_') and name.endswith('_manifest')):
            continue
        if normalized_changed_scope_text_arg(getattr(args, name, None)):
            items.append(name)
    return tuple(items)
