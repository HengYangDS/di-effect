"""Tests for lint/doc gate policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib
from pathlib import Path

import pytest

import di_effect_tooling.lint.gate_policy as gate_policy
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded() -> None:
    assert '.config/tooling/repo' in gate_policy.DOC_MODULES_DEFAULT_PATHS
    assert '.github/workflows' in gate_policy.DOC_MODULES_DEFAULT_PATHS
    assert '.gitlab-ci.yml' in gate_policy.DOC_MODULES_DEFAULT_PATHS
    assert '.config/ci' in gate_policy.DOC_MODULES_DEFAULT_PATHS
    assert '.pre-commit-config.yaml' in gate_policy.DOC_MODULES_DEFAULT_PATHS
    assert '.pre-commit-fast.yaml' in gate_policy.DOC_MODULES_DEFAULT_PATHS
    assert 'docs' in gate_policy.DOC_CHECKS_CODESPELL_SCOPE
    assert gate_policy.DOC_CHECKS_LOCAL_ANCHORS_ENABLED is True
    assert 'justfile' in gate_policy.DOC_MODULES_DEFAULT_PATHS
    assert 'skills' in gate_policy.DOC_MODULES_DEFAULT_PATHS
    assert 'tools' in gate_policy.DOC_MODULES_DEFAULT_PATHS
    assert 'di_effect_' in gate_policy.DOC_MODULES_LOCAL_PREFIXES
    assert '.pre-commit-config.yaml' in gate_policy.DOC_MODULES_EXTRA_SURFACE_FILENAMES
    assert '.template' in gate_policy.DOC_MODULES_EXTRA_SURFACE_EXTENSIONS
    assert gate_policy.DOC_MODULES_EXCLUDE_PREFIXES == (
        'docs/_generated/',
        'docs/planning/archive/',
        'openspec/changes/archive/',
    )
    assert gate_policy.DOC_MODULES_EXCLUDE_FILENAMES == ('CHANGELOG.md',)
    assert gate_policy.DOC_MODULES_NONCANONICAL_COMMAND_PATH_ALLOWLIST == ()
    assert gate_policy.VALE_BATCH_SIZE >= 1
    assert gate_policy.PYTHON_QUALITY_RUFF_SCOPE[0] == '.githooks'
    assert gate_policy.PYTHON_QUALITY_DOCSTRING_TARGET_DIRS == (
        '.githooks',
        'packages',
        'tests',
        'examples',
        'tools',
        'conftest.py',
        'repo_path_bootstrap.py',
        'sitecustomize.py',
    )
    assert gate_policy.PYTHON_QUALITY_DOCSTRING_COVERAGE_TARGET_DIRS == ('packages',)
    assert (
        gate_policy.QUALITY_INVENTORY_OUTPUT_JSON
        == 'var/artifacts/repo/quality_tooling_inventory.json'
    )
    assert gate_policy.QUALITY_INVENTORY_OUTPUT_MD == 'docs/_generated/quality_tooling_inventory.md'
    assert gate_policy.QUALITY_INVENTORY_COVERAGE_MAX_UNCOVERED_CHECKS >= 0
    assert gate_policy.QUALITY_INVENTORY_COVERAGE_MAX_UNCOVERED_RUNS >= 0
    assert gate_policy.QUALITY_INVENTORY_COVERAGE_ALLOWED_UNCOVERED_CHECK_GROUPS == ()
    assert gate_policy.QUALITY_INVENTORY_COVERAGE_ALLOWED_UNCOVERED_RUN_GROUPS == ()
    assert gate_policy.QUALITY_STRICT_RUFF_CONFIG.endswith('ruff-strict.toml')
    assert gate_policy.QUALITY_STRICT_RUFF_SCOPE[0] == '.githooks'
    assert 'FBT001' in gate_policy.QUALITY_STRICT_RUFF_ADVISORY_RULES
    assert 'FLY002' not in gate_policy.QUALITY_STRICT_RUFF_ADVISORY_RULES
    assert 'INP001' not in gate_policy.QUALITY_STRICT_RUFF_ADVISORY_RULES
    assert 'PERF401' not in gate_policy.QUALITY_STRICT_RUFF_ADVISORY_RULES
    assert gate_policy.QUALITY_STRICT_RUFF_ADVISORY_OUTPUT_FILE == (
        'var/reports/quality/ruff-advisory.json'
    )
    assert gate_policy.QUALITY_STRICT_RUFF_ADVISORY_SUMMARY_OUTPUT_FILE == (
        'var/reports/quality/ruff-advisory-summary.json'
    )
    assert gate_policy.QUALITY_STRICT_RUFF_ADVISORY_BUDGET_TOTAL == 1553
    assert ('SLF001', 1286) in gate_policy.QUALITY_STRICT_RUFF_ADVISORY_BUDGET_BY_RULE
    assert ('FBT001', 211) in gate_policy.QUALITY_STRICT_RUFF_ADVISORY_BUDGET_BY_RULE
    assert ('FBT003', 0) in gate_policy.QUALITY_STRICT_RUFF_ADVISORY_BUDGET_BY_RULE
    assert ('FLY002', 420) not in gate_policy.QUALITY_STRICT_RUFF_ADVISORY_BUDGET_BY_RULE
    assert ('INP001', 106) not in gate_policy.QUALITY_STRICT_RUFF_ADVISORY_BUDGET_BY_RULE
    assert ('PERF401', 328) not in gate_policy.QUALITY_STRICT_RUFF_ADVISORY_BUDGET_BY_RULE
    assert (
        'packages/di-effect-tooling',
        341,
    ) in gate_policy.QUALITY_STRICT_RUFF_ADVISORY_BUDGET_BY_PATH_ROOT
    assert (
        'packages/di-effect-cli',
        7,
    ) in gate_policy.QUALITY_STRICT_RUFF_ADVISORY_BUDGET_BY_PATH_ROOT
    assert ('docs', 1) not in gate_policy.QUALITY_STRICT_RUFF_ADVISORY_BUDGET_BY_PATH_ROOT
    assert (
        'examples',
        6,
    ) not in gate_policy.QUALITY_STRICT_RUFF_ADVISORY_BUDGET_BY_PATH_ROOT
    assert 'E501' in gate_policy.QUALITY_STRICT_RUFF_IGNORED_ADVISORY_RULES
    assert 'TRY003' in gate_policy.QUALITY_STRICT_RUFF_IGNORED_ADVISORY_RULES
    assert gate_policy.QUALITY_STRICT_RUFF_IGNORED_ADVISORY_OUTPUT_FILE == (
        'var/reports/quality/ruff-ignored-advisory.json'
    )
    assert gate_policy.QUALITY_STRICT_RUFF_IGNORED_ADVISORY_SUMMARY_OUTPUT_FILE == (
        'var/reports/quality/ruff-ignored-advisory-summary.json'
    )
    assert gate_policy.QUALITY_STRICT_RUFF_IGNORED_ADVISORY_BUDGET_TOTAL == 5946
    assert (
        'E501',
        1971,
    ) in gate_policy.QUALITY_STRICT_RUFF_IGNORED_ADVISORY_BUDGET_BY_RULE
    assert (
        'packages/di-effect-tooling',
        3094,
    ) in gate_policy.QUALITY_STRICT_RUFF_IGNORED_ADVISORY_BUDGET_BY_PATH_ROOT
    assert (
        'docs',
        1,
    ) in gate_policy.QUALITY_STRICT_RUFF_IGNORED_ADVISORY_BUDGET_BY_PATH_ROOT
    assert 'repo_path_bootstrap.py' in gate_policy.PYTHON_QUALITY_RUFF_SCOPE
    assert 'repo_path_bootstrap.py' in gate_policy.QUALITY_STRICT_RUFF_SCOPE
    assert gate_policy.QUALITY_STRICT_MARKDOWNLINT_CONFIG.endswith('strict.markdownlint-cli2.yaml')
    assert gate_policy.QUALITY_STRICT_VALE_CONFIG.endswith('vale-strict.ini')
    assert gate_policy.QUALITY_STRICT_AUDIT_MODES == (
        'ruff',
        'ruff-advisory',
        'ruff-ignored-advisory',
        'markdownlint',
        'mdformat',
        'vale',
    )
    assert gate_policy.QUALITY_STRICT_MODES == ('full', 'scheduled')
    assert 'openspec/changes' in gate_policy.QUALITY_STRICT_MARKDOWN_SCOPE
    assert 'changes' not in gate_policy.QUALITY_STRICT_MARKDOWN_SCOPE
    assert 'openspec/changes' in gate_policy.QUALITY_STRICT_VALE_SCOPE
    assert 'changes' not in gate_policy.QUALITY_STRICT_VALE_SCOPE


def test_policy_can_load_external_toml(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    policy_path = tmp_path / 'lint_gates.toml'
    write_toml_mapping_text_file(
        policy_path,
        '[doc_checks]\ncodespell_scope = ["./docs/custom", "rules"]\nlychee_scope = ["./docs/custom"]\nlocal_anchors_enabled = false\n\n[doc_modules]\ndefault_paths = ["./docs/custom", "README.md"]\nlocal_prefixes = ["examples.", "tools."]\nextra_surface_filenames = [".pre-commit-config.yaml", "justfile"]\nextra_surface_extensions = [".xml", ".template"]\nexclude_prefixes = ["./docs/generated/"]\nexclude_filenames = ["CHANGELOG.md"]\nnoncanonical_command_path_allowlist = []\nplaceholder_markers = ["$", "{"]\nplaceholder_tokens = ["path.to.demo"]\ntoken_wrappers = "[]"\n\n[vale]\ndefault_paths = ["./docs/custom", "rules"]\ndoc_extensions = ["md", ".mdx"]\nexclude_prefixes = ["tmp/"]\ninclude_ssot_default = false\nbatch_size = 25\n\n[doc_links]\ndefault_root = "./docs/custom"\n\n[python_quality]\nruff_scope = ["./packages/custom", "tools"]\ndocstring_target_dirs = ["./packages/custom", "tools"]\ndocstring_coverage_target_dirs = ["./packages/custom"]\nchanged_package_roots = ["./packages/custom"]\n\n[quality_inventory]\noutput_json = "./var/reports/custom/quality.json"\noutput_md = "./var/reports/custom/quality.md"\npolicy_modes = ["scheduled"]\ncoverage_modes = ["full"]\ncoverage_max_uncovered_checks = 1\ncoverage_max_uncovered_runs = 2\ncoverage_allowed_uncovered_checks = ["./packages/di-effect-tooling/src/di_effect_tooling/repo/commands/checks/quality/one.py"]\ncoverage_allowed_uncovered_check_groups = ["checks.docs"]\ncoverage_allowed_uncovered_runs = ["./packages/di-effect-tooling/src/di_effect_tooling/repo/commands/run/run_one.py"]\ncoverage_allowed_uncovered_run_groups = ["run.analysis", "run.testing"]\n\n[strict_quality]\nmodes = ["full"]\naudit_modes = ["ruff", "vale"]\nruff_config = "./.config/lint/python/ruff-custom.toml"\nruff_scope = ["./packages/custom", "tools"]\nruff_advisory_rules = ["FBT001", "SLF001"]\nruff_advisory_output_file = "./var/reports/custom/ruff-advisory.json"\nruff_advisory_summary_output_file = "./var/reports/custom/ruff-advisory-summary.json"\nruff_advisory_budget_total = 3\nruff_advisory_budget_by_rule = [{ rule = "fbt001", max = 2 }, { rule = "SLF001", max = 1 }]\nruff_advisory_budget_by_path_root = [{ path_root = "./packages/custom", max = 2 }, { path_root = "tools", max = 1 }]\nruff_ignored_advisory_rules = ["E501", "TRY003"]\nruff_ignored_advisory_output_file = "./var/reports/custom/ruff-ignored-advisory.json"\nruff_ignored_advisory_summary_output_file = "./var/reports/custom/ruff-ignored-advisory-summary.json"\nruff_ignored_advisory_budget_total = 5\nruff_ignored_advisory_budget_by_rule = [{ rule = "e501", max = 3 }, { rule = "TRY003", max = 2 }]\nruff_ignored_advisory_budget_by_path_root = [{ path_root = "./packages/custom", max = 4 }, { path_root = "tools", max = 1 }]\nmarkdownlint_config = "./.config/lint/markdown/custom.yaml"\nmdformat_config = "./.config/lint/markdown/custom.toml"\nmarkdown_scope = ["./docs/custom"]\nvale_config = "./.config/lint/prose/custom.ini"\nvale_scope = ["./docs/custom", "rules"]'
        '\n',
    )

    monkeypatch.setenv('DI_EFFECT_LINT_GATES_POLICY_PATH', str(policy_path))
    module = importlib.reload(gate_policy)
    try:
        assert module.DOC_CHECKS_CODESPELL_SCOPE == ('docs/custom', 'rules')
        assert module.DOC_CHECKS_LYCHEE_SCOPE == ('docs/custom',)
        assert module.DOC_CHECKS_LOCAL_ANCHORS_ENABLED is False
        assert module.DOC_MODULES_DEFAULT_PATHS == ('docs/custom', 'README.md')
        assert module.DOC_MODULES_LOCAL_PREFIXES == ('examples.', 'tools.')
        assert module.DOC_MODULES_EXTRA_SURFACE_FILENAMES == (
            '.pre-commit-config.yaml',
            'justfile',
        )
        assert module.DOC_MODULES_EXTRA_SURFACE_EXTENSIONS == ('.xml', '.template')
        assert module.DOC_MODULES_EXCLUDE_PREFIXES == ('docs/generated/',)
        assert module.DOC_MODULES_EXCLUDE_FILENAMES == ('CHANGELOG.md',)
        assert module.DOC_MODULES_NONCANONICAL_COMMAND_PATH_ALLOWLIST == ()
        assert module.DOC_MODULES_PLACEHOLDER_MARKERS == ('$', '{')
        assert module.DOC_MODULES_PLACEHOLDER_TOKENS == ('path.to.demo',)
        assert module.DOC_MODULES_TOKEN_WRAPPERS == '[]'
        assert module.VALE_DEFAULT_PATHS == ('docs/custom', 'rules')
        assert module.VALE_DOC_EXTENSIONS == ('.md', '.mdx')
        assert module.VALE_EXCLUDE_PREFIXES == ('tmp/',)
        assert module.VALE_INCLUDE_SSOT_DEFAULT is False
        assert module.VALE_BATCH_SIZE == 25
        assert module.DOC_LINKS_DEFAULT_ROOT == 'docs/custom'
        assert module.PYTHON_QUALITY_RUFF_SCOPE == ('packages/custom', 'tools')
        assert module.PYTHON_QUALITY_DOCSTRING_TARGET_DIRS == ('packages/custom', 'tools')
        assert module.PYTHON_QUALITY_DOCSTRING_COVERAGE_TARGET_DIRS == ('packages/custom',)
        assert module.PYTHON_QUALITY_CHANGED_PACKAGE_ROOTS == ('packages/custom',)
        assert module.QUALITY_INVENTORY_OUTPUT_JSON == 'var/reports/custom/quality.json'
        assert module.QUALITY_INVENTORY_OUTPUT_MD == 'var/reports/custom/quality.md'
        assert module.QUALITY_INVENTORY_POLICY_MODES == ('scheduled',)
        assert module.QUALITY_INVENTORY_COVERAGE_MODES == ('full',)
        assert module.QUALITY_INVENTORY_COVERAGE_MAX_UNCOVERED_CHECKS == 1
        assert module.QUALITY_INVENTORY_COVERAGE_MAX_UNCOVERED_RUNS == 2
        assert module.QUALITY_INVENTORY_COVERAGE_ALLOWED_UNCOVERED_CHECKS == (
            'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/checks/quality/one.py',
        )
        assert module.QUALITY_INVENTORY_COVERAGE_ALLOWED_UNCOVERED_CHECK_GROUPS == ('checks.docs',)
        assert module.QUALITY_INVENTORY_COVERAGE_ALLOWED_UNCOVERED_RUNS == (
            'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/run/run_one.py',
        )
        assert module.QUALITY_INVENTORY_COVERAGE_ALLOWED_UNCOVERED_RUN_GROUPS == (
            'run.analysis',
            'run.testing',
        )
        assert module.QUALITY_STRICT_MODES == ('full',)
        assert module.QUALITY_STRICT_AUDIT_MODES == ('ruff', 'vale')
        assert module.QUALITY_STRICT_RUFF_CONFIG == '.config/lint/python/ruff-custom.toml'
        assert module.QUALITY_STRICT_RUFF_SCOPE == ('packages/custom', 'tools')
        assert module.QUALITY_STRICT_RUFF_ADVISORY_RULES == ('FBT001', 'SLF001')
        assert module.QUALITY_STRICT_RUFF_ADVISORY_OUTPUT_FILE == (
            'var/reports/custom/ruff-advisory.json'
        )
        assert module.QUALITY_STRICT_RUFF_ADVISORY_SUMMARY_OUTPUT_FILE == (
            'var/reports/custom/ruff-advisory-summary.json'
        )
        assert module.QUALITY_STRICT_RUFF_ADVISORY_BUDGET_TOTAL == 3
        assert module.QUALITY_STRICT_RUFF_ADVISORY_BUDGET_BY_RULE == (
            ('FBT001', 2),
            ('SLF001', 1),
        )
        assert module.QUALITY_STRICT_RUFF_ADVISORY_BUDGET_BY_PATH_ROOT == (
            ('packages/custom', 2),
            ('tools', 1),
        )
        assert module.QUALITY_STRICT_RUFF_IGNORED_ADVISORY_RULES == ('E501', 'TRY003')
        assert module.QUALITY_STRICT_RUFF_IGNORED_ADVISORY_OUTPUT_FILE == (
            'var/reports/custom/ruff-ignored-advisory.json'
        )
        assert module.QUALITY_STRICT_RUFF_IGNORED_ADVISORY_SUMMARY_OUTPUT_FILE == (
            'var/reports/custom/ruff-ignored-advisory-summary.json'
        )
        assert module.QUALITY_STRICT_RUFF_IGNORED_ADVISORY_BUDGET_TOTAL == 5
        assert module.QUALITY_STRICT_RUFF_IGNORED_ADVISORY_BUDGET_BY_RULE == (
            ('E501', 3),
            ('TRY003', 2),
        )
        assert module.QUALITY_STRICT_RUFF_IGNORED_ADVISORY_BUDGET_BY_PATH_ROOT == (
            ('packages/custom', 4),
            ('tools', 1),
        )
        assert module.QUALITY_STRICT_MARKDOWNLINT_CONFIG == '.config/lint/markdown/custom.yaml'
        assert module.QUALITY_STRICT_MDFORMAT_CONFIG == '.config/lint/markdown/custom.toml'
        assert module.QUALITY_STRICT_MARKDOWN_SCOPE == ('docs/custom',)
        assert module.QUALITY_STRICT_VALE_CONFIG == '.config/lint/prose/custom.ini'
        assert module.QUALITY_STRICT_VALE_SCOPE == ('docs/custom', 'rules')
    finally:
        monkeypatch.delenv('DI_EFFECT_LINT_GATES_POLICY_PATH', raising=False)
        importlib.reload(module)


@pytest.mark.parametrize(
    ('ruff_scope', 'docstring_targets', 'coverage_targets', 'message'),
    [
        (
            ('packages',),
            (),
            ('packages',),
            'docstring_target_dirs must not be empty',
        ),
        (
            ('packages',),
            ('packages',),
            (),
            'docstring_coverage_target_dirs must not be empty',
        ),
        (
            ('packages',),
            ('packages', 'tools'),
            ('packages',),
            'ruff_scope must cover docstring_target_dirs: tools',
        ),
        (
            ('packages', 'tools'),
            ('packages',),
            ('packages', 'tools'),
            'docstring_coverage_target_dirs must be within docstring_target_dirs: tools',
        ),
    ],
)
def test_python_quality_scope_validation_rejects_conflicting_rules(
    ruff_scope: tuple[str, ...],
    docstring_targets: tuple[str, ...],
    coverage_targets: tuple[str, ...],
    message: str,
) -> None:
    with pytest.raises(ValueError, match=message):
        gate_policy._validate_python_quality_scopes(  # noqa: SLF001
            ruff_scope=ruff_scope,
            docstring_targets=docstring_targets,
            docstring_coverage_targets=coverage_targets,
        )
