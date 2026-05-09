"""Command-plane registry lookup helpers.

Responsibility: resolve canonical command-plane specs by module, tool id, surface id, or command prefix.
Usage: import from policy/runtime, inventory, and CLI introspection code that maps runtime tokens to registry specs.
Boundary: lookup only; registry catalog and command argv construction live in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_tooling.repo.runtime.command_plane_registry.catalog import (
    iter_command_plane_command_specs,
)
from di_effect_tooling.repo.runtime.command_plane_registry.model.command_spec import (
    CommandPlaneCommandSpec,
)
from di_effect_tooling.repo.runtime.command_plane_registry.model.guidance import (
    ChangedScopeGuidanceSpec,
)

# ============================================================================
# Public API
# ============================================================================


def resolve_command_plane_command_spec_for_module(
    module: str,
) -> Optional[CommandPlaneCommandSpec]:
    """Return one command-plane spec for a delegated or projection module token."""
    return _COMMAND_PLANE_MODULE_SPECS.get(str(module or '').strip())


def resolve_command_plane_command_spec_for_tool(
    tool_id: str,
) -> Optional[CommandPlaneCommandSpec]:
    """Return one command-plane spec for a semantic tool identifier."""
    return _COMMAND_PLANE_TOOL_SPECS.get(str(tool_id or '').strip())


def resolve_command_plane_command_spec_for_surface(
    surface_id: str,
) -> Optional[CommandPlaneCommandSpec]:
    """Return one command-plane spec for a canonical semantic surface identifier."""
    return _COMMAND_PLANE_SURFACE_SPECS.get(str(surface_id or '').strip())


def resolve_command_plane_changed_scope_guidance_for_tool(
    tool_id: str,
) -> Optional[ChangedScopeGuidanceSpec]:
    """Return the changed-scope guidance contract for one semantic tool identifier."""
    spec = resolve_command_plane_command_spec_for_tool(tool_id)
    if spec is None:
        return None
    guidance = getattr(spec, 'changed_scope_guidance', None)
    if guidance is None:
        return None
    return guidance


def resolve_command_plane_changed_scope_source(
    tool_id: str,
    *,
    source_states: Mapping[str, object],
) -> str:
    """Return the highest-priority enabled changed-scope source for one tool contract."""
    guidance = resolve_command_plane_changed_scope_guidance_for_tool(tool_id)
    if guidance is None:
        message = f'tool is not registered with a changed-scope contract: {tool_id}'
        raise RuntimeError(message)
    resolution_order = (
        guidance.normalized_source_resolution_order or guidance.normalized_source_keys
    )
    for source in resolution_order:
        if bool(source_states.get(source)):
            return source
    return ''


def resolve_command_plane_command_spec_prefix(
    path: Sequence[str],
) -> Optional[CommandPlaneCommandSpec]:
    """Return the longest command-plane spec that matches the start of one token sequence."""
    normalized = tuple(str(token or '').strip() for token in path if str(token or '').strip())
    matched = None  # type: Optional[CommandPlaneCommandSpec]
    for spec in _COMMAND_PLANE_COMMAND_SPECS:
        if normalized[: len(spec.path)] != spec.path:
            continue
        if matched is None or len(spec.path) > len(matched.path):
            matched = spec
    return matched


def validate_command_plane_changed_scope_sources(
    tool_id: str,
    *,
    source_states: Mapping[str, object],
    require_scope: bool,
    missing_subject: str = '',
    conflict_subject: str = '',
) -> Tuple[str, ...]:
    """Validate one changed-scope source selection against the command-plane contract."""
    guidance = resolve_command_plane_changed_scope_guidance_for_tool(tool_id)
    if guidance is None:
        message = f'tool is not registered with a changed-scope contract: {tool_id}'
        raise RuntimeError(message)
    selected = tuple(
        source for source in guidance.normalized_source_keys if bool(source_states.get(source))
    )
    conflicting = _resolve_conflicting_changed_scope_sources(guidance, selected)
    if conflicting:
        raise ValueError(
            guidance.render_conflict_message(conflicting, subject=conflict_subject),
        )
    if len(selected) > 1:
        resolution_order = guidance.normalized_source_resolution_order
        if resolution_order:
            for source in resolution_order:
                if source in selected:
                    return (source,)
        raise ValueError(
            guidance.render_conflict_message(selected, subject=conflict_subject),
        )
    if require_scope and not selected:
        raise ValueError(
            guidance.render_missing_scope_message(subject=missing_subject),
        )
    return selected


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_conflicting_changed_scope_sources(
    guidance: ChangedScopeGuidanceSpec,
    selected_sources: Sequence[str],
) -> Tuple[str, ...]:
    for source_group in guidance.normalized_source_conflict_sets:
        conflicting = tuple(source for source in source_group if source in selected_sources)
        if len(conflicting) > 1:
            return conflicting
    return ()


# ============================================================================
# Module State
# ============================================================================

_COMMAND_PLANE_COMMAND_SPECS = tuple(iter_command_plane_command_specs())
_COMMAND_PLANE_MODULE_SPECS: Dict[str, CommandPlaneCommandSpec] = {}
for _spec in _COMMAND_PLANE_COMMAND_SPECS:
    for _module in _spec.bound_modules:
        if _module and _module not in _COMMAND_PLANE_MODULE_SPECS:
            _COMMAND_PLANE_MODULE_SPECS[_module] = _spec
_COMMAND_PLANE_TOOL_SPECS: Dict[str, CommandPlaneCommandSpec] = {
    spec.tool_id: spec for spec in _COMMAND_PLANE_COMMAND_SPECS if str(spec.tool_id or '').strip()
}
_COMMAND_PLANE_SURFACE_SPECS: Dict[str, CommandPlaneCommandSpec] = {
    spec.surface_id: spec
    for spec in _COMMAND_PLANE_COMMAND_SPECS
    if str(spec.surface_id or '').strip()
}
