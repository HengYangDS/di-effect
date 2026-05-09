"""Principle-backend inventory helpers for quality-tool inventory reports."""

# ============================================================================
# Imports
# ============================================================================

from collections import defaultdict
from pathlib import Path
from typing import Callable
from typing import DefaultDict
from typing import Dict
from typing import List
from typing import Set
from typing import Tuple
from typing import cast

from di_effect_stdlib.config.loaders.formats.toml import load_toml_mapping
from di_effect_tooling.repo.policy.metadata import load_principles_payload
from di_effect_tooling.repo.quality_tool_inventory.text import mapping_rows
from di_effect_tooling.repo.quality_tool_inventory.text import safe_string
from di_effect_tooling.repo.quality_tool_inventory.text import sorted_unique_strings
from di_effect_tooling.repo.quality_tool_inventory.text import string_list
from di_effect_tooling.repo.quality_tool_inventory.text import string_set

from . import backends

# ============================================================================
# Types and Constants
# ============================================================================

_BACKEND_STATES = ('active', 'adapted', 'excepted', 'missing')
_SUPPORTED_BACKEND_STATES = _BACKEND_STATES[:-1]
_PRINCIPLE_STATUS_SUMMARY_FIELDS = (
    ('covered', 'fully_covered_principle_count'),
    ('excepted', 'excepted_principle_count'),
    ('partial', 'partially_covered_principle_count'),
    ('missing', 'uncovered_principle_count'),
)
_OBSERVED_BACKEND_SOURCES = (
    ('tools', 'steps', 'tool', ''),
    ('tools', 'hooks', 'tool', ''),
    ('tools', 'recipes', 'tool', 'commands'),
    ('', 'tools', 'name', ''),
)
_ROUTING_PATH = Path('system/routing.toml')

# ============================================================================
# Public API
# ============================================================================


def collect_principle_backend_inventory(
    root: Path,
    *,
    policy_inventory: Dict[str, object],
    pre_commit_inventory: Dict[str, object],
    justfile_inventory: Dict[str, object],
    external_quality_tool_inventory: Dict[str, object],
    load_principles_fn: object = None,
    load_exceptions_fn: object = None,
) -> Dict[str, object]:
    """Collect deep evidence for principle-declared tool backends."""
    principle_entries, backend_exception_map = _load_inventory_payloads(
        root,
        load_principles_fn=load_principles_fn,
        load_exceptions_fn=load_exceptions_fn,
    )
    observed_backend_tokens = _observed_backend_tokens(
        policy_inventory=policy_inventory,
        pre_commit_inventory=pre_commit_inventory,
        justfile_inventory=justfile_inventory,
        external_quality_tool_inventory=external_quality_tool_inventory,
    )
    principle_ids_by_backend: DefaultDict[str, Set[str]] = defaultdict(set)
    for principle in principle_entries:
        principle_id = safe_string(principle.get('id'))
        if principle_id:
            for backend_id in string_set(principle.get('tool_backends')):
                principle_ids_by_backend[backend_id].add(principle_id)
    backend_rows = [
        _backend_row(
            root,
            backend_id=backend_id,
            declared_principle_ids=principle_ids,
            observed_backend_tokens=observed_backend_tokens,
            backend_exception_map=backend_exception_map,
        )
        for backend_id, principle_ids in sorted(principle_ids_by_backend.items())
    ]
    backend_states = {
        safe_string(row.get('id')): safe_string(row.get('state')) for row in backend_rows
    }
    principle_rows = [
        _principle_row(principle, backend_states=backend_states)
        for principle in principle_entries
        if safe_string(principle.get('id'))
    ]
    return {
        'summary': _principle_backend_summary(
            backends=backend_rows,
            principles=principle_rows,
            backend_states=backend_states,
        ),
        'backends': backend_rows,
        'principles': principle_rows,
    }


# ============================================================================
# Private Helpers
# ============================================================================


def _observed_backend_tokens(
    *,
    policy_inventory: Dict[str, object],
    pre_commit_inventory: Dict[str, object],
    justfile_inventory: Dict[str, object],
    external_quality_tool_inventory: Dict[str, object],
) -> Dict[str, List[str]]:
    grouped: DefaultDict[str, Set[str]] = defaultdict(set)
    for payload, (top_level_field, rows_field, value_field, nested_rows_field) in zip(
        (
            policy_inventory,
            pre_commit_inventory,
            justfile_inventory,
            external_quality_tool_inventory,
        ),
        _OBSERVED_BACKEND_SOURCES,
    ):
        rows = mapping_rows(payload.get(rows_field))
        if nested_rows_field:
            rows = [item for row in rows for item in mapping_rows(row.get(nested_rows_field))]
        for token in (
            *(string_list(payload.get(top_level_field)) if top_level_field else ()),
            *(safe_string(row.get(value_field)) for row in rows),
        ):
            canonical = backends.canonical_principle_backend(token)
            if canonical and token:
                grouped[canonical].add(token)
    return {backend_id: sorted(tokens) for backend_id, tokens in sorted(grouped.items())}


def _active_backend_exception_map(
    exceptions_payload: Dict[str, object],
) -> Dict[str, Dict[str, List[str]]]:
    rows: DefaultDict[str, Dict[str, Set[str]]] = defaultdict(
        lambda: {'exception_ids': set(), 'principle_ids': set()}
    )
    for item in mapping_rows(exceptions_payload.get('entries')):
        if item.get('active') is not True:
            continue
        exception_id = safe_string(item.get('id'))
        principle_ids = string_set(item.get('principle_ids'))
        for backend_id in string_set(item.get('tool_backend_ids')):
            payload = rows[backend_id]
            if exception_id:
                payload['exception_ids'].add(exception_id)
            payload['principle_ids'].update(principle_ids)
    return {
        backend_id: {
            'exception_ids': sorted(payload['exception_ids']),
            'principle_ids': sorted(payload['principle_ids']),
        }
        for backend_id, payload in sorted(rows.items())
    }


