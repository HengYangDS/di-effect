"""Tests for package metadata policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib

import pytest

import di_effect_tooling.repo.package_metadata_policy as package_metadata_policy
from tests._toml import write_toml_text_file

# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded():
    assert package_metadata_policy.PACKAGE_METADATA_CANONICAL_PACKAGE == 'di-effect-core'
    assert package_metadata_policy.PACKAGE_TOPOLOGY_BY_NAME['di-effect-core'].track == 'shared'
    assert package_metadata_policy.PACKAGE_TOPOLOGY_BY_NAME['di-effect-core'].role == 'kernel'
    assert package_metadata_policy.PACKAGE_TOPOLOGY_BY_NAME['di-effect-core'].disposition == 'keep'
    assert package_metadata_policy.PACKAGE_TOPOLOGY_BY_NAME['di-effect-async'].target == (
        'di-effect-core'
    )


def test_policy_can_load_external_toml(monkeypatch, tmp_path):
    policy_path = tmp_path / 'package_metadata.toml'
    write_toml_text_file(
        policy_path,
        '\n'.join(
            [
                '[defaults]',
                'canonical_package = "di-effect-foo"',
                '',
                '[[package]]',
                'name = "di-effect-foo"',
                'track = "capability"',
                'role = "subject"',
                'disposition = "keep"',
                'reason = "external override"',
                '',
                '[[package]]',
                'name = "di-effect-bar"',
                'track = "shared"',
                'role = "foundation"',
                'disposition = "fold"',
                'target = "di-effect-foo"',
                'reason = "fold to foo"',
                '',
            ]
        ),
    )
    monkeypatch.setenv('DI_EFFECT_PACKAGE_METADATA_POLICY_PATH', str(policy_path))
    module = importlib.reload(package_metadata_policy)
    try:
        assert module.PACKAGE_METADATA_CANONICAL_PACKAGE == 'di-effect-foo'
        assert module.PACKAGE_TOPOLOGY_BY_NAME['di-effect-bar'].target == 'di-effect-foo'
    finally:
        monkeypatch.delenv('DI_EFFECT_PACKAGE_METADATA_POLICY_PATH', raising=False)
        importlib.reload(module)


def test_policy_rejects_fold_without_target(monkeypatch, tmp_path):
    policy_path = tmp_path / 'package_metadata.toml'
    write_toml_text_file(
        policy_path,
        '\n'.join(
            [
                '[defaults]',
                'canonical_package = "di-effect-core"',
                '',
                '[[package]]',
                'name = "di-effect-async"',
                'track = "shared"',
                'role = "kernel"',
                'disposition = "fold"',
                'reason = "invalid fold"',
                '',
            ]
        ),
    )
    monkeypatch.setenv('DI_EFFECT_PACKAGE_METADATA_POLICY_PATH', str(policy_path))
    try:
        with pytest.raises(
            ValueError,
            match='package.target must be set when package.disposition = "fold"',
        ):
            importlib.reload(package_metadata_policy)
    finally:
        monkeypatch.delenv('DI_EFFECT_PACKAGE_METADATA_POLICY_PATH', raising=False)
        importlib.reload(package_metadata_policy)


def test_policy_rejects_target_for_dissolve(monkeypatch, tmp_path):
    policy_path = tmp_path / 'package_metadata.toml'
    write_toml_text_file(
        policy_path,
        '\n'.join(
            [
                '[defaults]',
                'canonical_package = "di-effect-core"',
                '',
                '[[package]]',
                'name = "di-effect-core"',
                'track = "shared"',
                'role = "kernel"',
                'disposition = "keep"',
                'reason = "canonical"',
                '',
                '[[package]]',
                'name = "di-effect-perf"',
                'track = "shared"',
                'role = "subject"',
                'disposition = "dissolve"',
                'target = "di-effect-core"',
                'reason = "invalid dissolve target"',
                '',
            ]
        ),
    )
    monkeypatch.setenv('DI_EFFECT_PACKAGE_METADATA_POLICY_PATH', str(policy_path))
    try:
        with pytest.raises(
            ValueError,
            match='package.target must be empty when package.disposition is not "fold"',
        ):
            importlib.reload(package_metadata_policy)
    finally:
        monkeypatch.delenv('DI_EFFECT_PACKAGE_METADATA_POLICY_PATH', raising=False)
        importlib.reload(package_metadata_policy)
