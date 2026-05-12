"""Tests for changed-scope transport helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.process.changed_scope as module
import di_effect_tooling.process.control_plane_env as control_plane_env
import di_effect_tooling.repo.runtime.changed_scope.governance_facts.payload as governance_facts
from tests._json import write_json_mapping_file

# ============================================================================
# Private Helpers
# ============================================================================


def _clear_changed_scope_cache() -> None:
    module._GOVERNANCE_FACTS_CACHE = ('', None, None)  # noqa: SLF001


# ============================================================================
# Tests
# ============================================================================


def test_resolve_manifest_paths_normalize_relative_bindings(tmp_path: Path) -> None:
    env = {
        control_plane_env.GOVERNANCE_FACTS_MANIFEST_ENV: 'var/tmp/governance.json',
    }

    assert module.resolve_governance_facts_manifest_path(tmp_path, env=env) == (
        tmp_path / 'var' / 'tmp' / 'governance.json'
    )


def test_load_changed_scope_paths_prefers_governance_facts_manifest(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    manifest = tmp_path / 'governance-facts.json'
    payload = governance_facts.build_governance_facts_payload(
        paths=['docs/guide.md', './docs/guide.md', 'packages/demo.py'],
        activation_payload=None,
    )
    write_json_mapping_file(manifest, payload, indent=2, sort_keys=True)
    monkeypatch.setenv(control_plane_env.GOVERNANCE_FACTS_MANIFEST_ENV, str(manifest))
    _clear_changed_scope_cache()

    assert module.load_changed_scope_paths(tmp_path) == ('docs/guide.md', 'packages/demo.py')


def test_load_changed_scope_paths_returns_none_without_governance_manifest(tmp_path: Path) -> None:
    _clear_changed_scope_cache()

    assert module.load_changed_scope_paths(tmp_path, env={}) is None


def test_volatile_chat_handoff_classifier_matches_only_coordination_chat_handoffs() -> None:
    assert (
        module.is_volatile_chat_handoff_artifact_path(
            'var/artifacts/coordination/kernel_convergence_chat_handoff.md'
        )
        is True
    )
    assert (
        module.is_volatile_chat_handoff_artifact_path(
            'var/artifacts/coordination/kernel_convergence_chat_handoff.runtime_output_kernel.md'
        )
        is True
    )
    assert (
        module.is_volatile_chat_handoff_artifact_path('var/artifacts/coordination/handoff.md')
        is False
    )
    assert (
        module.is_volatile_chat_handoff_artifact_path('docs/guides/reference/handoff.md') is False
    )


def test_volatile_changed_scope_classifier_includes_root_merge_files() -> None:
    assert module.is_volatile_changed_scope_artifact_path('.merge_file_XaljJ6') is True
    assert module.is_volatile_changed_scope_artifact_path('docs/.merge_file_XaljJ6') is False
    assert (
        module.is_volatile_changed_scope_artifact_path(
            'var/artifacts/coordination/kernel_convergence_chat_handoff.md'
        )
        is True
    )
    assert module.is_volatile_changed_scope_artifact_path('.gitlab-ci-local/.gitignore') is True
    assert module.is_volatile_changed_scope_artifact_path('.gitlab-ci-local/output/ci.log') is True


def test_load_changed_scope_paths_rejects_fallback_when_governance_authority_is_required(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setenv(control_plane_env.CHANGED_SCOPE_AUTHORITY_ENV, 'governance_facts')
    monkeypatch.delenv(control_plane_env.GOVERNANCE_FACTS_MANIFEST_ENV, raising=False)
    _clear_changed_scope_cache()

    with pytest.raises(RuntimeError, match='governance-facts authority is required'):
        module.load_changed_scope_paths(tmp_path)


def test_load_changed_scope_paths_rejects_fallback_when_governance_manifest_is_bound(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setenv(control_plane_env.GOVERNANCE_FACTS_MANIFEST_ENV, 'missing-governance.json')
    monkeypatch.delenv(control_plane_env.CHANGED_SCOPE_AUTHORITY_ENV, raising=False)
    _clear_changed_scope_cache()

    with pytest.raises(
        RuntimeError,
        match='governance facts are the only accepted changed-scope transport',
    ):
        module.load_changed_scope_paths(tmp_path)


def test_changed_scope_exposes_governed_helpers_without_export_shell() -> None:
    assert not hasattr(module, '__all__')
    assert (
        module.is_volatile_chat_handoff_artifact_path(
            'var/artifacts/coordination/kernel_convergence_chat_handoff.md'
        )
        is True
    )
    assert callable(module.load_changed_scope_paths)
    assert callable(module.resolve_governance_facts_manifest_path)
    assert callable(module.is_volatile_changed_scope_artifact_path)
