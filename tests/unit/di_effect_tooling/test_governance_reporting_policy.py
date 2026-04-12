"""Tests for governance reporting policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib

import di_effect_tooling.repo.governance_reporting_policy as governance_reporting_policy
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded():
    assert governance_reporting_policy.SECTION_GOVERNANCE_CONFIG_PATH.endswith(
        'section_governance.toml'
    )
    assert governance_reporting_policy.SECTION_GOVERNANCE_BASELINE_PATH is None
    assert governance_reporting_policy.SECTION_GOVERNANCE_HOTSPOT_LIMIT >= 1
    assert (
        governance_reporting_policy.GOVERNANCE_REFLECTION_OUTPUT_JSON_PATH
        == 'var/reports/governance/governance_reflection.json'
    )
    assert (
        governance_reporting_policy.GOVERNANCE_QUALITY_INVENTORY_JSON_PATH
        == 'var/reports/quality/quality_tooling_inventory.json'
    )
    assert governance_reporting_policy.GOVERNANCE_SCORECARD_MINIMUM_SCORE >= 1


def test_policy_can_load_external_toml(monkeypatch, tmp_path):
    policy_path = tmp_path / 'governance_reporting.toml'
    write_toml_mapping_text_file(
        policy_path,
        '\n'.join(
            [
                '[section_governance]',
                'config_path = ".config/custom/section.toml"',
                'baseline_path = "resources/custom/baseline.json"',
                'atlas_path = "var/reports/custom/section.json"',
                'history_path = "var/reports/custom/history.jsonl"',
                'weekly_json_path = "var/reports/custom/weekly.json"',
                'weekly_md_path = "var/reports/custom/weekly.md"',
                'hotspot_limit = 7',
                '',
                '[reflection]',
                'output_json_path = "var/reports/custom/reflection.json"',
                'output_md_path = "var/reports/custom/reflection.md"',
                '',
                '[mapping]',
                'output_json_path = "var/reports/custom/mapping.json"',
                'output_md_path = "var/reports/custom/mapping.md"',
                'docs_output_path = "docs/_generated/custom_mapping.md"',
                '',
                '[quality_inventory]',
                'inventory_json_path = "var/reports/custom/quality_inventory.json"',
                'history_path = "var/reports/custom/quality_history.jsonl"',
                'expected_max_uncovered_checks = 4',
                'expected_max_uncovered_runs = 22',
                '',
                '[scorecard]',
                'output_json_path = "var/reports/custom/scorecard.json"',
                'output_md_path = "var/reports/custom/scorecard.md"',
                'minimum_score = 91',
                'weight_section = 50',
                'weight_doc = 30',
                'weight_mapping = 20',
            ]
        )
        + '\n',
    )
    monkeypatch.setenv('DI_EFFECT_GOVERNANCE_REPORTING_POLICY_PATH', str(policy_path))
    module = importlib.reload(governance_reporting_policy)
    try:
        assert module.SECTION_GOVERNANCE_CONFIG_PATH == '.config/custom/section.toml'
        assert module.SECTION_GOVERNANCE_BASELINE_PATH == 'resources/custom/baseline.json'
        assert module.SECTION_GOVERNANCE_ATLAS_PATH == 'var/reports/custom/section.json'
        assert module.SECTION_GOVERNANCE_HISTORY_PATH == 'var/reports/custom/history.jsonl'
        assert module.SECTION_GOVERNANCE_WEEKLY_JSON_PATH == 'var/reports/custom/weekly.json'
        assert module.SECTION_GOVERNANCE_WEEKLY_MD_PATH == 'var/reports/custom/weekly.md'
        assert module.SECTION_GOVERNANCE_HOTSPOT_LIMIT == 7
        assert module.GOVERNANCE_REFLECTION_OUTPUT_JSON_PATH == 'var/reports/custom/reflection.json'
        assert module.GOVERNANCE_REFLECTION_OUTPUT_MD_PATH == 'var/reports/custom/reflection.md'
        assert module.GOVERNANCE_MAPPING_OUTPUT_JSON_PATH == 'var/reports/custom/mapping.json'
        assert module.GOVERNANCE_MAPPING_OUTPUT_MD_PATH == 'var/reports/custom/mapping.md'
        assert module.GOVERNANCE_MAPPING_DOCS_OUTPUT_PATH == 'docs/_generated/custom_mapping.md'
        assert (
            module.GOVERNANCE_QUALITY_INVENTORY_JSON_PATH
            == 'var/reports/custom/quality_inventory.json'
        )
        assert (
            module.GOVERNANCE_QUALITY_INVENTORY_HISTORY_PATH
            == 'var/reports/custom/quality_history.jsonl'
        )
        assert module.GOVERNANCE_QUALITY_INVENTORY_EXPECTED_MAX_UNCOVERED_CHECKS == 4
        assert module.GOVERNANCE_QUALITY_INVENTORY_EXPECTED_MAX_UNCOVERED_RUNS == 22
        assert module.GOVERNANCE_SCORECARD_OUTPUT_JSON_PATH == 'var/reports/custom/scorecard.json'
        assert module.GOVERNANCE_SCORECARD_OUTPUT_MD_PATH == 'var/reports/custom/scorecard.md'
        assert module.GOVERNANCE_SCORECARD_MINIMUM_SCORE == 91
        assert module.GOVERNANCE_SCORECARD_WEIGHT_SECTION == 50
        assert module.GOVERNANCE_SCORECARD_WEIGHT_DOC == 30
        assert module.GOVERNANCE_SCORECARD_WEIGHT_MAPPING == 20
    finally:
        monkeypatch.delenv('DI_EFFECT_GOVERNANCE_REPORTING_POLICY_PATH', raising=False)
        importlib.reload(module)
