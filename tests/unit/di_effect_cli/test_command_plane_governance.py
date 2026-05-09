"""Tests for public command-plane governance frontloading."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict

import pytest

import di_effect_cli.command_plane.governance as module
from di_effect_tooling.repo.runtime.changed_scope.governance_facts.manifest import (
    CONTROL_PLANE_ACTIVE_GOVERNANCE_FACTS_MANIFEST,
)
from di_effect_tooling.repo.runtime.command_plane_registry.model.command_spec import (
    CommandPlaneCommandSpec,
)
from di_effect_tooling.repo.runtime.command_plane_registry.model.guidance import (
    ChangedScopeGuidanceSpec,
)

# ============================================================================
# Private Helpers
# ============================================================================


class _Context:
    args = ()


class _JsonContext:
    args = ('--list', '--json')


class _VerboseContext:
    args = ('--verbose-output',)


# ============================================================================
# Tests
# ============================================================================


def test_frontloaded_governance_uses_canonical_control_plane_manifest(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    captured: Dict[str, object] = {}

    def _materialize(_env: object, **kwargs: object) -> object:
        captured.update(kwargs)
        return {}, CONTROL_PLANE_ACTIVE_GOVERNANCE_FACTS_MANIFEST.as_posix()

    monkeypatch.setattr(module, 'resolve_repo_root', lambda _path: tmp_path)
    monkeypatch.setattr(
        module,
        'materialize_changed_scope_governance_facts_and_bind_env',
        _materialize,
    )
    command_spec = CommandPlaneCommandSpec(
        path=('test', 'changed'),
        module='demo.module',
        help='Demo command.',
        changed_scope_guidance=ChangedScopeGuidanceSpec(
            label='test changed scope',
            command_regex='test changed',
            allow_frontloaded_scope=True,
        ),
    )

    with module.frontloaded_governance_context(command_spec, _Context()):
        pass

    assert captured['root'] == tmp_path
    assert captured['output_path'] == CONTROL_PLANE_ACTIVE_GOVERNANCE_FACTS_MANIFEST
    assert captured['working_tree_scope'] is True
    assert captured['include_untracked'] is True


def test_frontloaded_governance_emits_brief_activation_summary_by_default(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    emitted = []

    def _materialize(_env: object, **_kwargs: object) -> object:
        return {'summary': {'skill_count': 1}}, CONTROL_PLANE_ACTIVE_GOVERNANCE_FACTS_MANIFEST

    monkeypatch.setattr(module, 'resolve_repo_root', lambda _path: tmp_path)
    monkeypatch.setattr(
        module,
        'materialize_changed_scope_governance_facts_and_bind_env',
        _materialize,
    )
    monkeypatch.setattr(module, 'activation_control_plane_present', lambda _payload: True)
    monkeypatch.setattr(
        module,
        'activation_brief_summary_lines',
        lambda *_args, **_kwargs: ['brief summary'],
    )
    monkeypatch.setattr(
        module,
        'activation_summary_lines',
        lambda *_args, **_kwargs: ['verbose summary'],
    )
    monkeypatch.setattr(module, 'emit_line', emitted.append)
    command_spec = CommandPlaneCommandSpec(
        path=('policy', 'run'),
        module='demo.module',
        help='Demo command.',
        tool_id='policy.run',
        changed_scope_guidance=ChangedScopeGuidanceSpec(
            label='policy scope',
            command_regex='policy run',
            allow_frontloaded_scope=True,
        ),
    )

    with module.frontloaded_governance_context(command_spec, _Context()):
        pass

    assert emitted == ['brief summary']


def test_frontloaded_governance_keeps_verbose_activation_summary_when_requested(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    emitted = []

    def _materialize(_env: object, **_kwargs: object) -> object:
        return {'summary': {'skill_count': 1}}, CONTROL_PLANE_ACTIVE_GOVERNANCE_FACTS_MANIFEST

    monkeypatch.setattr(module, 'resolve_repo_root', lambda _path: tmp_path)
    monkeypatch.setattr(
        module,
        'materialize_changed_scope_governance_facts_and_bind_env',
        _materialize,
    )
    monkeypatch.setattr(module, 'activation_control_plane_present', lambda _payload: True)
    monkeypatch.setattr(
        module,
        'activation_brief_summary_lines',
        lambda *_args, **_kwargs: ['brief summary'],
    )
    monkeypatch.setattr(
        module,
        'activation_summary_lines',
        lambda *_args, **_kwargs: ['verbose summary'],
    )
    monkeypatch.setattr(module, 'emit_line', emitted.append)
    command_spec = CommandPlaneCommandSpec(
        path=('policy', 'run'),
        module='demo.module',
        help='Demo command.',
        tool_id='policy.run',
        changed_scope_guidance=ChangedScopeGuidanceSpec(
            label='policy scope',
            command_regex='policy run',
            allow_frontloaded_scope=True,
        ),
    )

    with module.frontloaded_governance_context(command_spec, _VerboseContext()):
        pass

    assert emitted == ['verbose summary']


def test_frontloaded_governance_suppresses_activation_summary_for_json_stdout(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    emitted = []

    def _materialize(_env: object, **_kwargs: object) -> object:
        return {'summary': {'skill_count': 1}}, CONTROL_PLANE_ACTIVE_GOVERNANCE_FACTS_MANIFEST

    monkeypatch.setattr(module, 'resolve_repo_root', lambda _path: tmp_path)
    monkeypatch.setattr(
        module,
        'materialize_changed_scope_governance_facts_and_bind_env',
        _materialize,
    )
    monkeypatch.setattr(module, 'activation_control_plane_present', lambda _payload: True)
    monkeypatch.setattr(module, 'activation_summary_lines', lambda *_args, **_kwargs: ['summary'])
    monkeypatch.setattr(module, 'emit_line', emitted.append)
    command_spec = CommandPlaneCommandSpec(
        path=('policy', 'run'),
        module='demo.module',
        help='Demo command.',
        tool_id='policy.run',
        changed_scope_guidance=ChangedScopeGuidanceSpec(
            label='policy scope',
            command_regex='policy run',
            allow_frontloaded_scope=True,
        ),
    )

    with module.frontloaded_governance_context(command_spec, _JsonContext()):
        pass

    assert emitted == []
