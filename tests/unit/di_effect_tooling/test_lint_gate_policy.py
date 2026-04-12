"""Tests for lint/doc gate policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib

import di_effect_tooling.lint.gate_policy as gate_policy
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded():
    assert 'docs' in gate_policy.DOC_CHECKS_CODESPELL_SCOPE
    assert gate_policy.DOC_CHECKS_LOCAL_ANCHORS_ENABLED is True
    assert gate_policy.VALE_BATCH_SIZE >= 1
    assert (
        gate_policy.QUALITY_INVENTORY_OUTPUT_JSON
        == 'var/reports/quality/quality_tooling_inventory.json'
    )
    assert gate_policy.QUALITY_INVENTORY_OUTPUT_MD == 'docs/_generated/quality_tooling_inventory.md'
    assert gate_policy.QUALITY_INVENTORY_COVERAGE_MAX_UNCOVERED_CHECKS >= 0
    assert gate_policy.QUALITY_INVENTORY_COVERAGE_MAX_UNCOVERED_RUNS >= 0
    assert gate_policy.QUALITY_INVENTORY_COVERAGE_ALLOWED_UNCOVERED_CHECK_GROUPS == ()
    assert gate_policy.QUALITY_INVENTORY_COVERAGE_ALLOWED_UNCOVERED_RUN_GROUPS == ()
    assert gate_policy.QUALITY_STRICT_RUFF_CONFIG.endswith('ruff-strict.toml')
    assert gate_policy.QUALITY_STRICT_MARKDOWNLINT_CONFIG.endswith('.markdownlint-cli2-strict.yaml')
    assert gate_policy.QUALITY_STRICT_VALE_CONFIG.endswith('vale-strict.ini')
    assert gate_policy.QUALITY_STRICT_MODES == ('full', 'scheduled')


def test_policy_can_load_external_toml(monkeypatch, tmp_path):
    policy_path = tmp_path / 'lint_gates.toml'
    write_toml_mapping_text_file(
        policy_path,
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
                'coverage_modes = ["full"]',
                'coverage_max_uncovered_checks = 1',
                'coverage_max_uncovered_runs = 2',
                'coverage_allowed_uncovered_checks = ["./scripts/checks/check_one.py"]',
                'coverage_allowed_uncovered_check_groups = ["checks.docs"]',
                'coverage_allowed_uncovered_runs = ["./scripts/run/run_one.py"]',
                'coverage_allowed_uncovered_run_groups = ["run.analysis", "run.testing"]',
                '',
                '[strict_quality]',
                'modes = ["full"]',
                'ruff_config = "./.config/lint/python/ruff-custom.toml"',
                'ruff_scope = ["./packages/custom", "scripts"]',
                'markdownlint_config = "./.config/lint/markdown/custom.yaml"',
                'mdformat_config = "./.config/lint/markdown/custom.toml"',
                'markdown_scope = ["./docs/custom"]',
                'vale_config = "./.config/lint/prose/custom.ini"',
                'vale_scope = ["./docs/custom", "rules"]',
            ]
        )
        + '\n',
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
        assert module.QUALITY_INVENTORY_COVERAGE_MODES == ('full',)
        assert module.QUALITY_INVENTORY_COVERAGE_MAX_UNCOVERED_CHECKS == 1
        assert module.QUALITY_INVENTORY_COVERAGE_MAX_UNCOVERED_RUNS == 2
        assert module.QUALITY_INVENTORY_COVERAGE_ALLOWED_UNCOVERED_CHECKS == (
            'scripts/checks/check_one.py',
        )
        assert module.QUALITY_INVENTORY_COVERAGE_ALLOWED_UNCOVERED_CHECK_GROUPS == ('checks.docs',)
        assert module.QUALITY_INVENTORY_COVERAGE_ALLOWED_UNCOVERED_RUNS == (
            'scripts/run/run_one.py',
        )
        assert module.QUALITY_INVENTORY_COVERAGE_ALLOWED_UNCOVERED_RUN_GROUPS == (
            'run.analysis',
            'run.testing',
        )
        assert module.QUALITY_STRICT_MODES == ('full',)
        assert module.QUALITY_STRICT_RUFF_CONFIG == '.config/lint/python/ruff-custom.toml'
        assert module.QUALITY_STRICT_RUFF_SCOPE == ('packages/custom', 'scripts')
        assert module.QUALITY_STRICT_MARKDOWNLINT_CONFIG == '.config/lint/markdown/custom.yaml'
        assert module.QUALITY_STRICT_MDFORMAT_CONFIG == '.config/lint/markdown/custom.toml'
        assert module.QUALITY_STRICT_MARKDOWN_SCOPE == ('docs/custom',)
        assert module.QUALITY_STRICT_VALE_CONFIG == '.config/lint/prose/custom.ini'
        assert module.QUALITY_STRICT_VALE_SCOPE == ('docs/custom', 'rules')
    finally:
        monkeypatch.delenv('DI_EFFECT_LINT_GATES_POLICY_PATH', raising=False)
        importlib.reload(module)
