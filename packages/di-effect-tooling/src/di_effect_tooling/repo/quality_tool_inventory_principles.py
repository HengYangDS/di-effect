"""Principle-backend inventory helpers for quality tooling reports.

Responsibility: Compute principle backend evidence and exception-aware coverage status.
Usage: Import from the quality tooling inventory generator.
Boundary: Analyze loaded inventory payloads and tracked repo paths only; no artifact writes.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import List
from typing import Set
from typing import Tuple

from .governance_kernel_registry import load_governance_principles
from .governance_kernel_support import load_governance_kernel_exceptions
from .governance_kernel_support import load_governance_kernel_profile
from .quality_tool_inventory_common import safe_string as _safe_string
from .quality_tool_inventory_common import string_list as _string_list

# ============================================================================
# Types and Constants
# ============================================================================

_PRINCIPLE_BACKEND_ALIAS_MAP = {
    'benchmarks': 'pytest-benchmark',
    'check_governance_kernel_bootstrap': 'governance-kernel',
    'check_principle_coverage': 'governance-kernel',
    'check_principle_registry': 'governance-kernel',
    'diff-coverage': 'diff-coverage',
    'diff_coverage': 'diff-coverage',
    'deptry': 'deptry',
    'docs-generator': 'docs-generator',
    'governance-kernel': 'governance-kernel',
    'import-linter': 'import-linter',
    'import_linter': 'import-linter',
    'mypy': 'mypy',
    'pip-audit': 'pip-audit',
    'pip_audit': 'pip-audit',
    'pytest': 'pytest',
    'pytest-benchmark': 'pytest-benchmark',
    'pytest_benchmark': 'pytest-benchmark',
    'run_benchmarks.py': 'pytest-benchmark',
    'run_deptry.py': 'deptry',
    'run_import_linter.py': 'import-linter',
    'run_mypy.py': 'mypy',
    'run_pip_audit.py': 'pip-audit',
    'run_tests.py': 'pytest',
    'run_universal_gate.py': 'governance-kernel',
    'run_vale.py': 'vale',
    'scripts.checks.check_governance_kernel_bootstrap': 'governance-kernel',
    'scripts.checks.check_principle_coverage': 'governance-kernel',
    'scripts.checks.check_principle_registry': 'governance-kernel',
    'scripts.run.run_benchmarks': 'pytest-benchmark',
    'scripts.run.run_deptry': 'deptry',
    'scripts.run.run_import_linter': 'import-linter',
    'scripts.run.run_mypy': 'mypy',
    'scripts.run.run_pip_audit': 'pip-audit',
    'scripts.run.run_tests': 'pytest',
    'scripts.run.run_universal_gate': 'governance-kernel',
    'scripts.run.run_vale': 'vale',
    'scripts/checks/check_governance_kernel_bootstrap.py': 'governance-kernel',
    'scripts/checks/check_principle_coverage.py': 'governance-kernel',
    'scripts/checks/check_principle_registry.py': 'governance-kernel',
    'scripts/run/run_benchmarks.py': 'pytest-benchmark',
    'scripts/run/run_deptry.py': 'deptry',
    'scripts/run/run_import_linter.py': 'import-linter',
    'scripts/run/run_mypy.py': 'mypy',
    'scripts/run/run_pip_audit.py': 'pip-audit',
    'scripts/run/run_tests.py': 'pytest',
    'scripts/run/run_universal_gate.py': 'governance-kernel',
    'scripts/run/run_vale.py': 'vale',
    'tests': 'pytest',
    'universal_gate': 'governance-kernel',
    'vale': 'vale',
}

_PRINCIPLE_BACKEND_PATH_EVIDENCE = {
    'diff-coverage': (
        '.config/tooling/repo/diff_coverage.toml',
        'scripts/run/run_quality_advisory_audits.py',
    ),
    'deptry': (
        '.config/tooling/repo/deptry.toml',
        'scripts/run/run_deptry.py',
    ),
    'docs-generator': (
        'scripts/generate/generate_governance_mapping.py',
        'scripts/generate/generate_policy_appendix.py',
        'scripts/generate/generate_quality_tool_inventory.py',
    ),
    'governance-kernel': (
        'packages/di-effect-tooling/src/di_effect_tooling/repo/governance_kernel.py',
        'scripts/run/run_universal_gate.py',
    ),
    'import-linter': (
        '.config/lint/python/import-linter.ini',
        'scripts/run/run_import_linter.py',
    ),
    'mypy': ('scripts/run/run_mypy.py',),
    'pip-audit': ('scripts/run/run_pip_audit.py',),
    'pytest': ('scripts/run/run_tests.py',),
    'pytest-benchmark': (
        'scripts/run/run_benchmarks.py',
        'tests/benchmarks/conftest.py',
    ),
    'vale': (
        '.config/lint/prose/vale-strict.ini',
        'scripts/run/run_vale.py',
    ),
}

# ============================================================================
# Private Helpers
# ============================================================================


def _principle_entries(payload: Dict[str, object]) -> List[Dict[str, object]]:
    """Return normalized principle entry rows."""
    value = payload.get('principle')
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, dict)]


def _canonical_principle_backend(token: str) -> str:
    """Normalize one repo-specific tool token to a canonical backend id."""
    cleaned = _safe_string(token).lower().replace('\\', '/')
    if not cleaned:
        return ''
    alias = _PRINCIPLE_BACKEND_ALIAS_MAP.get(cleaned)
    if alias:
        return alias
    hyphenated = cleaned.replace('_', '-')
    alias = _PRINCIPLE_BACKEND_ALIAS_MAP.get(hyphenated)
    if alias:
        return alias
    alias = _PRINCIPLE_BACKEND_ALIAS_MAP.get(Path(cleaned).name)
    return alias or hyphenated


def _mapping_tool_tokens(rows: object, *, field: str) -> List[str]:
    """Extract one string field from a list of mapping rows."""
    if not isinstance(rows, list):
        return []
    tokens: List[str] = []
    for item in rows:
        if isinstance(item, dict):
            tokens.append(_safe_string(item.get(field)))
    return tokens


def _policy_tool_tokens(policy_inventory: Dict[str, object]) -> List[str]:
    """Collect observed tool tokens from policy inventory payloads."""
    return list(_string_list(policy_inventory.get('tools'))) + _mapping_tool_tokens(
        policy_inventory.get('steps'),
        field='tool',
    )


def _pre_commit_tool_tokens(pre_commit_inventory: Dict[str, object]) -> List[str]:
    """Collect observed tool tokens from pre-commit inventory payloads."""
    return list(_string_list(pre_commit_inventory.get('tools'))) + _mapping_tool_tokens(
        pre_commit_inventory.get('hooks'),
        field='tool',
    )


def _justfile_tool_tokens(justfile_inventory: Dict[str, object]) -> List[str]:
    """Collect observed tool tokens from justfile inventory payloads."""
    raw_tokens = list(_string_list(justfile_inventory.get('tools')))
    recipes = justfile_inventory.get('recipes')
    if not isinstance(recipes, list):
        return raw_tokens
    for recipe in recipes:
        if not isinstance(recipe, dict):
            continue
        raw_tokens.extend(_mapping_tool_tokens(recipe.get('commands'), field='tool'))
    return raw_tokens


def _external_quality_tool_tokens(external_quality_tool_inventory: Dict[str, object]) -> List[str]:
    """Collect observed tool tokens from external quality tool payloads."""
    return _mapping_tool_tokens(external_quality_tool_inventory.get('tools'), field='name')


def _group_observed_backend_tokens(raw_tokens: List[str]) -> Dict[str, List[str]]:
    """Group raw tool tokens by canonical backend id."""
    rows: Dict[str, Set[str]] = {}
    for raw_token in raw_tokens:
        canonical = _canonical_principle_backend(raw_token)
        if canonical:
            rows.setdefault(canonical, set()).add(_safe_string(raw_token))
    return {key: sorted(values) for key, values in sorted(rows.items())}


def _observed_backend_tokens(
    *,
    policy_inventory: Dict[str, object],
    pre_commit_inventory: Dict[str, object],
    justfile_inventory: Dict[str, object],
    external_quality_tool_inventory: Dict[str, object],
) -> Dict[str, List[str]]:
    """Collect canonical backend ids observed from inventory surfaces."""
    raw_tokens: List[str] = []
    raw_tokens.extend(_policy_tool_tokens(policy_inventory))
    raw_tokens.extend(_pre_commit_tool_tokens(pre_commit_inventory))
    raw_tokens.extend(_justfile_tool_tokens(justfile_inventory))
    raw_tokens.extend(_external_quality_tool_tokens(external_quality_tool_inventory))
    return _group_observed_backend_tokens(raw_tokens)


def _backend_path_hits(root: Path, backend_id: str) -> List[str]:
    """Resolve configured repo path evidence for one backend id."""
    hits = set()
    for rel_path in _PRINCIPLE_BACKEND_PATH_EVIDENCE.get(backend_id, ()):
        if (root / rel_path).exists():
            hits.add(rel_path)
    return sorted(hits)


def _active_backend_exception_map(
    exceptions_payload: Dict[str, object],
) -> Dict[str, Dict[str, List[str]]]:
    """Collect active backend-exception evidence keyed by backend id."""
    rows: Dict[str, Dict[str, Set[str]]] = {}
    raw_entries = exceptions_payload.get('entries')
    if not isinstance(raw_entries, list):
        return {}
    for item in raw_entries:
        if not isinstance(item, dict) or item.get('active') is not True:
            continue
        exception_id = _safe_string(item.get('id'))
        principle_ids = set(_string_list(item.get('principle_ids')))
        for backend_id in _string_list(item.get('tool_backend_ids')):
            payload = rows.setdefault(
                backend_id,
                {'exception_ids': set(), 'principle_ids': set()},
            )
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


def _resolve_loader(default_loader, override_loader):
    """Resolve one optional loader override against its default implementation."""
    return override_loader if callable(override_loader) else default_loader


def _load_inventory_payloads(
    root: Path,
    *,
    load_governance_kernel_profile_fn=None,
    load_governance_principles_fn=None,
    load_governance_kernel_exceptions_fn=None,
) -> Tuple[List[Dict[str, object]], Dict[str, Dict[str, List[str]]]]:
    """Load principle entries and backend exception payloads."""
    kernel_profile_loader = _resolve_loader(
        load_governance_kernel_profile,
        load_governance_kernel_profile_fn,
    )
    principle_loader = _resolve_loader(
        load_governance_principles,
        load_governance_principles_fn,
    )
    exception_loader = _resolve_loader(
        load_governance_kernel_exceptions,
        load_governance_kernel_exceptions_fn,
    )
    profile = kernel_profile_loader(root)
    principles_payload = principle_loader(root, profile=profile)
    try:
        exceptions_payload = exception_loader(root)
    except FileNotFoundError:
        exceptions_payload = {}
    return _principle_entries(principles_payload), _active_backend_exception_map(exceptions_payload)


def _principle_ids_by_backend(principle_entries: List[Dict[str, object]]) -> Dict[str, Set[str]]:
    """Index principle ids by declared backend id."""
    rows: Dict[str, Set[str]] = {}
    for principle in principle_entries:
        principle_id = _safe_string(principle.get('id'))
        if not principle_id:
            continue
        for backend_id in sorted(set(_string_list(principle.get('tool_backends')))):
            rows.setdefault(backend_id, set()).add(principle_id)
    return rows


def _is_backend_excepted(
    *,
    declared_principle_ids: Set[str],
    exception_ids: List[str],
    excepted_principle_ids: List[str],
) -> bool:
    """Return whether one backend is fully waived by active exceptions."""
    return bool(exception_ids) and declared_principle_ids.issubset(set(excepted_principle_ids))


def _backend_state(
    *,
    declared_principle_ids: Set[str],
    observed_tokens: List[str],
    observed_paths: List[str],
    exception_ids: List[str],
    excepted_principle_ids: List[str],
) -> str:
    """Classify one backend into active/adapted/excepted/missing."""
    if observed_tokens:
        return 'active'
    if observed_paths:
        return 'adapted'
    if _is_backend_excepted(
        declared_principle_ids=declared_principle_ids,
        exception_ids=exception_ids,
        excepted_principle_ids=excepted_principle_ids,
    ):
        return 'excepted'
    return 'missing'


def _backend_row(
    root: Path,
    *,
    backend_id: str,
    declared_principle_ids: Set[str],
    observed_backend_tokens: Dict[str, List[str]],
    backend_exception_map: Dict[str, Dict[str, List[str]]],
) -> Tuple[Dict[str, object], str]:
    """Build one backend inventory row and its derived state."""
    observed_tokens = list(observed_backend_tokens.get(backend_id, []))
    observed_paths = _backend_path_hits(root, backend_id)
    exception_payload = backend_exception_map.get(backend_id, {})
    exception_ids = _string_list(exception_payload.get('exception_ids'))
    excepted_principle_ids = _string_list(exception_payload.get('principle_ids'))
    state = _backend_state(
        declared_principle_ids=declared_principle_ids,
        observed_tokens=observed_tokens,
        observed_paths=observed_paths,
        exception_ids=exception_ids,
        excepted_principle_ids=excepted_principle_ids,
    )
    return (
        {
            'id': backend_id,
            'state': state,
            'principle_ids': sorted(declared_principle_ids),
            'observed_tool_tokens': observed_tokens,
            'observed_repo_paths': observed_paths,
            'exception_ids': list(exception_ids),
        },
        state,
    )


def _collect_backend_rows(
    root: Path,
    *,
    principle_ids_by_backend: Dict[str, Set[str]],
    observed_backend_tokens: Dict[str, List[str]],
    backend_exception_map: Dict[str, Dict[str, List[str]]],
) -> Tuple[List[Dict[str, object]], Dict[str, str]]:
    """Collect backend inventory rows and state lookup."""
    backends: List[Dict[str, object]] = []
    backend_states: Dict[str, str] = {}
    for backend_id in sorted(principle_ids_by_backend):
        row, state = _backend_row(
            root,
            backend_id=backend_id,
            declared_principle_ids=principle_ids_by_backend[backend_id],
            observed_backend_tokens=observed_backend_tokens,
            backend_exception_map=backend_exception_map,
        )
        backend_states[backend_id] = state
        backends.append(row)
    return backends, backend_states


def _backend_ids_by_state(backend_states: Dict[str, str], state: str) -> List[str]:
    """Return backend ids that share one derived state."""
    return sorted(backend_id for backend_id, value in backend_states.items() if value == state)


def _principle_backend_groups(
    declared_backends: List[str],
    backend_states: Dict[str, str],
) -> Tuple[List[str], List[str], List[str], List[str]]:
    """Split declared backends by their derived state for one principle."""
    active_backends = [
        backend_id for backend_id in declared_backends if backend_states.get(backend_id) == 'active'
    ]
    adapted_backends = [
        backend_id
        for backend_id in declared_backends
        if backend_states.get(backend_id) == 'adapted'
    ]
    excepted_backends = [
        backend_id
        for backend_id in declared_backends
        if backend_states.get(backend_id) == 'excepted'
    ]
    missing_backends = [
        backend_id
        for backend_id in declared_backends
        if backend_states.get(backend_id) == 'missing'
    ]
    return active_backends, adapted_backends, excepted_backends, missing_backends


def _principle_status(
    *,
    declared_backend_count: int,
    active_backends: List[str],
    adapted_backends: List[str],
    excepted_backends: List[str],
    missing_backends: List[str],
) -> Tuple[str, float]:
    """Classify one principle's backend coverage and return coverage percentage."""
    supported_backends = len(active_backends) + len(adapted_backends) + len(excepted_backends)
    if missing_backends:
        status = 'partial' if supported_backends else 'missing'
    elif excepted_backends:
        status = 'excepted'
    else:
        status = 'covered'
    coverage_pct = (
        round((float(supported_backends) / float(declared_backend_count)) * 100.0, 2)
        if declared_backend_count
        else 100.0
    )
    return status, coverage_pct


