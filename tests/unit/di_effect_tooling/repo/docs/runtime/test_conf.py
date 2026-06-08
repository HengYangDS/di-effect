"""Tests for the docs Sphinx runtime config."""

# ============================================================================
# Imports
# ============================================================================

import os
import runpy
import sys
from pathlib import Path
from typing import Any

import pytest

from di_effect_tooling.repo.runtime.paths.root import resolve_repo_root
from tests._namespace import module_double

# ============================================================================
# Test Data
# ============================================================================

DOCS_CONF_PATH = resolve_repo_root(Path(__file__)) / 'docs' / 'conf.py'

# ============================================================================
# Private Helpers
# ============================================================================


def _load_docs_conf(monkeypatch: pytest.MonkeyPatch) -> dict[str, Any]:
    sphinx_mod = module_double('sphinx')
    deprecation_mod = module_double('sphinx.deprecation')

    class _RemovedInSphinx80Warning(Warning):
        pass

    deprecation_mod.RemovedInSphinx80Warning = _RemovedInSphinx80Warning
    monkeypatch.setitem(sys.modules, 'sphinx', sphinx_mod)
    monkeypatch.setitem(sys.modules, 'sphinx.deprecation', deprecation_mod)
    return runpy.run_path(str(DOCS_CONF_PATH))


def config_os_pathsep() -> str:
    """Return the active OS path separator for env-list parsing."""
    return os.pathsep


# ============================================================================
# Tests
# ============================================================================


def test_docs_conf_resolves_repo_url_from_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv('DI_EFFECT_DOCS_REPO_URL', 'https://example.test/repo.git')
    monkeypatch.delenv('CI_PROJECT_URL', raising=False)
    monkeypatch.delenv('GITHUB_SERVER_URL', raising=False)
    monkeypatch.delenv('GITHUB_REPOSITORY', raising=False)
    monkeypatch.delenv('DI_EFFECT_DOCS_LINKCHECK_IGNORE', raising=False)

    config = _load_docs_conf(monkeypatch)

    assert config['_resolve_docs_repo_url']() == 'https://example.test/repo.git'
    assert config['html_theme_options']['footer_icons'][0]['url'] == 'https://example.test/repo.git'


def test_docs_conf_linkcheck_ignore_is_empty_by_default(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv('DI_EFFECT_DOCS_REPO_URL', raising=False)
    monkeypatch.delenv('CI_PROJECT_URL', raising=False)
    monkeypatch.delenv('GITHUB_SERVER_URL', raising=False)
    monkeypatch.delenv('GITHUB_REPOSITORY', raising=False)
    monkeypatch.delenv('DI_EFFECT_DOCS_LINKCHECK_IGNORE', raising=False)

    config = _load_docs_conf(monkeypatch)

    assert config['linkcheck_ignore'] == []


def test_docs_conf_excludes_local_catalog_nav_artifact(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv('DI_EFFECT_DOCS_REPO_URL', raising=False)
    monkeypatch.delenv('CI_PROJECT_URL', raising=False)
    monkeypatch.delenv('GITHUB_SERVER_URL', raising=False)
    monkeypatch.delenv('GITHUB_REPOSITORY', raising=False)
    monkeypatch.delenv('DI_EFFECT_DOCS_LINKCHECK_IGNORE', raising=False)

    config = _load_docs_conf(monkeypatch)

    assert '_generated/catalog_nav.rst' in config['exclude_patterns']


def test_docs_conf_does_not_require_empty_sphinx_shell_dirs(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv('DI_EFFECT_DOCS_REPO_URL', raising=False)
    monkeypatch.delenv('CI_PROJECT_URL', raising=False)
    monkeypatch.delenv('GITHUB_SERVER_URL', raising=False)
    monkeypatch.delenv('GITHUB_REPOSITORY', raising=False)
    monkeypatch.delenv('DI_EFFECT_DOCS_LINKCHECK_IGNORE', raising=False)

    config = _load_docs_conf(monkeypatch)

    assert config['templates_path'] == []
    assert config['html_static_path'] == []


def test_docs_conf_linkcheck_ignore_reads_env_patterns(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    pattern_a = r'https://example.test/internal/.*'
    pattern_b = r'http://127\.0\.0\.1:8233/.*'
    pathsep = config_os_pathsep()
    monkeypatch.setenv(
        'DI_EFFECT_DOCS_LINKCHECK_IGNORE',
        f'{pattern_a}{pathsep}{pattern_b}{pathsep}{pattern_a}',
    )

    config = _load_docs_conf(monkeypatch)

    assert config['linkcheck_ignore'] == [pattern_a, pattern_b]
