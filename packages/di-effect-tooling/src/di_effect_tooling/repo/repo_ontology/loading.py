"""Repo ontology loading helpers.

Responsibility: decode tracked RepoOS TOML inputs into typed ontology records.
Usage: import from generators and validators that need canonical RepoOS payloads.
Boundary: local file reads and in-memory parsing only; no compiled-view rendering.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Callable
from typing import Dict
from typing import Optional
from typing import Tuple

from di_effect_stdlib.config.loaders.formats.toml import load_toml_mapping
from di_effect_tooling.repo.repo_ontology.model.authority import RepoAuthorityContract
from di_effect_tooling.repo.repo_ontology.model.catalog import RepoAssetKind
from di_effect_tooling.repo.repo_ontology.model.catalog import RepoRelationType
from di_effect_tooling.repo.repo_ontology.model.constants import REPO_ASSET_KINDS_PATH
from di_effect_tooling.repo.repo_ontology.model.constants import REPO_AUTHORITY_CONTRACTS_PATH
from di_effect_tooling.repo.repo_ontology.model.constants import REPO_PROJECTION_CONTRACTS_PATH
from di_effect_tooling.repo.repo_ontology.model.constants import REPO_RELATION_TYPES_PATH
from di_effect_tooling.repo.repo_ontology.model.constants import REPO_SURFACE_ROLES_PATH
from di_effect_tooling.repo.repo_ontology.model.coverage import RepoCoverageTaxonomy
from di_effect_tooling.repo.repo_ontology.model.ontology import RepoOntology
from di_effect_tooling.repo.repo_ontology.model.projections import RepoProjectionContract
from di_effect_tooling.repo.repo_ontology.model.surfaces import RepoSurfaceCoverage
from di_effect_tooling.repo.repo_ontology.model.surfaces import RepoSurfaceRole
from di_effect_tooling.repo.repo_ontology.validation.core import validate_repo_ontology
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.repo.runtime.policy.paths import normalize_rel_path

# ============================================================================
# Types and Constants
# ============================================================================

_TRANSITION_KIND_BY_PLANE = {
    'proof': 'proof_transition',
    'realization': 'realization_transition',
    'rule': 'rule_transition',
    'state': 'state_transition',
    'truth': 'truth_transition',
}
_CONTRACT_KIND_BY_EXACT_PATH = {
    '.config/tooling/repo/action_profile_contracts.toml': 'action_policy',
    '.config/tooling/repo/artifacts.toml': 'projection_policy',
    '.config/tooling/repo/command_literals.toml': 'command_policy',
    '.gitlab-ci.yml': 'ci_policy',
    'README.md': 'docs_control',
    'docs/README.md': 'docs_control',
    'docs/guides/reference/autonomous-execution.md': 'runbook',
    'docs/guides/reference/runbook-registry.md': 'runbook',
    'examples/README.md': 'package_policy',
    'system/routing.toml': 'routing_policy',
}
_CONTRACT_KIND_BY_PREFIX = (
    (('system',), 'kernel_authority'),
    (('openspec/specs',), 'capability_truth'),
    (('openspec',), 'lifecycle_policy'),
    (('docs/adr', 'docs/dec'), 'decision_truth'),
    (('docs/_meta',), 'docs_control'),
    (('docs/_generated', 'var/artifacts'), 'projection_policy'),
    (('.config/tooling/repo/meta',), 'repo_meta'),
    (('.config/ci',), 'ci_policy'),
    (('.github', '.gitlab'), 'remote_policy'),
    (('.config',), 'machine_policy'),
    (('packages',), 'package_policy'),
    (('resources',), 'resource_policy'),
    (('tools', '.githooks'), 'runtime_policy'),
    (('AGENTS.md', 'rules'), 'agent_entrypoint'),
    (('skills',), 'skill_policy'),
    (('tests',), 'proof_policy'),
    (('var',), 'state_record'),
)
_COMMAND_EVIDENCE_PREFIXES = (
    './di-effect ',
    'di-effect ',
    'git ',
    'mypy ',
    'openspec ',
    'pyright ',
    'pytest ',
    'python ',
    'python3 ',
    'ruff ',
    'ty ',
    'uv ',
)
_STOP_KIND_BY_KEYWORDS = (
    (('activation', 'skill'), 'activation_gap'),
    (('conflict',), 'authority_conflict'),
    (('boundary', 'leak', 'private'), 'boundary_breach'),
    (('command',), 'command_drift'),
    (('lifecycle', 'archive'), 'lifecycle_drift'),
    (('unowned', 'unregistered', 'duplicate'), 'ownership_drift'),
    (('publish', 'remote'), 'publication_breach'),
    (('runtime', 'schedule'), 'runtime_drift'),
    (('schema', 'malformed', 'invalid'), 'schema_drift'),
    (('state', 'manual'), 'state_truth_leak'),
    (('drift', 'stale', 'mismatch'), 'projection_drift'),
)

# ============================================================================
# Public API
# ============================================================================


def load_repo_ontology(root: Optional[Path] = None) -> RepoOntology:
    """Load canonical RepoOS records from tracked RepoOS inputs."""
    resolved_root = (root or repo_root()).resolve()
    asset_payload = _load_toml_table(resolved_root / REPO_ASSET_KINDS_PATH)
    relation_payload = _load_toml_table(resolved_root / REPO_RELATION_TYPES_PATH)
    surface_payload = _load_toml_table(resolved_root / REPO_SURFACE_ROLES_PATH)
    projection_payload = _load_toml_table(resolved_root / REPO_PROJECTION_CONTRACTS_PATH)
    authority_payload = _load_toml_table(resolved_root / REPO_AUTHORITY_CONTRACTS_PATH)
    surface_roles = _load_surface_roles(surface_payload.get('surface', []))
    return RepoOntology(
        root=resolved_root.as_posix(),
        asset_kinds=_load_asset_kinds(asset_payload.get('kind', [])),
        relation_types=_load_relation_types(relation_payload.get('relation', [])),
        surface_roles=surface_roles,
        projection_contracts=_load_projection_contracts(projection_payload.get('projection', [])),
        authority_contracts=_load_authority_contracts(authority_payload.get('authority', [])),
        coverage_taxonomy=_load_coverage_taxonomy(surface_payload.get('coverage_taxonomy', {})),
        surface_coverages=_load_surface_coverages(
            surface_payload.get('coverage', []),
            surface_roles=surface_roles,
        ),
    )


def load_repo_ontology_strict(root: Optional[Path] = None) -> RepoOntology:
    """Load RepoOS records and raise when semantic validation fails."""
    ontology = load_repo_ontology(root)
    issues = validate_repo_ontology(ontology)
    if issues:
        raise ValueError('; '.join(issues))
    return ontology


# ============================================================================
# Private Helpers
# ============================================================================


def _load_toml_table(path: Path) -> Dict[str, object]:
    """Load one TOML file as a table payload."""
    try:
        return load_toml_mapping(path, encoding='utf-8')
    except FileNotFoundError:
        raise
    except TypeError as exc:
        raise TypeError(f'RepoOS TOML must decode to a table: {path.as_posix()}') from exc
    except Exception as exc:
        raise ValueError(f'invalid RepoOS TOML: {path.as_posix()}') from exc


def _table_rows(raw: object, *, field: str) -> Tuple[Dict[str, object], ...]:
    """Return one tuple of TOML table rows."""
    if not isinstance(raw, list):
        raise TypeError(f'RepoOS field `{field}` must be a list[table]')
    rows = []
    for item in raw:
        if not isinstance(item, dict):
            raise TypeError(f'RepoOS field `{field}` must be a list[table]')
        rows.append(dict(item))
    return tuple(rows)


def _required_string(raw: object, *, field: str) -> str:
    """Return one required normalized string."""
    if not isinstance(raw, str):
        raise TypeError(f'RepoOS field `{field}` must be a string')
    value = raw.strip()
    if not value:
        raise ValueError(f'RepoOS field `{field}` must not be blank')
    return value


def _path_string(raw: object, *, field: str) -> str:
    return normalize_rel_path(_required_string(raw, field=field))


def _string_tuple(
    raw: object,
    *,
    field: str,
    normalize_paths: bool = False,
) -> Tuple[str, ...]:
    """Return one normalized tuple of strings."""
    if not isinstance(raw, list):
        raise TypeError(f'RepoOS field `{field}` must be a list[str]')
    values = []
    for item in raw:
        if not isinstance(item, str):
            raise TypeError(f'RepoOS field `{field}` must be a list[str]')
        token = normalize_rel_path(item) if normalize_paths else item.strip()
        if token:
            values.append(token)
    return tuple(values)


def _optional_string(raw: object, *, field: str) -> str:
    if raw in (None, ''):
        return ''
    return _required_string(raw, field=field)


def _coverage_kinds(
    raw: object,
    *,
    field: str,
    values: Tuple[str, ...],
    infer_kind: Callable[[str], str],
) -> Tuple[str, ...]:
    kinds = _string_tuple(raw, field=field)
    if kinds:
        return kinds
    return tuple(infer_kind(value) for value in values)


def _kind_from_prefix(value: str, default: str) -> str:
    for prefixes, kind in _CONTRACT_KIND_BY_PREFIX:
        if value.startswith(prefixes):
            return kind
    return default


def _kind_from_keywords(value: str, default: str) -> str:
    for keywords, kind in _STOP_KIND_BY_KEYWORDS:
        if any(keyword in value for keyword in keywords):
            return kind
    return default


def _infer_contract_kind(path: str) -> str:
    normalized_path = normalize_rel_path(path)
    exact_kind = _CONTRACT_KIND_BY_EXACT_PATH.get(normalized_path)
    if exact_kind:
        return exact_kind
    return _kind_from_prefix(normalized_path, 'machine_policy')


def _infer_evidence_kind(value: str) -> str:
    evidence_ref = str(value or '').strip()
    if evidence_ref.startswith('var/'):
        return 'file_record' if Path(evidence_ref).suffix else 'directory_record'
    if evidence_ref.endswith('/'):
        return 'directory_record'
    if evidence_ref.startswith(_COMMAND_EVIDENCE_PREFIXES):
        return 'command_gate'
    return 'artifact_gate'


def _infer_transition_kind(role: Optional[RepoSurfaceRole]) -> str:
    if role is None:
        return 'projection_transition'
    if role.role == 'generated_views' or role.primary_asset_kind == 'GeneratedView':
        return 'projection_transition'
    return _TRANSITION_KIND_BY_PLANE.get(role.plane, 'projection_transition')


def _infer_stop_kind(value: str) -> str:
    message = str(value or '').lower()
    return _kind_from_keywords(message, 'evidence_gap')


def _string_keyed_table(raw: object, *, field: str) -> Dict[str, object]:
    """Return one string-keyed TOML table."""
    if not isinstance(raw, dict):
        raise TypeError(f'RepoOS field `{field}` must be a table')
    values: Dict[str, object] = {}
    for key, value in raw.items():
        if not isinstance(key, str):
            raise TypeError(f'RepoOS field `{field}` must use string keys')
        values[key] = value
    return values


def _load_asset_kinds(raw: object) -> Tuple[RepoAssetKind, ...]:
    rows = _table_rows(raw, field='kind')
    return tuple(
        RepoAssetKind(
            name=_required_string(item.get('name', ''), field='kind.name'),
            id_prefix=_required_string(item.get('id_prefix', ''), field='kind.id_prefix'),
            default_plane=_required_string(
                item.get('default_plane', ''),
                field='kind.default_plane',
            ),
            default_authority=_required_string(
                item.get('default_authority', ''),
                field='kind.default_authority',
            ),
            description=_required_string(item.get('description', ''), field='kind.description'),
            canonical_roots=_string_tuple(
                item.get('canonical_roots', []),
                field='kind.canonical_roots',
                normalize_paths=True,
            ),
        )
        for item in rows
    )


def _load_relation_types(raw: object) -> Tuple[RepoRelationType, ...]:
    rows = _table_rows(raw, field='relation')
    return tuple(
        RepoRelationType(
            name=_required_string(item.get('name', ''), field='relation.name'),
            description=_required_string(item.get('description', ''), field='relation.description'),
        )
        for item in rows
    )


def _load_surface_roles(raw: object) -> Tuple[RepoSurfaceRole, ...]:
    rows = _table_rows(raw, field='surface')
    return tuple(
        RepoSurfaceRole(
            path=_path_string(item.get('path', ''), field='surface.path'),
            plane=_required_string(item.get('plane', ''), field='surface.plane'),
            role=_required_string(item.get('role', ''), field='surface.role'),
            primary_asset_kind=_required_string(
                item.get('primary_asset_kind', ''),
                field='surface.primary_asset_kind',
            ),
            notes=_required_string(item.get('notes', ''), field='surface.notes'),
        )
        for item in rows
    )


def _load_coverage_taxonomy(raw: object) -> RepoCoverageTaxonomy:
    table = _string_keyed_table(raw, field='coverage_taxonomy')
    return RepoCoverageTaxonomy(
        contract_kinds=_string_tuple(
            table.get('contract_kinds', []),
            field='coverage_taxonomy.contract_kinds',
        ),
        evidence_kinds=_string_tuple(
            table.get('evidence_kinds', []),
            field='coverage_taxonomy.evidence_kinds',
        ),
        transition_kinds=_string_tuple(
            table.get('transition_kinds', []),
            field='coverage_taxonomy.transition_kinds',
        ),
        stop_kinds=_string_tuple(
            table.get('stop_kinds', []),
            field='coverage_taxonomy.stop_kinds',
        ),
    )


def _load_surface_coverages(
    raw: object,
    *,
    surface_roles: Tuple[RepoSurfaceRole, ...],
) -> Tuple[RepoSurfaceCoverage, ...]:
    rows = _table_rows(raw, field='coverage')
    roles_by_path = {role.path: role for role in surface_roles}
    coverages = []
    for item in rows:
        surface_path = _path_string(item.get('surface_path', ''), field='coverage.surface_path')
        coverages.append(
            _load_surface_coverage(
                item,
                surface_path=surface_path,
                surface_role=roles_by_path.get(surface_path),
            )
        )
    return tuple(coverages)


def _load_surface_coverage(
    item: Dict[str, object],
    *,
    surface_path: str,
    surface_role: Optional[RepoSurfaceRole],
) -> RepoSurfaceCoverage:
    contracts = _string_tuple(
        item.get('contracts', []),
        field='coverage.contracts',
        normalize_paths=True,
    )
    evidence = _string_tuple(item.get('evidence', []), field='coverage.evidence')
    transition = _required_string(
        item.get('transition', ''),
        field='coverage.transition',
    )
    stop = _required_string(item.get('stop', ''), field='coverage.stop')
    return RepoSurfaceCoverage(
        surface_path=surface_path,
        subject=_required_string(item.get('subject', ''), field='coverage.subject'),
        contracts=contracts,
        contract_kinds=_coverage_kinds(
            item.get('contract_kinds', []),
            field='coverage.contract_kinds',
            values=contracts,
            infer_kind=_infer_contract_kind,
        ),
        transition=transition,
        transition_kind=_optional_string(
            item.get('transition_kind', ''),
            field='coverage.transition_kind',
        )
        or _infer_transition_kind(surface_role),
        evidence=evidence,
        evidence_kinds=_coverage_kinds(
            item.get('evidence_kinds', []),
            field='coverage.evidence_kinds',
            values=evidence,
            infer_kind=_infer_evidence_kind,
        ),
        stop=stop,
        stop_kind=_optional_string(item.get('stop_kind', ''), field='coverage.stop_kind')
        or _infer_stop_kind(stop),
    )


def _load_projection_contracts(raw: object) -> Tuple[RepoProjectionContract, ...]:
    rows = _table_rows(raw, field='projection')
    return tuple(
        RepoProjectionContract(
            name=_required_string(item.get('name', ''), field='projection.name'),
            owner=_required_string(item.get('owner', ''), field='projection.owner'),
            canonical_inputs=_string_tuple(
                item.get('canonical_inputs', []),
                field='projection.canonical_inputs',
                normalize_paths=True,
            ),
            outputs=_string_tuple(
                item.get('outputs', []),
                field='projection.outputs',
                normalize_paths=True,
            ),
            authority=_required_string(item.get('authority', ''), field='projection.authority'),
            rule=_required_string(item.get('rule', ''), field='projection.rule'),
        )
        for item in rows
    )


def _load_authority_contracts(raw: object) -> Tuple[RepoAuthorityContract, ...]:
    rows = _table_rows(raw, field='authority')
    return tuple(
        RepoAuthorityContract(
            name=_required_string(item.get('name', ''), field='authority.name'),
            owner=_required_string(item.get('owner', ''), field='authority.owner'),
            owner_path=_path_string(item.get('owner_path', ''), field='authority.owner_path'),
            realization_paths=_string_tuple(
                item.get('realization_paths', []),
                field='authority.realization_paths',
                normalize_paths=True,
            ),
            derived_paths=_string_tuple(
                item.get('derived_paths', []),
                field='authority.derived_paths',
                normalize_paths=True,
            ),
            exception_policy=_required_string(
                item.get('exception_policy', ''),
                field='authority.exception_policy',
            ),
            notes=_required_string(item.get('notes', ''), field='authority.notes'),
        )
        for item in rows
    )