def _principle_row(
    principle: Dict[str, object],
    *,
    backend_states: Dict[str, str],
) -> Tuple[Dict[str, object], str]:
    """Build one principle coverage row and its status."""
    principle_id = _safe_string(principle.get('id'))
    declared_backends = sorted(set(_string_list(principle.get('tool_backends'))))
    active_backends, adapted_backends, excepted_backends, missing_backends = (
        _principle_backend_groups(declared_backends, backend_states)
    )
    status, coverage_pct = _principle_status(
        declared_backend_count=len(declared_backends),
        active_backends=active_backends,
        adapted_backends=adapted_backends,
        excepted_backends=excepted_backends,
        missing_backends=missing_backends,
    )
    return (
        {
            'id': principle_id,
            'implementation_mode': _safe_string(principle.get('implementation_mode')),
            'status': status,
            'coverage_pct': coverage_pct,
            'declared_backends': declared_backends,
            'active_backends': active_backends,
            'adapted_backends': adapted_backends,
            'excepted_backends': excepted_backends,
            'missing_backends': missing_backends,
        },
        status,
    )


def _collect_principle_rows(
    principle_entries: List[Dict[str, object]],
    *,
    backend_states: Dict[str, str],
) -> Tuple[List[Dict[str, object]], Dict[str, int]]:
    """Collect principle coverage rows and status counts."""
    principles: List[Dict[str, object]] = []
    counts = {
        'covered': 0,
        'excepted': 0,
        'partial': 0,
        'missing': 0,
    }
    for principle in principle_entries:
        principle_id = _safe_string(principle.get('id'))
        if not principle_id:
            continue
        row, status = _principle_row(principle, backend_states=backend_states)
        counts[status] += 1
        principles.append(row)
    return principles, counts


