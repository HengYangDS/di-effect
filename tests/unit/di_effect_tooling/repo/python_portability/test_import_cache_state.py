"""Tests for di_effect_tooling.repo.python_portability.imports.cache."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.process.changed_scope as process_changed_scope
import di_effect_tooling.process.control_plane_env as control_plane_env
import di_effect_tooling.repo.runtime.changed_scope.governance_facts.payload as governance_facts
from di_effect_stdlib.config.loaders.formats.json.write import write_json_mapping
from di_effect_tooling.repo.paths.strings import normalize_repo_paths

# ============================================================================
# Tests
# ============================================================================


def _clear_changed_scope_cache() -> None:
    process_changed_scope._GOVERNANCE_FACTS_CACHE = ('', None, None)  # noqa: SLF001


def test_normalize_repo_paths_preserves_dot_prefixed_repo_roots() -> None:
    normalized = normalize_repo_paths(
        [
            './.githooks/pre-commit',
            './.config/tooling/mcp/runtime.toml',
            './packages/di-effect-tooling/src/di_effect_tooling/repo/commands/demo.py',
            './',
            '.',
            './.githooks/pre-commit',
        ]
    )

    assert normalized == (
        '.githooks/pre-commit',
        '.config/tooling/mcp/runtime.toml',
        'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/demo.py',
    )


def test_load_changed_scope_preserves_dot_prefixed_repo_roots_from_governance_facts(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    manifest = tmp_path / 'governance-facts.json'
    write_json_mapping(
        manifest,
        governance_facts.build_governance_facts_payload(
            paths=[
                './.githooks/pre-commit',
                './.config/tooling/mcp/runtime.toml',
            ]
        ),
        encoding='utf-8',
        indent=2,
    )
    monkeypatch.setenv(control_plane_env.GOVERNANCE_FACTS_MANIFEST_ENV, str(manifest))
    _clear_changed_scope_cache()

    changed = process_changed_scope.load_changed_scope_paths(tmp_path)

    assert changed == (
        '.githooks/pre-commit',
        '.config/tooling/mcp/runtime.toml',
    )


def test_load_changed_scope_prefers_governance_facts_manifest(tmp_path: Path) -> None:
    manifest = tmp_path / 'governance-facts.json'
    write_json_mapping(
        manifest,
        governance_facts.build_governance_facts_payload(
            paths=[
                './.githooks/pre-commit',
                './.config/tooling/mcp/runtime.toml',
            ]
        ),
        encoding='utf-8',
        indent=2,
    )
    _clear_changed_scope_cache()

    changed = process_changed_scope.load_changed_scope_paths(
        tmp_path,
        env={control_plane_env.GOVERNANCE_FACTS_MANIFEST_ENV: str(manifest)},
    )

    assert changed == (
        '.githooks/pre-commit',
        '.config/tooling/mcp/runtime.toml',
    )


def test_load_changed_scope_uses_process_env_when_env_not_supplied(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    manifest = tmp_path / 'governance-facts.json'
    write_json_mapping(
        manifest,
        governance_facts.build_governance_facts_payload(
            paths=['./packages/di-effect-tooling/src/di_effect_tooling/repo/commands/demo.py']
        ),
        encoding='utf-8',
        indent=2,
    )
    monkeypatch.setenv('DI_EFFECT_GOVERNANCE_FACTS_MANIFEST', str(manifest))
    _clear_changed_scope_cache()

    changed = process_changed_scope.load_changed_scope_paths(tmp_path)

    assert changed == ('packages/di-effect-tooling/src/di_effect_tooling/repo/commands/demo.py',)


def test_load_changed_scope_rejects_manifest_fallback_when_governance_authority_is_required(
    tmp_path: Path,
) -> None:
    manifest = tmp_path / 'changed.txt'
    manifest.write_text(
        './packages/di-effect-tooling/src/di_effect_tooling/repo/commands/demo.py\n',
        encoding='utf-8',
    )
    _clear_changed_scope_cache()

    with pytest.raises(RuntimeError, match='governance-facts authority is required'):
        process_changed_scope.load_changed_scope_paths(
            tmp_path,
            env={
                control_plane_env.CHANGED_SCOPE_AUTHORITY_ENV: 'governance_facts',
            },
        )
