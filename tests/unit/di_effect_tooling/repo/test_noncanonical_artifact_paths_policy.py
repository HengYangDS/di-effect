"""Tests for noncanonical artifact paths policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib
from pathlib import Path

import pytest

import di_effect_tooling.repo.policy.checks.artifacts.noncanonical_artifact_paths as noncanonical_artifact_paths_policy
import di_effect_tooling.repo.policy.checks.cli.artifacts.noncanonical as noncanonical_artifact_paths_cli
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded() -> None:
    assert noncanonical_artifact_paths_policy.NONCANONICAL_ARTIFACT_PATHS_MARKERS
    assert (
        noncanonical_artifact_paths_policy.NONCANONICAL_ARTIFACT_PATHS_CACHE_ENV
        == 'DI_EFFECT_ARTIFACT_PATHS_CACHE'
    )


def test_policy_can_load_external_toml(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    policy_path = tmp_path / 'noncanonical_artifact_paths.toml'
    write_toml_mapping_text_file(
        policy_path,
        '\n'.join(
            [
                '[markers]',
                'paths = ["var/retired"]',
                '',
                '[cache]',
                'env_enable = "A"',
                'env_path = "B"',
                'version = 2',
                'default_path = "./var/cache/x.json"',
            ]
        )
        + '\n',
    )
    monkeypatch.setenv('DI_EFFECT_NONCANONICAL_ARTIFACT_PATHS_POLICY_PATH', str(policy_path))
    module = importlib.reload(noncanonical_artifact_paths_policy)
    try:
        assert module.NONCANONICAL_ARTIFACT_PATHS_MARKERS == ('var/retired',)
        assert module.NONCANONICAL_ARTIFACT_PATHS_CACHE_ENV == 'A'
        assert module.NONCANONICAL_ARTIFACT_PATHS_CACHE_PATH_ENV == 'B'
        assert module.NONCANONICAL_ARTIFACT_PATHS_CACHE_VERSION == 2
        assert module.NONCANONICAL_ARTIFACT_PATHS_DEFAULT_CACHE_PATH == 'var/cache/x.json'
    finally:
        monkeypatch.delenv('DI_EFFECT_NONCANONICAL_ARTIFACT_PATHS_POLICY_PATH', raising=False)
        importlib.reload(module)


def test_cli_run_preserves_fingerprint_issue_check_contract(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    captured: dict[str, object] = {}
    (tmp_path / 'docs').mkdir()

    def _fake_issue_check(**kwargs: object) -> int:
        captured.update(kwargs)
        return 0

    monkeypatch.setattr(noncanonical_artifact_paths_cli, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        noncanonical_artifact_paths_cli,
        'run_fingerprint_issue_check',
        _fake_issue_check,
    )

    exit_code = noncanonical_artifact_paths_cli._run_noncanonical_artifact_path_check(object())  # noqa: SLF001

    assert exit_code == 0
    assert captured['title'] == 'Non-canonical artifact paths'
    assert captured['root'] == tmp_path
    assert captured['cache_env'] == 'DI_EFFECT_ARTIFACT_PATHS_CACHE'
    assert captured['cache_key'] == 'artifact_path_markers'
    assert callable(captured['fingerprint_provider'])
    assert callable(captured['collect_issues'])