def _principle_backend_summary(
    *,
    backends: List[Dict[str, object]],
    principles: List[Dict[str, object]],
    backend_states: Dict[str, str],
    principle_status_counts: Dict[str, int],
) -> Dict[str, object]:
    """Build the summary payload for principle backend inventory output."""
    active_backend_ids = _backend_ids_by_state(backend_states, 'active')
    adapted_backend_ids = _backend_ids_by_state(backend_states, 'adapted')
    excepted_backend_ids = _backend_ids_by_state(backend_states, 'excepted')
    missing_backend_ids = _backend_ids_by_state(backend_states, 'missing')
    declared_backend_count = len(backends)
    supported_backend_count = (
        len(active_backend_ids) + len(adapted_backend_ids) + len(excepted_backend_ids)
    )
    return {
        'principle_count': len(principles),
        'declared_backend_count': declared_backend_count,
        'active_backend_count': len(active_backend_ids),
        'adapted_backend_count': len(adapted_backend_ids),
        'excepted_backend_count': len(excepted_backend_ids),
        'missing_backend_count': len(missing_backend_ids),
        'backend_coverage_pct': (
            round((float(supported_backend_count) / float(declared_backend_count)) * 100.0, 2)
            if declared_backend_count
            else 100.0
        ),
        'fully_covered_principle_count': principle_status_counts['covered'],
        'excepted_principle_count': principle_status_counts['excepted'],
        'partially_covered_principle_count': principle_status_counts['partial'],
        'uncovered_principle_count': principle_status_counts['missing'],
        'active_backend_ids': active_backend_ids,
        'adapted_backend_ids': adapted_backend_ids,
        'excepted_backend_ids': excepted_backend_ids,
        'missing_backend_ids': missing_backend_ids,
    }


