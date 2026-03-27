"""Tests for doc metrics policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib

import di_effect_tooling.repo.doc_metrics_policy as doc_metrics_policy

# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded():
    assert doc_metrics_policy.DOC_METRICS_SOFT_THRESHOLD == 800
    assert doc_metrics_policy.DOC_METRICS_HARD_THRESHOLD == 1200
    assert doc_metrics_policy.DOC_METRICS_LARGEST_DOC_LIMIT == 20
    assert doc_metrics_policy.DOC_METRICS_METRICS_PATH.startswith('var/')


def test_policy_can_load_external_toml(monkeypatch, tmp_path):
    policy_path = tmp_path / 'doc_metrics.toml'
    policy_path.write_text(
        '\n'.join(
            [
                '[thresholds]',
                'soft = 400',
                'hard = 600',
                'health_excellent = 90',
                'health_good = 70',
                '',
                '[layout]',
                'ssot_subdir = "ssot_custom"',
                'research_subdir = "research_custom"',
                '',
                '[report]',
                'largest_documents_limit = 15',
                'largest_report_limit = 7',
                '',
                '[output]',
                'metrics_path = "./var/x/metrics.json"',
            ]
        )
        + '\n',
        encoding='utf-8',
    )
    monkeypatch.setenv('DI_EFFECT_DOC_METRICS_POLICY_PATH', str(policy_path))
    module = importlib.reload(doc_metrics_policy)
    try:
        assert module.DOC_METRICS_SOFT_THRESHOLD == 400
        assert module.DOC_METRICS_HARD_THRESHOLD == 600
        assert module.DOC_METRICS_HEALTH_EXCELLENT_THRESHOLD == 90
        assert module.DOC_METRICS_HEALTH_GOOD_THRESHOLD == 70
        assert module.DOC_METRICS_SSOT_SUBDIR == 'ssot_custom'
        assert module.DOC_METRICS_RESEARCH_SUBDIR == 'research_custom'
        assert module.DOC_METRICS_LARGEST_DOC_LIMIT == 15
        assert module.DOC_METRICS_LARGEST_REPORT_LIMIT == 7
        assert module.DOC_METRICS_METRICS_PATH == 'var/x/metrics.json'
    finally:
        monkeypatch.delenv('DI_EFFECT_DOC_METRICS_POLICY_PATH', raising=False)
        importlib.reload(module)
