"""Tests for lint/doc gate policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib

from di_effect_tooling.lint import gate_policy

# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded():
    assert 'docs' in gate_policy.DOC_CHECKS_CODESPELL_SCOPE
    assert gate_policy.DOC_CHECKS_LOCAL_ANCHORS_ENABLED is True
    assert gate_policy.VALE_BATCH_SIZE >= 1
    assert gate_policy.QUALITY_INVENTORY_OUTPUT_JSON.endswith('quality_tooling_inventory.json')
    assert gate_policy.QUALITY_INVENTORY_OUTPUT_MD.endswith('quality_tooling_inventory.md')


def test_policy_can_load_external_toml(monkeypatch, tmp_path):
    policy_path = tmp_path / 'lint_gates.toml'
    policy_path.write_text(
        '\n'.join(
            [
                '[doc_checks]',
                'codespell_scope = ["./docs/custom", "rules"]',
                'lychee_scope = ["./docs/custom"]',
                'local_anchors_enabled = false',
                'local_anchors_file_only = false',
                'local_anchors_include_fragments = false',
                '',
                '[doc_modules]',
                'default_paths = ["./docs/custom", "README.md"]',
                'local_prefixes = ["examples.", "tools."]',
                'placeholder_markers = ["$", "{"]',
                'placeholder_tokens = ["path.to.demo"]',
                'token_wrappers = "[]"',
                '',
                '[vale]',
                'default_paths = ["./docs/custom", "rules"]',
                'doc_extensions = ["md", ".mdx"]',
                'exclude_prefixes = ["tmp/"]',
                'include_ssot_default = false',
                'batch_size = 25',
                '',
                '[doc_links]',
                'default_root = "./docs/custom"',
                '',
                '[quality_inventory]',
                'output_json = "./var/reports/custom/quality.json"',
                'output_md = "./var/reports/custom/quality.md"',
                'policy_modes = ["scheduled"]',
            ]
        )
        + '\n',
        encoding='utf-8',
    )

    monkeypatch.setenv('DI_EFFECT_LINT_GATES_POLICY_PATH', str(policy_path))
    module = importlib.reload(gate_policy)
    try:
        assert module.DOC_CHECKS_CODESPELL_SCOPE == ('docs/custom', 'rules')
        assert module.DOC_CHECKS_LYCHEE_SCOPE == ('docs/custom',)
        assert module.DOC_CHECKS_LOCAL_ANCHORS_ENABLED is False
        assert module.DOC_CHECKS_LOCAL_ANCHORS_FILE_ONLY is False
        assert module.DOC_CHECKS_LOCAL_ANCHORS_INCLUDE_FRAGMENTS is False
        assert module.DOC_MODULES_DEFAULT_PATHS == ('docs/custom', 'README.md')
        assert module.DOC_MODULES_LOCAL_PREFIXES == ('examples.', 'tools.')
        assert module.DOC_MODULES_PLACEHOLDER_MARKERS == ('$', '{')
        assert module.DOC_MODULES_PLACEHOLDER_TOKENS == ('path.to.demo',)
        assert module.DOC_MODULES_TOKEN_WRAPPERS == '[]'
        assert module.VALE_DEFAULT_PATHS == ('docs/custom', 'rules')
        assert module.VALE_DOC_EXTENSIONS == ('.md', '.mdx')
        assert module.VALE_EXCLUDE_PREFIXES == ('tmp/',)
        assert module.VALE_INCLUDE_SSOT_DEFAULT is False
        assert module.VALE_BATCH_SIZE == 25
        assert module.DOC_LINKS_DEFAULT_ROOT == 'docs/custom'
        assert module.QUALITY_INVENTORY_OUTPUT_JSON == 'var/reports/custom/quality.json'
        assert module.QUALITY_INVENTORY_OUTPUT_MD == 'var/reports/custom/quality.md'
        assert module.QUALITY_INVENTORY_POLICY_MODES == ('scheduled',)
    finally:
        monkeypatch.delenv('DI_EFFECT_LINT_GATES_POLICY_PATH', raising=False)
        importlib.reload(module)
