"""Tests for doc metrics policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib
from pathlib import Path

import pytest

import di_effect_tooling.repo.docs.quality.metrics as doc_metrics_policy
from di_effect_stdlib.config.loaders.formats.toml import write_toml_mapping

# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded() -> None:
    assert doc_metrics_policy.DOC_METRICS_SOFT_THRESHOLD == 800
    assert doc_metrics_policy.DOC_METRICS_HARD_THRESHOLD == 1200
    assert doc_metrics_policy.DOC_METRICS_LARGEST_DOC_LIMIT == 20
    assert doc_metrics_policy.DOC_METRICS_METRICS_PATH.startswith('var/')


def test_policy_can_load_external_toml(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    policy_path = tmp_path / 'doc_metrics.toml'
    write_toml_mapping(
        policy_path,
        {
            'thresholds': {
                'soft': 400,
                'hard': 600,
                'health_excellent': 90,
                'health_good': 70,
            },
            'layout': {
                'ssot_subdir': 'ssot_custom',
                'research_subdir': 'research_custom',
            },
            'report': {
                'largest_documents_limit': 15,
                'largest_report_limit': 7,
            },
            'output': {'metrics_path': './var/x/metrics.json'},
        },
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
