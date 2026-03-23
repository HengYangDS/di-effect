"""Tests for scripts.checks.check_quality_tooling_inventory."""

# ============================================================================
# Imports
# ============================================================================

import json
from types import SimpleNamespace

from scripts.checks import check_quality_tooling_inventory as module

# ============================================================================
# Tests
# ============================================================================


def test_group_key_prefers_capability_domain_overrides():
    assert module._group_key('scripts/run/run_pyan.py') == 'run.analysis'  # noqa: SLF001
    assert module._group_key('scripts/run/run_mermaid_render.py') == 'run.docs_rendering'  # noqa: SLF001
    assert module._group_key('scripts/run/run_mcp_inspector.py') == 'run.operational'  # noqa: SLF001
    assert module._group_key('scripts/checks/check_section_headers.py') == 'checks.policy'  # noqa: SLF001


def test_find_unknown_paths_respects_allowed_groups():
    unknown = module._find_unknown_paths(  # noqa: SLF001
        [
            'scripts/run/run_pyan.py',
            'scripts/run/run_mcp_inspector.py',
            'scripts/run/run_unknown_tool.py',
        ],
        allowed_paths=set(),
        allowed_groups={'run.analysis', 'run.operational'},
    )
    assert unknown == ['scripts/run/run_unknown_tool.py']


def test_run_accepts_group_based_allowlist(tmp_path):
    inventory = tmp_path / 'quality_inventory.json'
    inventory.write_text(
        json.dumps(
            {
                'script_coverage': {
                    'uncovered_check_scripts': ['scripts/checks/check_section_headers.py'],
                    'uncovered_run_scripts': [
                        'scripts/run/run_pyan.py',
                        'scripts/run/run_mcp_inspector.py',
                    ],
                }
            }
        )
        + '\n',
        encoding='utf-8',
    )

    original_allowed_checks = module.QUALITY_INVENTORY_COVERAGE_ALLOWED_UNCOVERED_CHECKS
    original_allowed_check_groups = module.QUALITY_INVENTORY_COVERAGE_ALLOWED_UNCOVERED_CHECK_GROUPS
    original_allowed_runs = module.QUALITY_INVENTORY_COVERAGE_ALLOWED_UNCOVERED_RUNS
    original_allowed_run_groups = module.QUALITY_INVENTORY_COVERAGE_ALLOWED_UNCOVERED_RUN_GROUPS
    try:
        module.QUALITY_INVENTORY_COVERAGE_ALLOWED_UNCOVERED_CHECKS = (
            'scripts/checks/check_section_headers.py',
        )
        module.QUALITY_INVENTORY_COVERAGE_ALLOWED_UNCOVERED_CHECK_GROUPS = ()
        module.QUALITY_INVENTORY_COVERAGE_ALLOWED_UNCOVERED_RUNS = ()
        module.QUALITY_INVENTORY_COVERAGE_ALLOWED_UNCOVERED_RUN_GROUPS = (
            'run.analysis',
            'run.operational',
        )

        exit_code = module._run(  # noqa: SLF001
            SimpleNamespace(
                inventory=str(inventory),
                max_uncovered_checks=1,
                max_uncovered_runs=2,
                warn_only=False,
            )
        )
    finally:
        module.QUALITY_INVENTORY_COVERAGE_ALLOWED_UNCOVERED_CHECKS = original_allowed_checks
        module.QUALITY_INVENTORY_COVERAGE_ALLOWED_UNCOVERED_CHECK_GROUPS = (
            original_allowed_check_groups
        )
        module.QUALITY_INVENTORY_COVERAGE_ALLOWED_UNCOVERED_RUNS = original_allowed_runs
        module.QUALITY_INVENTORY_COVERAGE_ALLOWED_UNCOVERED_RUN_GROUPS = original_allowed_run_groups

    assert exit_code == 0
