"""Repository governance metadata loading.

Responsibility: load tracked governance metadata from `.config/tooling/repo/meta`.
Usage: import from checks and inventory code that need principle or vocabulary facts.
Boundary: TOML loading and lightweight policy projection only.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from typing import Dict
from typing import Iterable
from typing import List
from typing import Mapping
from typing import Tuple

from di_effect_stdlib.config.loaders.formats.toml import load_toml_mapping
from di_effect_tooling.runtime.shape import mapping_or_empty
from di_effect_tooling.runtime.shape import mapping_sequence

# ============================================================================
# Types and Constants
# ============================================================================

PRINCIPLES_PATH = Path('.config/tooling/repo/meta/principles.toml')
VOCABULARY_PATH = Path('.config/tooling/repo/meta/vocabulary.toml')

# ============================================================================
# Public API
# ============================================================================


def load_principles_payload(root: Path) -> Dict[str, object]:
    """Load the tracked governance principle registry."""
    return load_toml_mapping(root / PRINCIPLES_PATH)


def load_vocabulary_payload(root: Path) -> Dict[str, object]:
    """Load the tracked governance vocabulary registry."""
    return load_toml_mapping(root / VOCABULARY_PATH)


def collect_principle_registry_issues(payload: Mapping[str, object]) -> List[str]:
    """Collect structural issues in the governance principle registry."""
    issues: List[str] = []
    principles = mapping_sequence(payload.get('principle'))
    if not principles:
        issues.append('principle registry has no [[principle]] entries')
        return issues
    policy = mapping_or_empty(payload.get('policy'))
    required_fields = (
        'id',
        'kind',
        'owner',
        'truth_refs',
        'governed_subject_ids',
        'invariant',
        'earliest_stage',
        'blocking_proof_sets',
        'full_proof_sets',
        'telemetry_keys',
        'exception_policy',
        'implementation_mode',
        'tool_backends',
    )
    seen_ids = set()
    for index, principle in enumerate(principles, 1):
        principle_id = str(principle.get('id') or '').strip()
        label = principle_id or f'#{index}'
        if not principle_id:
            issues.append(f'principle {label}: missing id')
        elif principle_id in seen_ids:
            issues.append(f'principle {label}: duplicate id')
        seen_ids.add(principle_id)
        for field in required_fields:
            if _field_is_missing(principle, field):
                issues.append(f'principle {label}: missing {field}')
    if policy.get('single_registry') is not True:
        issues.append('policy.single_registry must be true')
    return issues


def collect_principle_coverage_issues(payload: Mapping[str, object]) -> List[str]:
    """Collect coverage issues in the governance principle registry."""
    issues: List[str] = []
    coverage = mapping_or_empty(payload.get('coverage'))
    principles = mapping_sequence(payload.get('principle'))
    principle_ids = {str(item.get('id') or '').strip() for item in principles}
    governed_subject_ids = {
        subject for item in principles for subject in _string_list(item.get('governed_subject_ids'))
    }
    for principle_id in _string_list(coverage.get('required_principle_ids')):
        if principle_id not in principle_ids:
            issues.append(f'missing required principle: {principle_id}')
    for subject_id in _string_list(coverage.get('required_subject_ids')):
        if subject_id not in governed_subject_ids:
            issues.append(f'missing required governed subject: {subject_id}')
    for item in principles:
        principle_id = str(item.get('id') or '').strip() or '<missing-id>'
        if not _string_list(item.get('blocking_proof_sets')):
            issues.append(f'principle {principle_id}: no blocking proof sets')
        if not _string_list(item.get('full_proof_sets')):
            issues.append(f'principle {principle_id}: no full proof sets')
        if not _string_list(item.get('tool_backends')):
            issues.append(f'principle {principle_id}: no tool backends')
    return issues


def load_retired_term_policy(root: Path) -> Dict[str, object]:
    """Load retired-term policy projected from the tracked vocabulary registry."""
    payload = load_vocabulary_payload(root)
    active_scope = mapping_or_empty(payload.get('active_scope'))
    return {
        'target_paths': tuple(_string_list(active_scope.get('target_paths'))),
        'allowed_context_patterns': tuple(
            re.compile(pattern, re.IGNORECASE)
            for pattern in _string_list(active_scope.get('allowed_context_patterns'))
        ),
        'allowed_context_tokens_cjk': tuple(
            _string_list(active_scope.get('allowed_context_tokens_cjk'))
        ),
        'exempt_global_line_tokens': tuple(
            _string_list(active_scope.get('exempt_global_line_tokens'))
        ),
        'line_exemptions_by_path': _line_exemptions_by_path(payload.get('line_exemption')),
        'retired_terms': tuple(_retired_term_rows(payload.get('retired_term'))),
    }


# ============================================================================
# Private Helpers
# ============================================================================


def _string_list(value: object) -> Tuple[str, ...]:
    if isinstance(value, str):
        values: Iterable[object] = (value,)
    elif isinstance(value, (list, tuple)):
        values = value
    else:
        values = ()
    return tuple(str(item).strip() for item in values if str(item or '').strip())


def _field_is_missing(row: Mapping[str, object], field: str) -> bool:
    value = row.get(field)
    if isinstance(value, str):
        return not value.strip()
    if isinstance(value, (list, tuple)):
        return not _string_list(value)
    return value is None


def _line_exemptions_by_path(value: object) -> Dict[str, Tuple[str, ...]]:
    exemptions: Dict[str, Tuple[str, ...]] = {}
    for row in mapping_sequence(value):
        path = str(row.get('path') or '').strip()
        tokens = tuple(token.lower() for token in _string_list(row.get('tokens')))
        if path and tokens:
            exemptions[path] = tokens
    return exemptions


def _retired_term_rows(value: object) -> List[Dict[str, object]]:
    rows: List[Dict[str, object]] = []
    for row in mapping_sequence(value):
        flags = re.IGNORECASE if row.get('ignore_case') is not False else 0
        patterns = tuple(
            re.compile(pattern, flags) for pattern in _string_list(row.get('patterns'))
        )
        rows.append(
            {
                **row,
                'label': str(row.get('label') or row.get('id') or '').strip(),
                'replacement': str(row.get('replacement') or '').strip(),
                'enforcement': str(row.get('enforcement') or 'block').strip(),
                'patterns': patterns,
                'target_paths': tuple(_string_list(row.get('target_paths'))),
            }
        )
    return rows
