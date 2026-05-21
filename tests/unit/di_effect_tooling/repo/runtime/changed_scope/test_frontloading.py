"""Tests for authoritative changed-scope frontloading helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.process.control_plane_env as control_plane_env
import di_effect_tooling.repo.runtime.changed_scope.frontloading as module

# ============================================================================
# Test Data
# ============================================================================

_POST_CHECK_ONLY_OBLIGATIONS_JSON = (
    '{"pre_reads":[],"during_rules":[],"post_checks":["pytest"],'
    '"broadcast_targets":[],"closure_artifacts":[]}'
)

# ============================================================================
# Tests
# ============================================================================


def test_bind_frontloaded_governance_facts_env_clears_residue(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    removed_authority = 'legacy'
    env = {
        'PYTHONPATH': 'repo',
        'DI_EFFECT_CHANGED_SCOPE_INPUT_MANIFEST': 'var/tmp/changed.txt',
        control_plane_env.GOVERNANCE_FACTS_MANIFEST_ENV: 'var/tmp/stale-governance.json',
        control_plane_env.ACTIVE_SKILL_MANIFEST_ENV: 'var/tmp/skills.json',
        control_plane_env.ACTIVE_SKILL_NAMES_ENV: 'docs,tests',
        control_plane_env.ACTIVE_SKILL_OBLIGATIONS_ENV: '{"post_checks":["stale"]}',
        control_plane_env.CHANGED_SCOPE_AUTHORITY_ENV: removed_authority,
    }
    monkeypatch.setattr(
        module,
        'load_governance_fact_paths',
        lambda _root, *, env=None, manifest_path=None: ('docs/guide.md',),
    )
    monkeypatch.setattr(
        module,
        'resolve_governance_facts_control_plane_facts_for_scope',
        lambda _root, *, paths, env=None: {
            'active_skill_names': ['di-effect-knowledge-surface-governance'],
            'activation_obligations': {
                'pre_reads': [],
                'during_rules': [],
                'post_checks': ['pytest'],
                'broadcast_targets': [],
                'closure_artifacts': [],
            },
        },
    )

    module.bind_frontloaded_governance_facts_env(
        env,
        'var/tmp/governance.json',
        root=tmp_path,
    )

    assert env == {
        'PYTHONPATH': 'repo',
        control_plane_env.GOVERNANCE_FACTS_MANIFEST_ENV: 'var/tmp/governance.json',
        control_plane_env.ACTIVE_SKILL_NAMES_ENV: 'di-effect-knowledge-surface-governance',
        control_plane_env.ACTIVE_SKILL_OBLIGATIONS_ENV: _POST_CHECK_ONLY_OBLIGATIONS_JSON,
        control_plane_env.CHANGED_SCOPE_AUTHORITY_ENV: (
            control_plane_env.GOVERNANCE_FACTS_CHANGED_SCOPE_AUTHORITY
        ),
    }


def test_materialize_changed_scope_governance_facts_and_bind_env(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    captured = {}

    def _materialize(_root: object, **kwargs: object) -> object:  # noqa: ANN001
        captured['root'] = _root
        captured['kwargs'] = dict(kwargs)
        return {'schema_version': 1}, 'var/tmp/governance.json'

    monkeypatch.setattr(module, 'materialize_changed_scope_governance_facts', _materialize)
    monkeypatch.setattr(
        module,
        'load_governance_fact_paths',
        lambda _root, *, env=None, manifest_path=None: ('packages/demo.py',),
    )
    monkeypatch.setattr(
        module,
        'resolve_governance_facts_control_plane_facts_for_scope',
        lambda _root, *, paths, env=None: {
            'active_skill_names': ['di-effect-repo-infrastructure-governance'],
            'activation_obligations': {
                'pre_reads': [],
                'during_rules': [],
                'post_checks': ['pytest'],
                'broadcast_targets': [],
                'closure_artifacts': [],
            },
        },
    )
    env = {control_plane_env.ACTIVE_SKILL_NAMES_ENV: 'stale'}

    payload, manifest_rel = module.materialize_changed_scope_governance_facts_and_bind_env(
        env,
        root=tmp_path,
        output_path='var/tmp/governance.json',
        working_tree_scope=True,
        include_untracked=True,
    )

    assert payload == {'schema_version': 1}
    assert manifest_rel == 'var/tmp/governance.json'
    assert captured['root'] == tmp_path
    assert captured['kwargs'] == {
        'output_path': 'var/tmp/governance.json',
        'paths': (),
        'base': None,
        'head': None,
        'working_tree_scope': True,
        'include_untracked': True,
    }
    assert env == {
        control_plane_env.GOVERNANCE_FACTS_MANIFEST_ENV: 'var/tmp/governance.json',
        control_plane_env.ACTIVE_SKILL_NAMES_ENV: 'di-effect-repo-infrastructure-governance',
        control_plane_env.ACTIVE_SKILL_OBLIGATIONS_ENV: _POST_CHECK_ONLY_OBLIGATIONS_JSON,
        control_plane_env.CHANGED_SCOPE_AUTHORITY_ENV: (
            control_plane_env.GOVERNANCE_FACTS_CHANGED_SCOPE_AUTHORITY
        ),
    }


def test_materialize_resolved_governance_facts_and_bind_env(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    captured = {}

    def _materialize(_root: object, **kwargs: object) -> object:  # noqa: ANN001
        captured['root'] = _root
        captured['kwargs'] = dict(kwargs)
        return {'schema_version': 1}, 'var/tmp/governance.json'

    monkeypatch.setattr(module, 'materialize_resolved_governance_facts_manifest', _materialize)
    monkeypatch.setattr(
        module,
        'load_governance_fact_paths',
        lambda _root, *, env=None, manifest_path=None: ('packages/demo.py',),
    )
    monkeypatch.setattr(
        module,
        'resolve_governance_facts_control_plane_facts_for_scope',
        lambda _root, *, paths, env=None: {
            'active_skill_names': ['di-effect-repo-infrastructure-governance'],
            'activation_obligations': {
                'pre_reads': [],
                'during_rules': [],
                'post_checks': ['pytest'],
                'broadcast_targets': [],
                'closure_artifacts': [],
            },
        },
    )
    env = {'DI_EFFECT_CHANGED_SCOPE_INPUT_MANIFEST': 'var/tmp/changed.txt'}

    payload, manifest_rel = module.materialize_resolved_governance_facts_and_bind_env(
        env,
        root=tmp_path,
        paths=('packages/demo.py',),
        output_path=tmp_path / 'var' / 'evidence' / 'governance.json',
        enforce_repo_closure=False,
    )

    assert payload == {'schema_version': 1}
    assert manifest_rel == 'var/tmp/governance.json'
    assert captured['root'] == tmp_path
    assert captured['kwargs'] == {
        'paths': ('packages/demo.py',),
        'output_path': tmp_path / 'var' / 'evidence' / 'governance.json',
        'enforce_repo_closure': False,
    }
    assert env == {
        control_plane_env.GOVERNANCE_FACTS_MANIFEST_ENV: (
            str(tmp_path / 'var' / 'evidence' / 'governance.json')
        ),
        control_plane_env.ACTIVE_SKILL_NAMES_ENV: 'di-effect-repo-infrastructure-governance',
        control_plane_env.ACTIVE_SKILL_OBLIGATIONS_ENV: _POST_CHECK_ONLY_OBLIGATIONS_JSON,
        control_plane_env.CHANGED_SCOPE_AUTHORITY_ENV: (
            control_plane_env.GOVERNANCE_FACTS_CHANGED_SCOPE_AUTHORITY
        ),
    }
