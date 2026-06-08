"""Tests for the docs Sphinx runtime config."""

# ============================================================================
# Imports
# ============================================================================

import os
import runpy
import sys
from pathlib import Path
from types import SimpleNamespace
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


def test_docs_conf_does_not_hide_catalog_nav_boundary_residue(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv('DI_EFFECT_DOCS_REPO_URL', raising=False)
    monkeypatch.delenv('CI_PROJECT_URL', raising=False)
    monkeypatch.delenv('GITHUB_SERVER_URL', raising=False)
    monkeypatch.delenv('GITHUB_REPOSITORY', raising=False)
    monkeypatch.delenv('DI_EFFECT_DOCS_LINKCHECK_IGNORE', raising=False)

    config = _load_docs_conf(monkeypatch)

    assert '_generated/catalog_nav.rst' not in config['exclude_patterns']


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


def test_docs_conf_renders_mermaid_as_static_svg(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv('DI_EFFECT_DOCS_REPO_URL', raising=False)
    monkeypatch.delenv('CI_PROJECT_URL', raising=False)
    monkeypatch.delenv('GITHUB_SERVER_URL', raising=False)
    monkeypatch.delenv('GITHUB_REPOSITORY', raising=False)
    monkeypatch.delenv('DI_EFFECT_DOCS_LINKCHECK_IGNORE', raising=False)
    monkeypatch.delenv('DI_EFFECT_DOCS_MERMAID_CMD', raising=False)

    config = _load_docs_conf(monkeypatch)

    assert config['mermaid_output_format'] == 'svg'
    assert config['mermaid_params'][0] == '--puppeteerConfigFile'
    assert config['mermaid_params'][1].endswith('.config/lint/markdown/mermaid.puppeteer.json')
    assert config['mermaid_params'][2] == '--configFile'
    assert config['mermaid_params'][3].endswith('.config/lint/markdown/mermaid.json')
    assert config['mermaid_init_config']['flowchart']['defaultRenderer'] == 'elk'
    assert config['mermaid_include_elk'] is True
    assert config['mermaid_fullscreen'] is False


def test_docs_conf_allows_mermaid_command_override(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv('DI_EFFECT_DOCS_MERMAID_CMD', 'custom-mmdc --flag')
    monkeypatch.delenv('DI_EFFECT_DOCS_REPO_URL', raising=False)
    monkeypatch.delenv('CI_PROJECT_URL', raising=False)
    monkeypatch.delenv('GITHUB_SERVER_URL', raising=False)
    monkeypatch.delenv('GITHUB_REPOSITORY', raising=False)
    monkeypatch.delenv('DI_EFFECT_DOCS_LINKCHECK_IGNORE', raising=False)

    config = _load_docs_conf(monkeypatch)

    assert config['mermaid_cmd'] == 'custom-mmdc --flag'


def test_docs_conf_setup_replaces_mermaid_js_listener_for_svg(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv('DI_EFFECT_DOCS_REPO_URL', raising=False)
    monkeypatch.delenv('CI_PROJECT_URL', raising=False)
    monkeypatch.delenv('GITHUB_SERVER_URL', raising=False)
    monkeypatch.delenv('GITHUB_REPOSITORY', raising=False)
    monkeypatch.delenv('DI_EFFECT_DOCS_LINKCHECK_IGNORE', raising=False)

    config = _load_docs_conf(monkeypatch)
    calls: list[str] = []

    def original_install_js(*_args: object) -> None:
        calls.append('original')

    sphinxcontrib_mod = module_double('sphinxcontrib')
    mermaid_mod = module_double('sphinxcontrib.mermaid')
    mermaid_mod.install_js = original_install_js
    monkeypatch.setitem(sys.modules, 'sphinxcontrib', sphinxcontrib_mod)
    monkeypatch.setitem(sys.modules, 'sphinxcontrib.mermaid', mermaid_mod)

    disconnected: list[int] = []
    connected: list[tuple[str, object]] = []
    listener = SimpleNamespace(id=7, handler=original_install_js)
    app = SimpleNamespace(
        events=SimpleNamespace(listeners={'html-page-context': [listener]}),
        disconnect=disconnected.append,
        connect=lambda event, handler: connected.append((event, handler)),
    )

    config['setup'](app)

    wrapper = config['_install_mermaid_js_for_raw_output']
    assert mermaid_mod.install_js is wrapper
    assert disconnected == [7]
    assert connected == [('html-page-context', wrapper)]

    wrapper(
        SimpleNamespace(config=SimpleNamespace(mermaid_output_format='svg')),
        object(),
        object(),
        object(),
        object(),
    )

    assert calls == []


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
