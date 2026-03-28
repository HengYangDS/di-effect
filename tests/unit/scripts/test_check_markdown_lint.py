"""Tests for scripts.checks.check_markdown_lint."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.cli.check_reporting as reporting_module
import di_effect_tooling.cli.output as output_module
from scripts.checks import check_markdown_lint as module

# ============================================================================
# Tests
# ============================================================================


def test_defaults_come_from_policy():
    assert module.MARKDOWNLINT_NPX_PACKAGE == module.MARKDOWN_LINT_NPX_PACKAGE
    assert module.DEFAULT_CACHE_PATH.as_posix() == module.MARKDOWN_LINT_DEFAULT_CACHE_PATH
    assert [path.as_posix() for path in module.LEGACY_CONFIGS] == list(
        module.MARKDOWN_LINT_LEGACY_CONFIGS
    )


def test_resolve_cache_path_uses_policy_default(tmp_path: Path, monkeypatch):
    monkeypatch.delenv(module.CACHE_PATH_ENV, raising=False)
    cache_path = module._resolve_cache_path(tmp_path, None)  # noqa: SLF001
    assert cache_path == (tmp_path / module.MARKDOWN_LINT_DEFAULT_CACHE_PATH).resolve()


def test_find_legacy_configs_uses_policy_paths(tmp_path: Path, monkeypatch):
    legacy_a = tmp_path / 'legacy' / 'a.yaml'
    legacy_b = tmp_path / 'legacy' / 'b.yaml'
    legacy_a.parent.mkdir(parents=True, exist_ok=True)
    legacy_a.write_text('x\n', encoding='utf-8')
    legacy_b.write_text('y\n', encoding='utf-8')
    monkeypatch.setattr(module, 'LEGACY_CONFIGS', [Path('legacy/a.yaml'), Path('legacy/b.yaml')])

    hits = module._find_legacy_configs(tmp_path)  # noqa: SLF001

    assert hits == [legacy_a, legacy_b]


def test_write_scoped_config_uses_policy_output_path(tmp_path: Path, monkeypatch):
    config_path = tmp_path / 'cfg.yaml'
    config_path.write_text('globs:\n  - "**/*.md"\n', encoding='utf-8')
    docs_path = tmp_path / 'docs' / 'a.md'
    docs_path.parent.mkdir(parents=True, exist_ok=True)
    docs_path.write_text('# title\n', encoding='utf-8')
    monkeypatch.setattr(module, 'MARKDOWN_LINT_SCOPED_OUTPUT_PATH', 'tmp/scoped-mdlint.yaml')

    scoped = module._write_scoped_config(config_path, [docs_path], tmp_path)  # noqa: SLF001

    assert scoped == tmp_path / 'tmp' / 'scoped-mdlint.yaml'
    assert scoped.exists()


def test_run_skips_when_no_markdown_files(monkeypatch, tmp_path: Path):
    messages = []
    config_path = tmp_path / module.MARKDOWNLINT_CONFIG
    config_path.parent.mkdir(parents=True, exist_ok=True)
    config_path.write_text('globs:\n  - "**/*.md"\n', encoding='utf-8')

    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)
    monkeypatch.setattr(module, 'apply_cli_options', lambda *args, **kwargs: None)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'resolve_doc_paths', lambda *args, **kwargs: [])
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module.run(  # type: ignore[misc]
        None,
        config=str(module.MARKDOWNLINT_CONFIG),
        cache=False,
        cache_path=None,
        config_path=None,
        config_section=None,
        log_json=False,
        paths=[Path('docs')],
    )

    assert exit_code == 0
    assert messages == ['Markdown lint skipped: no markdown files to check.']


def test_run_emits_cache_skip(monkeypatch, tmp_path: Path):
    messages = []
    config_path = tmp_path / module.MARKDOWNLINT_CONFIG
    config_path.parent.mkdir(parents=True, exist_ok=True)
    config_path.write_text('globs:\n  - "**/*.md"\n', encoding='utf-8')
    markdown_path = tmp_path / 'docs' / 'guide.md'
    markdown_path.parent.mkdir(parents=True, exist_ok=True)
    markdown_path.write_text('# Guide\n', encoding='utf-8')

    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)
    monkeypatch.setattr(module, 'apply_cli_options', lambda *args, **kwargs: None)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'resolve_doc_paths', lambda *args, **kwargs: [markdown_path])
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)
    monkeypatch.setattr(module, '_resolve_cache_enabled', lambda value: True)
    monkeypatch.setattr(module, '_resolve_cache_path', lambda root, value: tmp_path / 'cache.json')
    monkeypatch.setattr(
        module,
        '_load_cache',
        lambda path: {module._cache_key(config_path): {'fingerprint': 'abc'}},
    )
    monkeypatch.setattr(module, '_compute_fingerprint', lambda config, paths, root: 'abc')

    exit_code = module.run(  # type: ignore[misc]
        None,
        config=str(module.MARKDOWNLINT_CONFIG),
        cache=True,
        cache_path=None,
        config_path=None,
        config_section=None,
        log_json=False,
        paths=[Path('docs')],
    )

    assert exit_code == 0
    assert messages == ['Markdown lint skipped: cache hit.']