def _collect_principle_backend_inventory(
    root: Path,
    *,
    policy_inventory: Dict[str, object],
    pre_commit_inventory: Dict[str, object],
    justfile_inventory: Dict[str, object],
    external_quality_tool_inventory: Dict[str, object],
    load_governance_kernel_profile_fn=None,
    load_governance_principles_fn=None,
    load_governance_kernel_exceptions_fn=None,
) -> Dict[str, object]:
    """Collect deep evidence for principle-declared tool backends."""
    principle_entries, backend_exception_map = _load_inventory_payloads(
        root,
        load_governance_kernel_profile_fn=load_governance_kernel_profile_fn,
        load_governance_principles_fn=load_governance_principles_fn,
        load_governance_kernel_exceptions_fn=load_governance_kernel_exceptions_fn,
    )
    observed_backend_tokens = _observed_backend_tokens(
        policy_inventory=policy_inventory,
        pre_commit_inventory=pre_commit_inventory,
        justfile_inventory=justfile_inventory,
        external_quality_tool_inventory=external_quality_tool_inventory,
    )
    principle_ids_by_backend = _principle_ids_by_backend(principle_entries)
    backends, backend_states = _collect_backend_rows(
        root,
        principle_ids_by_backend=principle_ids_by_backend,
        observed_backend_tokens=observed_backend_tokens,
        backend_exception_map=backend_exception_map,
    )
    principles, principle_status_counts = _collect_principle_rows(
        principle_entries,
        backend_states=backend_states,
    )
    summary = _principle_backend_summary(
        backends=backends,
        principles=principles,
        backend_states=backend_states,
        principle_status_counts=principle_status_counts,
    )
    return {
        'summary': summary,
        'backends': backends,
        'principles': principles,
    }
