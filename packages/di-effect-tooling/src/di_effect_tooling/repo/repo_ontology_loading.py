"""Repo ontology loading helpers.

Responsibility: decode tracked RepoOS TOML inputs into typed ontology records.
Usage: import from generators and validators that need canonical RepoOS payloads.
Boundary: local file reads and in-memory parsing only; no compiled-view rendering.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import Optional
from typing import Tuple

from di_effect_compat.toml import tomllib
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.repo.policy_loader import normalize_rel_path
from di_effect_tooling.repo.repo_ontology_catalog_models import RepoAssetKind
from di_effect_tooling.repo.repo_ontology_catalog_models import RepoRelationType
from di_effect_tooling.repo.repo_ontology_constants import REPO_ASSET_KINDS_PATH
from di_effect_tooling.repo.repo_ontology_constants import REPO_AUTHORITY_CONTRACTS_PATH
from di_effect_tooling.repo.repo_ontology_constants import REPO_PROJECTION_CONTRACTS_PATH
from di_effect_tooling.repo.repo_ontology_constants import REPO_RELATION_TYPES_PATH
from di_effect_tooling.repo.repo_ontology_constants import REPO_SURFACE_ROLES_PATH
from di_effect_tooling.repo.repo_ontology_contract_models import RepoAuthorityContract
from di_effect_tooling.repo.repo_ontology_contract_models import RepoOntology
from di_effect_tooling.repo.repo_ontology_surface_models import RepoProjectionContract
from di_effect_tooling.repo.repo_ontology_surface_models import RepoSurfaceRole
from di_effect_tooling.repo.repo_ontology_validation import validate_repo_ontology
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'load_repo_ontology',
    'load_repo_ontology_strict',
]

# ============================================================================
# Public API
# ============================================================================


def load_repo_ontology(root: Optional[Path] = None) -> RepoOntology:
    """Load canonical RepoOS records from tracked RepoOS inputs.

    Args:
        root (Optional[Path]): Repository root override.

    Returns:
        RepoOntology: Loaded RepoOS records.
    """
    resolved_root = (root or repo_root()).resolve()
    asset_payload = _load_toml_table(resolved_root / REPO_ASSET_KINDS_PATH)
    relation_payload = _load_toml_table(resolved_root / REPO_RELATION_TYPES_PATH)
    surface_payload = _load_toml_table(resolved_root / REPO_SURFACE_ROLES_PATH)
    projection_payload = _load_toml_table(resolved_root / REPO_PROJECTION_CONTRACTS_PATH)
    authority_payload = _load_toml_table(resolved_root / REPO_AUTHORITY_CONTRACTS_PATH)
    return RepoOntology(
        root=resolved_root.as_posix(),
        asset_kinds=_load_asset_kinds(asset_payload.get('kind', [])),
        relation_types=_load_relation_types(relation_payload.get('relation', [])),
        surface_roles=_load_surface_roles(surface_payload.get('surface', [])),
        projection_contracts=_load_projection_contracts(projection_payload.get('projection', [])),
        authority_contracts=_load_authority_contracts(authority_payload.get('authority', [])),
    )


def load_repo_ontology_strict(root: Optional[Path] = None) -> RepoOntology:
    """Load RepoOS records and raise when semantic validation fails.

    Args:
        root (Optional[Path]): Repository root override.

    Returns:
        RepoOntology: Loaded and validated RepoOS records.

    Raises:
        ValueError: If validation issues are found.
    """
    ontology = load_repo_ontology(root)
    issues = validate_repo_ontology(ontology)
    if issues:
        raise ValueError('; '.join(issues))
    return ontology


# ============================================================================
# Private Helpers
# ============================================================================


def _load_toml_table(path: Path) -> Dict[str, object]:
    """Load one TOML file as a table payload.

    Args:
        path (Path): Filesystem path.

    Returns:
        Dict[str, object]: Computed result.

    Raises:
        FileNotFoundError: Raised when the operation fails.
        ValueError: Raised when the operation fails.
        TypeError: Raised when the operation fails.
    """
    try:
        payload = tomllib.loads(read_text(path, encoding='utf-8-sig'))
    except FileNotFoundError:
        raise
    except Exception as exc:
        raise ValueError(f'invalid RepoOS TOML: {path.as_posix()}') from exc
    if not isinstance(payload, dict):
        raise TypeError(f'RepoOS TOML must decode to a table: {path.as_posix()}')
    return payload


def _table_rows(raw: object, *, field: str) -> Tuple[Dict[str, object], ...]:
    """Return one tuple of TOML table rows.

    Args:
        raw (object): Input raw.
        field (str): Input field.

    Returns:
        Tuple[Dict[str, object], ...]: Computed result.

    Raises:
        TypeError: Raised when the operation fails.
    """
    if not isinstance(raw, list):
        raise TypeError(f'RepoOS field `{field}` must be a list[table]')
    rows = []
    for item in raw:
        if not isinstance(item, dict):
            raise TypeError(f'RepoOS field `{field}` must be a list[table]')
        rows.append(dict(item))
    return tuple(rows)


def _required_string(raw: object, *, field: str) -> str:
    """Return one required normalized string.

    Args:
        raw (object): Input raw.
        field (str): Input field.

    Returns:
        str: Computed result.

    Raises:
        TypeError: Raised when the operation fails.
        ValueError: Raised when the operation fails.
    """
    if not isinstance(raw, str):
        raise TypeError(f'RepoOS field `{field}` must be a string')
    value = raw.strip()
    if not value:
        raise ValueError(f'RepoOS field `{field}` must not be blank')
    return value


def _path_string(raw: object, *, field: str) -> str:
    """Return one normalized relative path string.

    Args:
        raw (object): Input raw.
        field (str): Input field.

    Returns:
        str: Computed result.
    """
    return normalize_rel_path(_required_string(raw, field=field))


def _string_tuple(
    raw: object,
    *,
    field: str,
    normalize_paths: bool = False,
) -> Tuple[str, ...]:
    """Return one normalized tuple of strings.

    Args:
        raw (object): Input raw.
        field (str): Input field.
        normalize_paths (bool): Input normalize paths.

    Returns:
        Tuple[str, ...]: Computed result.

    Raises:
        TypeError: Raised when the operation fails.
    """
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


def _load_asset_kinds(raw: object) -> Tuple[RepoAssetKind, ...]:
    """Return loaded asset-kind rows.

    Args:
        raw (object): Input raw.

    Returns:
        Tuple[RepoAssetKind, ...]: Computed result.
    """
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
    """Return loaded relation-type rows.

    Args:
        raw (object): Input raw.

    Returns:
        Tuple[RepoRelationType, ...]: Computed result.
    """
    rows = _table_rows(raw, field='relation')
    return tuple(
        RepoRelationType(
            name=_required_string(item.get('name', ''), field='relation.name'),
            description=_required_string(item.get('description', ''), field='relation.description'),
        )
        for item in rows
    )


def _load_surface_roles(raw: object) -> Tuple[RepoSurfaceRole, ...]:
    """Return loaded surface-role rows.

    Args:
        raw (object): Input raw.

    Returns:
        Tuple[RepoSurfaceRole, ...]: Computed result.
    """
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


def _load_projection_contracts(raw: object) -> Tuple[RepoProjectionContract, ...]:
    """Return loaded projection-contract rows.

    Args:
        raw (object): Input raw.

    Returns:
        Tuple[RepoProjectionContract, ...]: Computed result.
    """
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
    """Return loaded authority-contract rows.

    Args:
        raw (object): Input raw.

    Returns:
        Tuple[RepoAuthorityContract, ...]: Computed result.
    """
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
