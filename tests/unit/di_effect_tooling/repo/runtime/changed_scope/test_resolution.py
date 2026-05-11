"""Tests for changed-scope resolution helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.process.control_plane_env as control_plane_env
import di_effect_tooling.repo.runtime.changed_scope.resolution as module

# ============================================================================
# Tests
# ============================================================================


def test_control_plane_manifest_requested_detects_present_binding() -> None:
    assert module.control_plane_manifest_requested(
        env={control_plane_env.GOVERNANCE_FACTS_MANIFEST_ENV: 'var/tmp/governance.json'}
    )


def test_resolve_active_skill_manifest_path_normalizes_relative_bindings(tmp_path: Path) -> None:
    env = {
        control_plane_env.ACTIVE_SKILL_MANIFEST_ENV: 'var/tmp/skills.json',
    }

    assert module.resolve_active_skill_manifest_path(tmp_path, env=env) == (
        tmp_path / 'var' / 'tmp' / 'skills.json'
    )


def test_load_frontloaded_changed_scope_paths_requires_governance_authority(
    tmp_path: Path,
) -> None:
    try:
        module.load_frontloaded_changed_scope_paths(tmp_path, env={})
    except RuntimeError as exc:
        assert str(exc) == (
            'front-loaded governance facts are required; bind '
            'DI_EFFECT_GOVERNANCE_FACTS_MANIFEST and '
            'DI_EFFECT_CHANGED_SCOPE_AUTHORITY=governance_facts before execution'
        )
    else:
        raise AssertionError('expected RuntimeError')


def test_load_frontloaded_changed_scope_paths_loads_bound_governance_scope(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        module,
        'load_process_changed_scope_paths',
        lambda _root, *, env=None: (
            ('packages/demo.py',)  # noqa: ARG005
            if env
            == {
                control_plane_env.GOVERNANCE_FACTS_MANIFEST_ENV: 'var/tmp/governance.json',
                control_plane_env.CHANGED_SCOPE_AUTHORITY_ENV: 'governance_facts',
            }
            else (_ for _ in ()).throw(AssertionError('unexpected env'))
        ),
    )

    scope = module.load_frontloaded_changed_scope_paths(
        tmp_path,
        env={
            control_plane_env.GOVERNANCE_FACTS_MANIFEST_ENV: 'var/tmp/governance.json',
            control_plane_env.CHANGED_SCOPE_AUTHORITY_ENV: 'governance_facts',
        },
    )

    assert scope == ('packages/demo.py',)