def _load_inventory_payloads(
    root: Path,
    *,
    load_principles_fn: object = None,
    load_exceptions_fn: object = None,
) -> Tuple[List[Dict[str, object]], Dict[str, Dict[str, List[str]]]]:
    principle_loader = cast(
        Callable[[Path], Dict[str, object]],
        load_principles_fn if callable(load_principles_fn) else load_principles_payload,
    )
    exception_loader = cast(
        Callable[[Path], Dict[str, object]],
        load_exceptions_fn if callable(load_exceptions_fn) else _load_routing_exception_payload,
    )
    principles_payload = principle_loader(root)
    try:
        exceptions_payload = exception_loader(root)
    except FileNotFoundError:
        exceptions_payload = {}
    return mapping_rows(principles_payload.get('principle')), _active_backend_exception_map(
        exceptions_payload
    )


def _load_routing_exception_payload(root: Path) -> Dict[str, object]:
    payload = load_toml_mapping(root / _ROUTING_PATH, encoding='utf-8')
    return {'entries': _collect_routing_waivers(payload)}


def _collect_routing_waivers(value: object) -> List[Dict[str, object]]:
    rows: List[Dict[str, object]] = []
    if isinstance(value, dict):
        value_mapping = cast(Dict[str, object], value)
        rows.extend(mapping_rows(value_mapping.get('waiver')))
        rows.extend(mapping_rows(value_mapping.get('waivers')))
        for item in value_mapping.values():
            rows.extend(_collect_routing_waivers(item))
    elif isinstance(value, list):
        for item in value:
            rows.extend(_collect_routing_waivers(item))
    return rows


def _backend_row(
    root: Path,
    *,
    backend_id: str,
    declared_principle_ids: Set[str],
    observed_backend_tokens: Dict[str, List[str]],
    backend_exception_map: Dict[str, Dict[str, List[str]]],
) -> Dict[str, object]:
    exception_payload = backend_exception_map.get(backend_id, {})
    observed_tokens = list(observed_backend_tokens.get(backend_id, []))
    observed_paths = backends.backend_path_hits(root, backend_id)
    exception_ids = string_list(exception_payload.get('exception_ids'))
    excepted_principle_ids = string_set(exception_payload.get('principle_ids'))
    return {
        'id': backend_id,
        'state': (
            'active'
            if observed_tokens
            else 'adapted'
            if observed_paths
            else 'excepted'
            if exception_ids and declared_principle_ids.issubset(excepted_principle_ids)
            else 'missing'
        ),
        'principle_ids': sorted(declared_principle_ids),
        'observed_tool_tokens': observed_tokens,
        'observed_repo_paths': observed_paths,
        'exception_ids': exception_ids,
    }


def _coverage_pct(supported_count: int, declared_count: int) -> float:
    return (
        round((float(supported_count) / float(declared_count)) * 100.0, 2)
        if declared_count
        else 100.0
    )


def _principle_row(
    principle: Dict[str, object],
    *,
    backend_states: Dict[str, str],
) -> Dict[str, object]:
    declared_backends = sorted_unique_strings(string_list(principle.get('tool_backends')))
    backend_groups = {
        state: [
            backend_id
            for backend_id in declared_backends
            if backend_states.get(backend_id) == state
        ]
        for state in _BACKEND_STATES
    }
    supported_count = sum(len(backend_groups[state]) for state in _SUPPORTED_BACKEND_STATES)
    return {
        'id': safe_string(principle.get('id')),
        'implementation_mode': safe_string(principle.get('implementation_mode')),
        'status': (
            'partial'
            if backend_groups['missing'] and supported_count
            else 'missing'
            if backend_groups['missing']
            else 'excepted'
            if backend_groups['excepted']
            else 'covered'
        ),
        'coverage_pct': _coverage_pct(supported_count, len(declared_backends)),
        'declared_backends': declared_backends,
        'active_backends': backend_groups['active'],
        'adapted_backends': backend_groups['adapted'],
        'excepted_backends': backend_groups['excepted'],
        'missing_backends': backend_groups['missing'],
    }


def _principle_backend_summary(
    *,
    backends: List[Dict[str, object]],
    principles: List[Dict[str, object]],
    backend_states: Dict[str, str],
) -> Dict[str, object]:
    backend_ids_by_state = {
        state: sorted(backend_id for backend_id, value in backend_states.items() if value == state)
        for state in _BACKEND_STATES
    }
    return {
        'principle_count': len(principles),
        'declared_backend_count': len(backends),
        'active_backend_count': len(backend_ids_by_state['active']),
        'adapted_backend_count': len(backend_ids_by_state['adapted']),
        'excepted_backend_count': len(backend_ids_by_state['excepted']),
        'missing_backend_count': len(backend_ids_by_state['missing']),
        'backend_coverage_pct': _coverage_pct(
            sum(len(backend_ids_by_state[state]) for state in _SUPPORTED_BACKEND_STATES),
            len(backends),
        ),
        **{
            summary_field: sum(safe_string(row.get('status')) == status for row in principles)
            for status, summary_field in _PRINCIPLE_STATUS_SUMMARY_FIELDS
        },
        **{f'{state}_backend_ids': backend_ids_by_state[state] for state in _BACKEND_STATES},
    }
