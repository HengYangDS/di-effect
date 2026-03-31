"""Tests for scripts.checks.check_quality_tooling_inventory."""

# ============================================================================
# Imports
# ============================================================================

import json
from types import SimpleNamespace

import di_effect_tooling.cli.check_reporting as reporting_module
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


def test_run_accepts_group_based_allowlist(monkeypatch, tmp_path):
    messages = []

    def _capture(message, **kwargs):
        messages.append(message)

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
        monkeypatch.setattr(reporting_module, 'emit_line', _capture)
        monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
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
    assert messages == [
        'Quality tooling inventory coverage passed: uncovered checks 1/1, uncovered run scripts 2/2, backend gaps 0, excepted backends 0.'
    ]


def test_run_emits_failure_report_for_unknown_and_over_limit(monkeypatch, tmp_path):
    reports = []
    inventory = tmp_path / 'quality_inventory.json'
    inventory.write_text(
        json.dumps(
            {
                'script_coverage': {
                    'uncovered_check_scripts': ['scripts/checks/check_unknown_policy.py'],
                    'uncovered_run_scripts': ['scripts/run/run_unknown_tool.py'],
                }
            }
        )
        + '\n',
        encoding='utf-8',
    )

    monkeypatch.setattr(
        module, 'emit_report', lambda report, **kwargs: reports.append((report, kwargs))
    )
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'QUALITY_INVENTORY_COVERAGE_ALLOWED_UNCOVERED_CHECKS', ())
    monkeypatch.setattr(module, 'QUALITY_INVENTORY_COVERAGE_ALLOWED_UNCOVERED_CHECK_GROUPS', ())
    monkeypatch.setattr(module, 'QUALITY_INVENTORY_COVERAGE_ALLOWED_UNCOVERED_RUNS', ())
    monkeypatch.setattr(module, 'QUALITY_INVENTORY_COVERAGE_ALLOWED_UNCOVERED_RUN_GROUPS', ())

    exit_code = module._run(  # noqa: SLF001
        SimpleNamespace(
            inventory=str(inventory),
            max_uncovered_checks=0,
            max_uncovered_runs=0,
            warn_only=False,
        )
    )

    assert exit_code == 1
    assert reports == [
        (
            module._render_failure_report(  # noqa: SLF001
                inventory_path=inventory,
                root=tmp_path,
                uncovered_checks=['scripts/checks/check_unknown_policy.py'],
                uncovered_runs=['scripts/run/run_unknown_tool.py'],
                missing_backend_ids=[],
                excepted_backend_ids=[],
                unknown_checks=['scripts/checks/check_unknown_policy.py'],
                unknown_runs=['scripts/run/run_unknown_tool.py'],
                violations=[
                    'Found uncovered checks not in allowlist.',
                    'Found uncovered run scripts not in allowlist.',
                    'Uncovered checks count 1 exceeds max 0.',
                    'Uncovered run scripts count 1 exceeds max 0.',
                ],
                max_uncovered_checks=0,
                max_uncovered_runs=0,
                warn_only=False,
            ),
            {'level': 'error'},
        )
    ]


def test_run_emits_error_when_script_coverage_is_missing(monkeypatch, tmp_path):
    messages = []

    def _capture(message, **kwargs):
        messages.append(message)

    inventory = tmp_path / 'quality_inventory.json'
    inventory.write_text(json.dumps({'checks': []}) + '\n', encoding='utf-8')

    monkeypatch.setattr(reporting_module, 'emit_line', _capture)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    exit_code = module._run(  # noqa: SLF001
        SimpleNamespace(
            inventory=str(inventory),
            max_uncovered_checks=0,
            max_uncovered_runs=0,
            warn_only=False,
        )
    )

    assert exit_code == 2
    assert messages == [
        'Quality tooling inventory coverage error: missing script_coverage in quality_inventory.json.'
    ]


def test_run_fails_for_missing_unexcepted_principle_backend(monkeypatch, tmp_path):
    reports = []
    inventory = tmp_path / 'quality_inventory.json'
    inventory.write_text(
        json.dumps(
            {
                'script_coverage': {
                    'uncovered_check_scripts': [],
                    'uncovered_run_scripts': [],
                },
                'principle_tool_backends': {
                    'summary': {
                        'missing_backend_ids': ['semgrep'],
                        'excepted_backend_ids': [],
                    }
                },
            }
        )
        + '\n',
        encoding='utf-8',
    )

    monkeypatch.setattr(
        module, 'emit_report', lambda report, **kwargs: reports.append((report, kwargs))
    )
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    exit_code = module._run(  # noqa: SLF001
        SimpleNamespace(
            inventory=str(inventory),
            max_uncovered_checks=0,
            max_uncovered_runs=0,
            warn_only=False,
        )
    )

    assert exit_code == 1
    assert reports[0][1] == {'level': 'error'}
    assert 'Missing principle backends' in reports[0][0]
    assert 'semgrep' in reports[0][0]


def test_run_reports_excepted_principle_backends_without_failing(monkeypatch, tmp_path):
    messages = []

    def _capture(message, **kwargs):
        messages.append(message)

    inventory = tmp_path / 'quality_inventory.json'
    inventory.write_text(
        json.dumps(
            {
                'script_coverage': {
                    'uncovered_check_scripts': [],
                    'uncovered_run_scripts': [],
                },
                'principle_tool_backends': {
                    'summary': {
                        'missing_backend_ids': [],
                        'excepted_backend_ids': ['deptry', 'jscpd', 'semgrep'],
                    }
                },
            }
        )
        + '\n',
        encoding='utf-8',
    )

    monkeypatch.setattr(reporting_module, 'emit_line', _capture)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    exit_code = module._run(  # noqa: SLF001
        SimpleNamespace(
            inventory=str(inventory),
            max_uncovered_checks=0,
            max_uncovered_runs=0,
            warn_only=False,
        )
    )

    assert exit_code == 0
    assert messages == [
        'Quality tooling inventory coverage passed: uncovered checks 0/0, uncovered run scripts 0/0, backend gaps 0, excepted backends 3.'
    ]
