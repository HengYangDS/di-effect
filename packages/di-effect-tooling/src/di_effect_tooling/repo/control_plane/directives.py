"""Tracked control-plane directive helpers.

Responsibility: load the active tracked directive and evaluate task/heartbeat alignment.
Usage: import from agent runtime projection, lease guardrails, or board rendering.
Boundary: JSON loading and in-memory normalization only; no control-plane mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping as MappingABC
from pathlib import Path
from typing import Any
from typing import Dict
from typing import List
from typing import Mapping
from typing import Optional

from di_effect_contracts.repo.metadata.task_kernel import TASK_KERNEL_METADATA_BOOL_FIELDS
from di_effect_contracts.repo.metadata.task_kernel import TASK_KERNEL_METADATA_LIST_FIELDS
from di_effect_contracts.repo.metadata.task_kernel import normalize_task_kernel_metadata_patch
from di_effect_contracts.repo.metadata.task_kernel import normalize_task_kernel_metadata_snapshot
from di_effect_contracts.repo.metadata.task_kernel import normalize_task_kernel_metadata_tokens
from di_effect_core.normalize.tokens.numbers import int_token
from di_effect_core.normalize.tokens.sequences.text import text_tokens
from di_effect_core.normalize.tokens.text import text_token
from di_effect_stdlib.config.loaders.formats.json.load import load_json_mapping
from di_effect_tooling.runtime.shape import mapping_or_empty
from di_effect_tooling.runtime.shape import string_sequence

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_ACTIVE_DIRECTIVE_PATH = Path('docs/_meta/agent_directives/command_plane_convergence.json')
_DIRECTIVE_ID_KEY = 'directive_id'
_DIRECTIVE_REVISION_KEY = 'revision'

# ============================================================================
# Public API
# ============================================================================


def load_active_command_plane_directive(
    root: Path,
    *,
    directive_path: Optional[Path] = None,
) -> Dict[str, object]:
    """Load and normalize the tracked active directive payload."""
    path = _resolve_directive_path(root, directive_path=directive_path)
    try:
        payload = mapping_or_empty(load_json_mapping(path))
    except (OSError, TypeError, ValueError, UnicodeDecodeError):
        return {}
    normalized = normalize_command_plane_directive_payload(payload)
    if not normalized:
        return {}
    normalized['source_path'] = path.relative_to(root).as_posix()
    return normalized


def normalize_command_plane_directive_payload(
    payload: Mapping[str, object],
) -> Dict[str, object]:
    """Return one normalized active-directive payload mapping."""
    return _normalize_directive_payload(mapping_or_empty(payload))


def build_runtime_directive_projection(
    directive: Dict[str, object],
    *,
    projected_at: str,
) -> Dict[str, object]:
    """Return the runtime projection payload for one tracked directive."""
    if not directive:
        return {}
    payload = dict(directive)
    payload['projected_at'] = text_token(projected_at)
    return payload


def build_agent_directive_ack(directive: Dict[str, object]) -> Dict[str, object]:
    """Return heartbeat fields that acknowledge one directive revision."""
    if not directive:
        return {}
    return {
        'directive_id': text_token(directive.get(_DIRECTIVE_ID_KEY)),
        'directive_revision': _positive_revision(directive.get(_DIRECTIVE_REVISION_KEY)),
    }


def build_task_directive_kernel_patch(
    task: Dict[str, object],
    directive: Dict[str, object],
) -> Dict[str, object]:
    """Return the kernel-metadata patch needed to contract one governed task."""
    if not _directive_governed_task_refs(task, directive):
        return {}
    current = normalize_task_kernel_metadata_snapshot(task)
    defaults = normalize_task_kernel_metadata_patch(directive.get('task_kernel_defaults') or {})
    required = normalize_task_kernel_metadata_patch(directive.get('task_kernel_required') or {})
    patch: Dict[str, object] = {}

    default_lane = text_token(defaults.get('recommended_lane'))
    if default_lane and not text_token(current.get('recommended_lane')):
        patch['recommended_lane'] = default_lane

    for field in TASK_KERNEL_METADATA_BOOL_FIELDS:
        wants_true = bool(defaults.get(field)) or bool(required.get(field))
        if wants_true and not bool(current.get(field)):
            patch[field] = True

    for field in TASK_KERNEL_METADATA_LIST_FIELDS:
        expected = normalize_task_kernel_metadata_tokens(
            [
                *normalize_task_kernel_metadata_tokens(defaults.get(field)),
                *normalize_task_kernel_metadata_tokens(required.get(field)),
            ]
        )
        if not expected:
            continue
        current_values = normalize_task_kernel_metadata_tokens(current.get(field))
        merged = normalize_task_kernel_metadata_tokens([*current_values, *expected])
        if merged != current_values:
            patch[field] = merged

    return patch


def evaluate_task_directive_alignment(
    task: Dict[str, object],
    directive: Dict[str, object],
) -> Dict[str, object]:
    """Return directive-alignment details for one task."""
    governed_refs = _directive_governed_task_refs(task, directive)
    patch = build_task_directive_kernel_patch(task, directive)
    missing = _patch_missing_labels(patch)
    return {
        'applies': bool(governed_refs),
        'aligned': bool(governed_refs) and not bool(patch) if governed_refs else True,
        'governed_refs': governed_refs,
        'missing': missing,
        'patch': patch,
    }


def evaluate_agent_directive_ack(
    heartbeat: Dict[str, object],
    directive: Dict[str, object],
) -> Dict[str, object]:
    """Return whether one heartbeat acknowledges the active directive revision."""
    expected_id = text_token(directive.get(_DIRECTIVE_ID_KEY))
    expected_revision = _positive_revision(directive.get(_DIRECTIVE_REVISION_KEY))
    current_id = text_token(heartbeat.get('directive_id'))
    current_revision = _positive_revision(heartbeat.get('directive_revision'))
    acknowledged = (
        bool(expected_id) and current_id == expected_id and current_revision == expected_revision
    )
    return {
        'acknowledged': acknowledged,
        'current_id': current_id,
        'current_revision': current_revision,
        'expected_id': expected_id,
        'expected_revision': expected_revision,
    }


def summarize_directive_compliance(
    directive: Dict[str, object],
    tasks: Dict[str, Dict[str, object]],
    heartbeats: List[Dict[str, object]],
) -> Dict[str, object]:
    """Return one stable compliance summary for the active directive."""
    if not directive:
        return {}
    end_state = mapping_or_empty(directive.get('end_state'))
    projection_roots = _directive_tokens(end_state.get('projection_only_roots'))
    governed_reports = {
        task_id: evaluate_task_directive_alignment(task, directive)
        for task_id, task in tasks.items()
    }
    governed_task_ids = [
        task_id
        for task_id, report in sorted(governed_reports.items())
        if bool(report.get('applies'))
    ]
    aligned_task_ids = [
        task_id for task_id in governed_task_ids if bool(governed_reports[task_id].get('aligned'))
    ]
    task_drift = [
        {
            'task_id': task_id,
            'governed_refs': text_tokens(governed_reports[task_id].get('governed_refs')),
            'missing': text_tokens(governed_reports[task_id].get('missing')),
        }
        for task_id in governed_task_ids
        if not bool(governed_reports[task_id].get('aligned'))
    ]
    agent_ack_reports = [
        (
            text_token(heartbeat.get('agent_id')) or 'unknown',
            evaluate_agent_directive_ack(heartbeat, directive),
        )
        for heartbeat in heartbeats
    ]
    agent_drift = [
        {
            'agent_id': agent_id,
            'current_id': text_token(report.get('current_id')),
            'current_revision': int_token(report.get('current_revision')),
            'expected_id': text_token(report.get('expected_id')),
            'expected_revision': int_token(report.get('expected_revision')),
        }
        for agent_id, report in agent_ack_reports
        if not bool(report.get('acknowledged'))
    ]
    return {
        'directive_id': text_token(directive.get(_DIRECTIVE_ID_KEY)),
        'revision': _positive_revision(directive.get(_DIRECTIVE_REVISION_KEY)),
        'status': text_token(directive.get('status')),
        'title': text_token(directive.get('title')),
        'summary': text_token(directive.get('summary')),
        'source_path': text_token(directive.get('source_path')),
        'end_state': {
            'public_entrypoint': text_token(end_state.get('public_entrypoint')),
            'command_registry_path': text_token(end_state.get('command_registry_path')),
            'projection_only_roots': projection_roots,
            'noncanonical_aliases': bool(end_state.get('noncanonical_aliases')),
        },
        'compliance': {
            'acknowledged_agents': len(heartbeats) - len(agent_drift),
            'total_agents': len(heartbeats),
            'aligned_tasks': len(aligned_task_ids),
            'governed_tasks': len(governed_task_ids),
        },
        'task_drift': task_drift,
        'agent_drift': agent_drift,
    }


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_directive_path(root: Path, *, directive_path: Optional[Path] = None) -> Path:
    relative = directive_path if directive_path is not None else DEFAULT_ACTIVE_DIRECTIVE_PATH
    return root / relative


def _directive_governed_task_refs(
    task: Dict[str, object], directive: Dict[str, object]
) -> List[str]:
    prefixes = _directive_path_prefixes(directive)
    if not prefixes:
        return []
    refs = _task_refs(task)
    matches: List[str] = []
    for ref in refs:
        if not any(_path_matches_prefix(ref, prefix) for prefix in prefixes):
            continue
        if ref not in matches:
            matches.append(ref)
    return matches


def _normalize_directive_payload(payload: Dict[str, Any]) -> Dict[str, object]:
    directive_id = text_token(payload.get(_DIRECTIVE_ID_KEY))
    revision = _positive_revision(payload.get(_DIRECTIVE_REVISION_KEY))
    if not directive_id or revision <= 0:
        return {}
    return {
        'directive_id': directive_id,
        'revision': revision,
        'status': text_token(payload.get('status')),
        'updated': text_token(payload.get('updated')),
        'title': text_token(payload.get('title')),
        'summary': text_token(payload.get('summary')),
        'end_state': _normalize_mapping(payload.get('end_state')),
        'governed_path_prefixes': _directive_tokens(payload.get('governed_path_prefixes')),
        'task_kernel_defaults': normalize_task_kernel_metadata_patch(
            payload.get('task_kernel_defaults') or {}
        ),
        'task_kernel_required': normalize_task_kernel_metadata_patch(
            payload.get('task_kernel_required') or {}
        ),
        'runtime_projection': _normalize_mapping(payload.get('runtime_projection')),
    }


def _normalize_mapping(value: object) -> Dict[str, object]:
    if not isinstance(value, MappingABC):
        return {}
    return mapping_or_empty(value)


def _directive_tokens(value: object) -> List[str]:
    return text_tokens(normalize_task_kernel_metadata_tokens(value))


def _positive_revision(value: object) -> int:
    revision = int_token(value)
    return revision if revision > 0 else 0


def _directive_path_prefixes(directive: Dict[str, object]) -> List[str]:
    return _directive_tokens(directive.get('governed_path_prefixes'))


def _task_refs(task: Dict[str, object]) -> List[str]:
    refs: List[str] = []
    for key in ('files', 'shared_files', 'context_refs'):
        candidates = string_sequence(task.get(key))
        refs.extend(ref for ref in text_tokens(candidates) if ref not in refs)
    return refs


def _path_matches_prefix(path: str, prefix: str) -> bool:
    normalized_path = text_token(path)
    normalized_prefix = text_token(prefix)
    if not normalized_path or not normalized_prefix:
        return False
    if normalized_path == normalized_prefix:
        return True
    if normalized_prefix.endswith('/'):
        return normalized_path.startswith(normalized_prefix)
    return normalized_path.startswith(f'{normalized_prefix}/')


def _patch_missing_labels(patch: Dict[str, object]) -> List[str]:
    labels: List[str] = []
    for key, value in patch.items():
        if key in TASK_KERNEL_METADATA_BOOL_FIELDS:
            labels.append(key)
            continue
        if key == 'recommended_lane':
            labels.append(f'{key}:{text_token(value)}')
            continue
        if key in TASK_KERNEL_METADATA_LIST_FIELDS:
            existing = normalize_task_kernel_metadata_tokens(value)
            for item in existing:
                labels.append(f'{key}:{item}')
    return labels
