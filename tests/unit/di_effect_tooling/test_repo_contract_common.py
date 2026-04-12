"""Tests for shared RepoOS contract helpers."""

# ============================================================================
# Imports
# ============================================================================

from types import SimpleNamespace
from unittest.mock import patch

import pytest

import di_effect_tooling.repo._repo_contract_common as _repo_contract_common

# ============================================================================
# Tests
# ============================================================================


def test_repo_contract_binding_indexes_reads_repo_ontology() -> None:
    ontology = SimpleNamespace(
        asset_kinds=(
            SimpleNamespace(name='Action', id_prefix='act'),
            SimpleNamespace(name='Package', id_prefix='pkg'),
        ),
        surface_roles=(
            SimpleNamespace(role='actions', primary_asset_kind='Action'),
            SimpleNamespace(role='assemblies', primary_asset_kind='Package'),
        ),
    )

    with patch.object(_repo_contract_common, 'load_repo_ontology_strict', return_value=ontology):
        prefixes, role_asset_kinds = _repo_contract_common.repo_contract_binding_indexes()

    assert prefixes == {'Action': 'act', 'Package': 'pkg'}
    assert role_asset_kinds == {'actions': {'Action'}, 'assemblies': {'Package'}}


def test_repo_asset_kind_prefixes_reads_repo_ontology() -> None:
    ontology = SimpleNamespace(
        asset_kinds=(
            SimpleNamespace(name='Action', id_prefix='act'),
            SimpleNamespace(name='Package', id_prefix='pkg'),
        ),
        surface_roles=(),
    )

    with patch.object(_repo_contract_common, 'load_repo_ontology_strict', return_value=ontology):
        prefixes = _repo_contract_common.repo_asset_kind_prefixes()

    assert prefixes == {'Action': 'act', 'Package': 'pkg'}


def test_resolve_asset_kind_prefix_returns_expected_prefix() -> None:
    assert (
        _repo_contract_common.resolve_asset_kind_prefix(
            'Action',
            asset_kind_prefixes={'Action': 'act'},
            field='contracts.action_asset_kind',
        )
        == 'act'
    )


def test_resolve_asset_kind_prefix_rejects_unknown_asset_kind() -> None:
    with pytest.raises(ValueError, match='unknown RepoOS asset kind'):
        _repo_contract_common.resolve_asset_kind_prefix(
            'Unknown',
            asset_kind_prefixes={'Action': 'act'},
            field='contracts.action_asset_kind',
        )


def test_validate_repo_contract_binding_returns_expected_prefix() -> None:
    prefix = _repo_contract_common.validate_repo_contract_binding(
        asset_kind='Action',
        surface_role='actions',
        asset_kind_prefixes={'Action': 'act'},
        role_asset_kinds={'actions': {'Action'}},
        asset_field='contracts.action_asset_kind',
        role_field='contracts.action_surface_role',
    )

    assert prefix == 'act'


def test_validate_repo_contract_binding_rejects_unknown_asset_kind() -> None:
    with pytest.raises(ValueError, match='unknown RepoOS asset kind'):
        _repo_contract_common.validate_repo_contract_binding(
            asset_kind='Unknown',
            surface_role='actions',
            asset_kind_prefixes={'Action': 'act'},
            role_asset_kinds={'actions': {'Action'}},
            asset_field='contracts.action_asset_kind',
            role_field='contracts.action_surface_role',
        )


def test_validate_repo_contract_binding_rejects_incompatible_surface_role() -> None:
    with pytest.raises(ValueError, match='surface role'):
        _repo_contract_common.validate_repo_contract_binding(
            asset_kind='Action',
            surface_role='assemblies',
            asset_kind_prefixes={'Action': 'act'},
            role_asset_kinds={'assemblies': {'Package'}},
            asset_field='contracts.action_asset_kind',
            role_field='contracts.action_surface_role',
        )


def test_name_from_prefixed_id_returns_suffix() -> None:
    assert (
        _repo_contract_common.name_from_prefixed_id(
            'pkg:di-effect-tooling',
            prefix='pkg',
            field='source_scope.allowed_target_ids',
        )
        == 'di-effect-tooling'
    )


def test_validate_prefixed_id_rejects_wrong_prefix() -> None:
    with pytest.raises(ValueError, match="must start with 'pkg:'"):
        _repo_contract_common.validate_prefixed_id(
            'act:demo',
            prefix='pkg',
            field='source_scope.allowed_target_ids',
        )
