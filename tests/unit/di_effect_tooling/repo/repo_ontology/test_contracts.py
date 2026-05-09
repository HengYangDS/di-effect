"""Tests for shared RepoOS binding and identifier helpers."""

# ============================================================================
# Imports
# ============================================================================

from unittest.mock import patch

import pytest

import di_effect_tooling.repo.repo_ontology.bindings as repoos_bindings
import di_effect_tooling.repo.repo_ontology.identifiers as repoos_identifiers
from tests._namespace import TestNamespace

# ============================================================================
# Tests
# ============================================================================


def test_repo_contract_binding_indexes_reads_repo_ontology() -> None:
    ontology = TestNamespace(
        asset_kinds=(
            TestNamespace(name='Action', id_prefix='act'),
            TestNamespace(name='Package', id_prefix='pkg'),
        ),
        surface_roles=(
            TestNamespace(role='actions', primary_asset_kind='Action'),
            TestNamespace(role='assemblies', primary_asset_kind='Package'),
        ),
    )

    with patch.object(repoos_bindings, 'load_repo_ontology_strict', return_value=ontology):
        prefixes, role_asset_kinds = repoos_bindings.repo_contract_binding_indexes()

    assert prefixes == {'Action': 'act', 'Package': 'pkg'}
    assert role_asset_kinds == {'actions': {'Action'}, 'assemblies': {'Package'}}


def test_repo_asset_kind_prefixes_reads_repo_ontology() -> None:
    ontology = TestNamespace(
        asset_kinds=(
            TestNamespace(name='Action', id_prefix='act'),
            TestNamespace(name='Package', id_prefix='pkg'),
        ),
        surface_roles=(),
    )

    with patch.object(repoos_bindings, 'load_repo_ontology_strict', return_value=ontology):
        prefixes = repoos_bindings.repo_asset_kind_prefixes()

    assert prefixes == {'Action': 'act', 'Package': 'pkg'}


def test_resolve_asset_kind_prefix_returns_expected_prefix() -> None:
    assert (
        repoos_bindings.resolve_asset_kind_prefix(
            'Action',
            asset_kind_prefixes={'Action': 'act'},
            field='contracts.action_asset_kind',
        )
        == 'act'
    )


def test_resolve_asset_kind_prefix_rejects_unknown_asset_kind() -> None:
    with pytest.raises(ValueError, match='unknown RepoOS asset kind'):
        repoos_bindings.resolve_asset_kind_prefix(
            'Unknown',
            asset_kind_prefixes={'Action': 'act'},
            field='contracts.action_asset_kind',
        )


def test_validate_repo_contract_binding_returns_expected_prefix() -> None:
    prefix = repoos_bindings.validate_repo_contract_binding(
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
        repoos_bindings.validate_repo_contract_binding(
            asset_kind='Unknown',
            surface_role='actions',
            asset_kind_prefixes={'Action': 'act'},
            role_asset_kinds={'actions': {'Action'}},
            asset_field='contracts.action_asset_kind',
            role_field='contracts.action_surface_role',
        )


def test_validate_repo_contract_binding_rejects_incompatible_surface_role() -> None:
    with pytest.raises(ValueError, match='surface role'):
        repoos_bindings.validate_repo_contract_binding(
            asset_kind='Action',
            surface_role='assemblies',
            asset_kind_prefixes={'Action': 'act'},
            role_asset_kinds={'assemblies': {'Package'}},
            asset_field='contracts.action_asset_kind',
            role_field='contracts.action_surface_role',
        )


def test_name_from_prefixed_id_returns_suffix() -> None:
    assert (
        repoos_identifiers.name_from_prefixed_id(
            'pkg:di-effect-tooling',
            prefix='pkg',
            field='source_scope.allowed_target_ids',
        )
        == 'di-effect-tooling'
    )


def test_validate_prefixed_id_rejects_wrong_prefix() -> None:
    with pytest.raises(ValueError, match="must start with 'pkg:'"):
        repoos_identifiers.validate_prefixed_id(
            'act:demo',
            prefix='pkg',
            field='source_scope.allowed_target_ids',
        )
