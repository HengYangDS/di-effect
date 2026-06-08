"""Tests for root artifacts policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib
from pathlib import Path

import pytest

import di_effect_tooling.repo.policy.checks.artifacts.root.artifacts as root_artifacts_policy
from di_effect_stdlib.io.path_scan import iter_paths_by_root_glob
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded() -> None:
    assert '.pytest_cache' in root_artifacts_policy.ROOT_ARTIFACTS
    assert 'uv.lock' in root_artifacts_policy.ROOT_ARTIFACTS
    assert 'docs/_build' in root_artifacts_policy.ROOT_ARTIFACTS
    assert 'docs/_static' in root_artifacts_policy.ROOT_ARTIFACTS
    assert 'docs/_templates' in root_artifacts_policy.ROOT_ARTIFACTS
    assert '.coverage.*' in root_artifacts_policy.ROOT_GLOBS
    assert '*.db' in root_artifacts_policy.ROOT_SQLITE_GLOBS
    assert '.idea/shelf' in root_artifacts_policy.ROOT_PRESERVE_FIRST_ARTIFACTS


def test_root_artifact_check_reports_docs_shell_dirs(tmp_path: Path) -> None:
    for rel_path in ('docs/_build', 'docs/_static', 'docs/_templates'):
        (tmp_path / rel_path).mkdir(parents=True)

    offenders = {
        path.relative_to(tmp_path).as_posix()
        for path in iter_paths_by_root_glob(tmp_path, root_artifacts_policy.ROOT_ARTIFACTS)
    }

    assert {'docs/_build', 'docs/_static', 'docs/_templates'} <= offenders


def test_policy_can_load_external_toml(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    policy_path = tmp_path / 'root_artifacts.toml'
    write_toml_mapping_text_file(
        policy_path,
        '[root]\nartifacts = [".cache", "tmp-results"]\nglobs = ["*.trace"]\nsqlite_globs = ["*.sqlite"]\nmemory_placeholder_globs = ["*MEMORY*"]\npreserve_first_artifacts = [".idea/shelf"]'
        '\n',
    )

    monkeypatch.setenv('DI_EFFECT_ROOT_ARTIFACTS_POLICY_PATH', str(policy_path))
    module = importlib.reload(root_artifacts_policy)
    try:
        assert module.ROOT_ARTIFACTS == ('.cache', 'tmp-results')
        assert module.ROOT_GLOBS == ('*.trace',)
        assert module.ROOT_SQLITE_GLOBS == ('*.sqlite',)
        assert module.ROOT_MEMORY_PLACEHOLDER_GLOBS == ('*MEMORY*',)
        assert module.ROOT_PRESERVE_FIRST_ARTIFACTS == ('.idea/shelf',)
    finally:
        monkeypatch.delenv('DI_EFFECT_ROOT_ARTIFACTS_POLICY_PATH', raising=False)
        importlib.reload(module)
