"""Tests for doctor command-surface helpers."""

# ============================================================================
# Imports
# ============================================================================

from types import SimpleNamespace

import pytest
from click import Command

import di_effect_cli.doctor.runtime.surfaces as module

# ============================================================================
# Tests
# ============================================================================


def test_resolve_surface_spec_accepts_semantic_surface_id() -> None:
    spec = module.resolve_surface_spec('policy.run')

    assert spec.path == ('policy', 'run')
    assert spec.surface_id == 'policy.run'


def test_resolve_surface_spec_falls_back_to_public_path_surface_id() -> None:
    spec = module.resolve_surface_spec('control-plane.check.skill-activation')

    assert spec.path == ('control-plane', 'check', 'skill-activation')
    assert spec.surface_id == 'control-plane.check.skill-activation'


def test_resolve_surface_spec_accepts_changed_scope_governance_surface_id() -> None:
    spec = module.resolve_surface_spec('repo.changed-scope.materialize-governance-facts')

    assert spec.path == ('repo', 'changed-scope', 'materialize-governance-facts')
    assert spec.surface_id == 'repo.changed-scope.materialize-governance-facts'


def test_resolve_surface_spec_accepts_docs_governance_family_surface_id() -> None:
    spec = module.resolve_surface_spec('docs.check.governance')

    assert spec.path == ('docs', 'check', 'governance')
    assert spec.surface_id == 'docs.check.governance'


def test_resolve_surface_spec_accepts_repo_layout_surface_id() -> None:
    spec = module.resolve_surface_spec('repo.check.layout.repo-root')

    assert spec.path == ('repo', 'check', 'layout', 'repo-root')
    assert spec.surface_id == 'repo.check.layout.repo-root'


def test_resolve_surface_env_prefix_uses_module_profile_env() -> None:
    assert module.resolve_surface_env_prefix('policy.run') == 'DI_EFFECT_RUN_POLICY_'


def test_resolve_surface_config_stem_drops_trailing_run() -> None:
    assert module.resolve_surface_config_stem('policy.run') == 'policy'
    assert module.resolve_surface_config_stem('docs.check.run') == 'docs-check'
    assert module.resolve_surface_config_stem('docs.check.fast') == 'docs-check-fast'
    assert module.resolve_surface_config_stem('docs.check.governance') == 'docs-check-governance'
    assert (
        module.resolve_surface_config_stem('repo.check.layout.package-pyproject')
        == 'repo-check-layout-package-pyproject'
    )


def test_load_surface_command_returns_prefixed_run_command() -> None:
    command = module.load_surface_command('policy.run', None)

    assert command.name == 'run'


def test_load_surface_command_rejects_callable_surface() -> None:
    with pytest.raises(ValueError, match='Typer app'):
        module.load_surface_command('docs.inventory.check', None)


def test_load_surface_command_handles_structural_groups(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    command = Command('run')
    group = type('StructuralGroup', (), {'commands': {'run': command}})()

    spec = SimpleNamespace(
        kind=module.COMMAND_PLANE_KIND_TYPER_APP,
        load_module='demo.surface',
        module='demo.surface',
        app_attr='app',
        prefix=('run',),
    )
    monkeypatch.setattr(module, 'resolve_surface_spec', lambda _surface: spec)
    monkeypatch.setattr(module, '_load_module_attr', lambda _module, _attr: object())
    monkeypatch.setattr(module, 'get_typer_command', lambda _app: group)

    assert module.load_surface_command('demo.surface', None) is command
