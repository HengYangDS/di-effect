"""Tests for markdown lint policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib

import di_effect_tooling.repo.markdown_lint_policy as markdown_lint_policy

# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded():
    assert markdown_lint_policy.MARKDOWN_LINT_NPX_PACKAGE.startswith('markdownlint-cli2@')
    assert markdown_lint_policy.MARKDOWN_LINT_DEFAULT_CACHE_PATH == 'var/cache/markdownlint.json'
    assert markdown_lint_policy.MARKDOWN_LINT_LEGACY_CONFIGS


def test_policy_can_load_external_toml(monkeypatch, tmp_path):
    policy_path = tmp_path / 'markdown_lint.toml'
    policy_path.write_text(
        '\n'.join(
            [
                '[tool]',
                'npx_package = "markdownlint-cli2@1.2.3"',
                '',
                '[cache]',
                'enable_env = "DI_EFFECT_CACHE_ENABLE"',
                'path_env = "DI_EFFECT_CACHE_PATH"',
                'default_path = "./cache/md.json"',
                'version = 9',
                '',
                '[scan]',
                'legacy_config_paths = ["./legacy/a.yaml", "./legacy/b.yaml"]',
                '',
                '[scoped]',
                'output_path = "./tmp/scoped.yaml"',
            ]
        )
        + '\n',
        encoding='utf-8',
    )
    monkeypatch.setenv('DI_EFFECT_MARKDOWN_LINT_POLICY_PATH', str(policy_path))
    module = importlib.reload(markdown_lint_policy)
    try:
        assert module.MARKDOWN_LINT_NPX_PACKAGE == 'markdownlint-cli2@1.2.3'
        assert module.MARKDOWN_LINT_CACHE_ENABLE_ENV == 'DI_EFFECT_CACHE_ENABLE'
        assert module.MARKDOWN_LINT_CACHE_PATH_ENV == 'DI_EFFECT_CACHE_PATH'
        assert module.MARKDOWN_LINT_DEFAULT_CACHE_PATH == 'cache/md.json'
        assert module.MARKDOWN_LINT_CACHE_VERSION == 9
        assert module.MARKDOWN_LINT_LEGACY_CONFIGS == ('legacy/a.yaml', 'legacy/b.yaml')
        assert module.MARKDOWN_LINT_SCOPED_OUTPUT_PATH == 'tmp/scoped.yaml'
    finally:
        monkeypatch.delenv('DI_EFFECT_MARKDOWN_LINT_POLICY_PATH', raising=False)
        importlib.reload(module)
