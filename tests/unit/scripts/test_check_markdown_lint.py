"""Tests for scripts.checks.check_markdown_lint."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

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
