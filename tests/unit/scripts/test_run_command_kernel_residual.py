"""Tests for remaining run command-kernel wrappers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace
from typing import List

import pytest

from scripts.run import run_agentic_mermaid_ci_gate
from scripts.run import run_agentic_mermaid_pipeline
from scripts.run import run_ai_ide_audit
from scripts.run import run_changed_tests
from scripts.run import run_diagram_design_workflow
from scripts.run import run_problem_triggered_acceptance
from scripts.run import run_quality_strict_audits
from scripts.run import run_scoped_pre_commit
from scripts.run import run_tests
from scripts.run import run_universal_gate
from scripts.run import run_work_tracking_cutover_dry_run
from scripts.run import run_work_tracking_daily_reconcile
from scripts.run import run_work_tracking_dual_track_reconcile
from scripts.run import run_work_tracking_master_switch_drill
from scripts.run import run_work_tracking_master_switch_snapshot
from scripts.run import run_work_tracking_ops_cycle
from scripts.run import run_work_tracking_stability_window
from scripts.run import run_work_tracking_state_mirror
from scripts.run import run_youtrack_channel_poc

# ============================================================================
# Test Data
# ============================================================================

RUN_CASES = (
    (
        run_agentic_mermaid_ci_gate,
        {},
        {},
        [],
        (),
    ),
    (
        run_agentic_mermaid_pipeline,
        {},
        {},
        [],
        (),
    ),
    (
        run_ai_ide_audit,
        {},
        {},
        [],
        (),
    ),
    (
        run_changed_tests,
        {},
        {'remainder': []},
        [],
        ([],),
    ),
    (
        run_diagram_design_workflow,
        {},
        {},
        [],
        (),
    ),
    (
        run_problem_triggered_acceptance,
        {},
        {},
        [],
        (),
    ),
    (
        run_quality_strict_audits,
        {},
        {},
        [],
        (),
    ),
    (
        run_scoped_pre_commit,
        {
            'pre_commit_config': '.pre-commit-config.yaml',
            'hook_stage': 'manual',
            'hook': None,
            'files': ['README.md'],
            'verbose': True,
            'color': True,
            'fail_fast': False,
            'show_diff_on_failure': True,
        },
        {
            'config': '.pre-commit-config.yaml',
            'hook_stage': 'manual',
            'hook': None,
            'files': ['README.md'],
            'verbose': True,
            'color': True,
            'fail_fast': False,
            'show_diff_on_failure': True,
        },
        [],
        (),
    ),
    (
        run_tests,
        {},
        {'remainder': []},
        [],
        ([],),
    ),
    (
        run_universal_gate,
        {},
        {},
        [],
        (),
    ),
    (
        run_work_tracking_cutover_dry_run,
        {},
        {},
        [],
        (),
    ),
    (
        run_work_tracking_daily_reconcile,
        {},
        {},
        [],
        (),
    ),
    (
        run_work_tracking_dual_track_reconcile,
        {},
        {},
        [],
        (),
    ),
    (
        run_work_tracking_master_switch_drill,
        {},
        {},
        [],
        (),
    ),
    (
        run_work_tracking_master_switch_snapshot,
        {},
        {},
        [],
        (),
    ),
    (
        run_work_tracking_ops_cycle,
        {},
        {},
        [],
        (),
    ),
    (
        run_work_tracking_stability_window,
        {},
        {},
        [],
        (),
    ),
    (
        run_work_tracking_state_mirror,
        {},
        {},
        [],
        (),
    ),
    (
        run_youtrack_channel_poc,
        {},
        {},
        [],
        (),
    ),
)

# ============================================================================
# Tests
# ============================================================================


@pytest.mark.parametrize(
    ('module', 'run_kwargs', 'expected_fields', 'ctx_args', 'expected_run_tail'),
    RUN_CASES,
)
def test_run_prepares_cli_args_before_dispatch_residual(
    monkeypatch,
    module,
    run_kwargs: dict,
    expected_fields: dict,
    ctx_args: List[str],
    expected_run_tail: tuple,
) -> None:
    calls = {}
    ctx = SimpleNamespace(args=list(ctx_args))

    def _fake_prepare_cli_args(ctx_value, **kwargs):
        calls['ctx'] = ctx_value
        calls['prepare_kwargs'] = dict(kwargs)
        payload = {
            key: value
            for key, value in kwargs.items()
            if key
            not in {'config_path', 'config_section', 'log_json', 'script_path', 'applied_attr'}
        }
        return SimpleNamespace(**payload)

    def _fake_run(*args, **kwargs):
        calls['run_call_args'] = args
        calls['run_call_kwargs'] = kwargs
        return 17

    monkeypatch.setattr(module, 'prepare_cli_args', _fake_prepare_cli_args)
    monkeypatch.setattr(module, '_run', _fake_run)
    if hasattr(module, 'validate_evidence_options'):
        monkeypatch.setattr(module, 'validate_evidence_options', lambda *_args, **_kwargs: None)
    if hasattr(module, '_validate_fallback'):
        monkeypatch.setattr(module, '_validate_fallback', lambda *_args, **_kwargs: None)

    code = module.run(
        ctx=ctx,
        config_path='config.toml',
        config_section='tools.run',
        log_json=True,
        **run_kwargs,
    )

    assert code == 17
    assert calls['ctx'] is ctx
    assert calls['prepare_kwargs']['config_path'] == 'config.toml'
    assert calls['prepare_kwargs']['config_section'] == 'tools.run'
    assert calls['prepare_kwargs']['log_json'] is True
    assert calls['prepare_kwargs']['script_path'] == Path(module.__file__)
    args = calls['run_call_args'][0]
    for field, value in expected_fields.items():
        assert getattr(args, field) == value
    assert calls['run_call_args'][1:] == expected_run_tail


@pytest.mark.parametrize('module', tuple(case[0] for case in RUN_CASES))
def test_main_delegates_to_run_app_residual(monkeypatch, module) -> None:
    monkeypatch.setattr(module, 'run_app', lambda app: 9)

    assert module.main() == 9
