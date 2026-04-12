"""Tests for di_effect_tooling.repo.governance_kernel.pivots."""

# ============================================================================
# Imports
# ============================================================================

from copy import deepcopy

import di_effect_tooling.repo.governance_kernel.api as api_module
import di_effect_tooling.repo.governance_kernel.pivots as module
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Tests
# ============================================================================


def test_load_governance_kernel_pivots_reads_required_top_level_fields() -> None:
    payload = module.load_governance_kernel_pivots(repo_root())

    assert payload['meta']['state'] == 'pivot_native'
    assert 'resolver' in payload
    assert 'registry' in payload
    assert 'pivots' in payload



def test_load_governance_kernel_pivot_schema_reads_required_contract() -> None:
    payload = module.load_governance_kernel_pivot_schema(repo_root())

    assert payload['title'] == 'di-effect governance pivot registry'
    assert 'pivots' in payload['required']
    assert 'resolver' in payload['properties']



def test_plan_pivot_ids_prefers_explicit_pivot_rows() -> None:
    plan = {
        'pivots': [
            {'id': 'repo.docs'},
            {'id': 'repo.docs'},
            {'id': 'repo.runtime'},
            {'id': 'not-a-pivot'},
        ]
    }

    assert module.plan_pivot_ids(plan) == ['repo.docs', 'repo.runtime']



def test_plan_pivot_ids_falls_back_to_subject_rows() -> None:
    plan = {
        'subjects': [
            {'id': 'repo.mcp'},
            {'id': 'repo.runtime'},
        ]
    }

    assert module.plan_pivot_ids(plan) == ['repo.mcp', 'repo.runtime']



def test_validate_governance_kernel_pivot_surface_reports_unknown_default_pivot() -> None:
    payload = deepcopy(module.load_governance_kernel_pivots(repo_root()))
    schema = module.load_governance_kernel_pivot_schema(repo_root())
    payload['resolver']['default_pivot'] = 'repo.unknown'

    issues = module.validate_governance_kernel_pivot_surface(payload, schema)

    assert 'pivot registry resolver.default_pivot references unknown pivot: repo.unknown' in issues



def test_validate_governance_kernel_pivot_surface_reports_missing_required_field() -> None:
    payload = deepcopy(module.load_governance_kernel_pivots(repo_root()))
    schema = module.load_governance_kernel_pivot_schema(repo_root())
    del payload['registry']

    issues = module.validate_governance_kernel_pivot_surface(payload, schema)

    assert 'pivot registry missing required field: registry' in issues
    assert 'pivot registry field `registry` must be a mapping.' in issues



def test_validate_governance_kernel_bootstrap_reports_missing_pivot_schema(monkeypatch) -> None:
    def _missing_schema(_root=None):
        raise FileNotFoundError('pivot schema missing')

    monkeypatch.setattr(api_module, 'load_governance_kernel_pivot_schema', _missing_schema)

    issues = api_module.validate_governance_kernel_bootstrap(repo_root())

    assert any('pivot schema load failed: pivot schema missing' in issue for issue in issues)
