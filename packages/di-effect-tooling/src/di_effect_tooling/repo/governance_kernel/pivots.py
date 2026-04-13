"""Pivot-native governance-kernel helpers.

Responsibility: own canonical pivot registry loading, schema loading, and derived routing views.
Usage: import from governance-kernel APIs, universal-gate runners, and reporting code.
Boundary: read tracked pivot artifacts and return normalized in-memory payloads only.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_stdlib.config.loaders.files import load_json_mapping

from .support import _CLAIM_TO_PIVOT_ID
from .support import _PIVOT_TO_CLAIM_ID
from .support import GOVERNANCE_KERNEL_PIVOTS_PATH
from .support import _mapping
from .support import _resolve_kernel_path
from .support import _string_list
from .support import load_governance_kernel_pivots as load_pivots_source

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'GOVERNANCE_KERNEL_PIVOTS_PATH',
    'GOVERNANCE_KERNEL_PIVOT_SCHEMA_PATH',
    'claim_id_for_subject_id',
    'load_governance_kernel_pivot_schema',
    'load_governance_kernel_pivots',
    'load_governance_kernel_profile',
    'pivot_id_for_claim_id',
    'plan_pivot_ids',
    'subject_id_for_claim_id',
    'validate_governance_kernel_pivot_surface',
]

# ============================================================================
# Types and Constants
# ============================================================================

GOVERNANCE_KERNEL_PIVOT_SCHEMA_PATH = Path('system/pivot.schema.json')

_REQUIRED_PIVOT_MAPPINGS = (
    'meta',
    'targets',
    'stages',
    'stage_rules',
    'resolver',
    'compiler',
    'principle_registry',
    'waivers',
    'registry',
    'pivots',
)

# ============================================================================
# Public API
# ============================================================================


def load_governance_kernel_pivots(root: Optional[Path] = None) -> Dict[str, object]:
    """Load the canonical pivot registry.

    Args:
        root (Optional[Path]): Repository root override.

    Returns:
        Dict[str, object]: The pivot registry payload.
    """
    return load_pivots_source(root)


def load_governance_kernel_pivot_schema(root: Optional[Path] = None) -> Dict[str, object]:
    """Load the canonical pivot-registry JSON schema.

    Args:
        root (Optional[Path]): Repository root override.

    Returns:
        Dict[str, object]: The JSON schema payload.
    """
    path = _resolve_kernel_path(root, GOVERNANCE_KERNEL_PIVOT_SCHEMA_PATH)
    raw_payload = load_json_mapping(path, encoding='utf-8')
    return {str(key): value for key, value in raw_payload.items()}


def load_governance_kernel_profile(root: Optional[Path] = None) -> Dict[str, object]:
    """Load the derived subject-native planning view from the canonical pivot registry.

    Args:
        root (Optional[Path]): Repository root override.

    Returns:
        Dict[str, object]: The subject-native planning profile.
    """
    return _translate_pivots_to_profile(load_governance_kernel_pivots(root))


def subject_id_for_claim_id(claim_id: object) -> str:
    """Project one compatibility claim identifier back to its pivot-native subject id.

    Args:
        claim_id (object): The claim identifier to project.

    Returns:
        str: The pivot-native subject identifier.
    """
    token = str(claim_id or '').strip()
    if not token:
        return ''
    return str(_CLAIM_TO_PIVOT_ID.get(token) or token)


def pivot_id_for_claim_id(claim_id: object) -> str:
    """Return the pivot identifier for one compatibility claim id.

    Args:
        claim_id (object): The claim identifier.

    Returns:
        str: The pivot identifier.
    """
    return subject_id_for_claim_id(claim_id)


def claim_id_for_subject_id(subject_id: object) -> str:
    """Project one pivot-native subject identifier to its compatibility claim id.

    Args:
        subject_id (object): The subject identifier to project.

    Returns:
        str: The compatibility claim identifier.
    """
    token = str(subject_id or '').strip()
    if not token:
        return ''
    return str(_PIVOT_TO_CLAIM_ID.get(token) or token)


def plan_pivot_ids(plan: Optional[Dict[str, object]]) -> List[str]:
    """Return ordered pivot ids from one plan payload.

    Args:
        plan (Optional[Dict[str, object]]): The plan payload.

    Returns:
        List[str]: List of pivot identifiers.
    """
    if not isinstance(plan, dict):
        return []
    rows = plan.get('pivots')
    if not isinstance(rows, list):
        rows = (
            plan.get('subjects') if isinstance(plan.get('subjects'), list) else plan.get('claims')
        )
    if not isinstance(rows, list):
        return []
    ordered: List[str] = []
    seen = set()
    for item in rows:
        payload = _mapping(item, label='plan row')
        pivot_id = str(payload.get('id') or '').strip()
        if not pivot_id or not pivot_id.startswith('repo.') or pivot_id in seen:
            continue
        seen.add(pivot_id)
        ordered.append(pivot_id)
    return ordered


def validate_governance_kernel_pivot_surface(
    pivots_payload: Dict[str, object],
    schema_payload: Dict[str, object],
) -> List[str]:
    """Validate the raw pivot surface against the tracked schema contract.

    Args:
        pivots_payload (Dict[str, object]): The raw pivots payload.
        schema_payload (Dict[str, object]): The JSON schema to validate against.

    Returns:
        List[str]: List of validation issues.
    """
    issues: List[str] = []
    required_fields, required_issues = _required_schema_fields(schema_payload)
    issues.extend(required_issues)
    issues.extend(_missing_required_field_issues(pivots_payload, required_fields))
    issues.extend(_required_mapping_issues(pivots_payload))
    issues.extend(_resolver_reference_issues(pivots_payload))
    return issues


# ============================================================================
# Private Helpers
# ============================================================================


def _required_schema_fields(schema_payload: Dict[str, object]) -> Tuple[List[str], List[str]]:
    required = schema_payload.get('required')
    if not isinstance(required, list):
        return [], ['pivot schema required must be a list[str].']
    fields = []
    for key in required:
        token = str(key or '').strip()
        if token:
            fields.append(token)
    return fields, []


def _missing_required_field_issues(
    pivots_payload: Dict[str, object],
    required_fields: List[str],
) -> List[str]:
    return [
        f'pivot registry missing required field: {field}'
        for field in required_fields
        if field not in pivots_payload
    ]


def _required_mapping_issues(pivots_payload: Dict[str, object]) -> List[str]:
    return [
        f'pivot registry field `{key}` must be a mapping.'
        for key in _REQUIRED_PIVOT_MAPPINGS
        if not isinstance(pivots_payload.get(key), dict)
    ]


def _resolver_reference_issues(pivots_payload: Dict[str, object]) -> List[str]:
    issues: List[str] = []
    resolver = pivots_payload.get('resolver')
    pivots = pivots_payload.get('pivots')
    if not isinstance(resolver, dict):
        return issues
    repo_pivots = _repo_pivots_mapping(pivots, issues)
    available_pivot_ids = {f'repo.{name}' for name in repo_pivots}
    resolver_mapping = _mapping(resolver, label='resolver')
    default_pivot = str(resolver_mapping.get('default_pivot') or '').strip()
    if default_pivot and default_pivot not in available_pivot_ids:
        issues.append(
            'pivot registry resolver.default_pivot references unknown pivot: {0}'.format(
                default_pivot
            )
        )
    path_order = resolver_mapping.get('path_order')
    if isinstance(path_order, list):
        for raw_pivot_id in path_order:
            pivot_id = str(raw_pivot_id or '').strip()
            if pivot_id and pivot_id not in available_pivot_ids:
                issues.append(
                    'pivot registry resolver.path_order references unknown pivot: {0}'.format(
                        pivot_id
                    )
                )
    return issues


def _repo_pivots_mapping(pivots: object, issues: List[str]) -> Dict[str, object]:
    pivots_mapping = _mapping(pivots, label='pivots')
    raw_repo_pivots = pivots_mapping.get('repo')
    if raw_repo_pivots is not None:
        return _mapping(raw_repo_pivots, label='pivots.repo')
    issues.append('pivot registry field `pivots.repo` must be a mapping.')
    return {}


def _translate_pivots_to_profile(payload: Dict[str, object]) -> Dict[str, object]:
    """Translate the pivot-native kernel registry into the subject-native planning view.

    Args:
        payload (Dict[str, object]): The raw pivots payload.

    Returns:
        Dict[str, object]: The translated profile payload.
    """
    resolver = _mapping(payload.get('resolver'), label='resolver')
    registry = _mapping(payload.get('registry'), label='registry')
    pivots = _mapping(payload.get('pivots'), label='pivots')
    repo_pivots = _mapping(pivots.get('repo'), label='pivots.repo')
    default_subject = str(resolver.get('default_pivot') or '').strip() or 'repo.capability'
    subject_path_order = []
    for pivot_id in _string_list(resolver.get('path_order')):
        if pivot_id not in subject_path_order:
            subject_path_order.append(pivot_id)

    subjects: Dict[str, Dict[str, object]] = {}
    for pivot_name, raw_pivot in repo_pivots.items():
        pivot_payload = _mapping(raw_pivot, label='pivot {0}'.format(pivot_name))
        measure = _mapping(
            pivot_payload.get('measure'),
            label='pivot {0}.measure'.format(pivot_name),
        )
        pivot_id = 'repo.{0}'.format(pivot_name)
        claim_id = _PIVOT_TO_CLAIM_ID.get(pivot_id)
        if not claim_id:
            continue
        owner_globs = list(_string_list(pivot_payload.get('scope')))
        proof_sets = list(_string_list(measure.get('prove')))
        projection_sets = list(_string_list(measure.get('derive')))
        construction_sets = list(_string_list(measure.get('construct')))
        earliest_stage = str(measure.get('earliest_stage') or '')
        supports_changed_only = bool(measure.get('changed_only'))
        exception_policy = str(pivot_payload.get('exception_policy') or '')
        description = str(pivot_payload.get('purpose') or '')
        subjects[pivot_id] = {
            'claim_id': claim_id,
            'description': description,
            'owner_globs': owner_globs,
            'proof_sets': proof_sets,
            'projection_sets': projection_sets,
            'construction_sets': construction_sets,
            'earliest_stage': earliest_stage,
            'supports_changed_only': supports_changed_only,
            'exception_policy': exception_policy,
        }

    compiler = _mapping(payload.get('compiler'), label='compiler')
    return {
        'meta': _mapping(payload.get('meta'), label='meta'),
        'targets': _mapping(payload.get('targets'), label='targets'),
        'stages': _mapping(payload.get('stages'), label='stages'),
        'stage_rules': _mapping(payload.get('stage_rules'), label='stage_rules'),
        'resolver': {
            'default_subject': default_subject,
            'subject_path_order': subject_path_order,
        },
        'compiler': {
            'entrypoint': str(compiler.get('entrypoint') or ''),
            'plan_json': str(compiler.get('plan_json') or ''),
            'chronicle_jsonl': str(compiler.get('chronicle_jsonl') or ''),
        },
        'principle_registry': _mapping(
            payload.get('principle_registry'),
            label='principle_registry',
        ),
        'subjects': subjects,
        'proof_sets': _mapping(
            registry.get('proof_sets'),
            label='registry.proof_sets',
        ),
        'projection_sets': _mapping(
            registry.get('projection_sets'),
            label='registry.projection_sets',
        ),
        'construction_sets': _mapping(
            registry.get('construction_sets', {}),
            label='registry.construction_sets',
        ),
    }
