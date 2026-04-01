"""Tests for run_policy listing and execution helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace

from scripts.run.policy import execution as policy_execution
from scripts.run.policy import listing as policy_listing

# ============================================================================
# Helpers
# ============================================================================


def _load_fake_evidence():
    support_path = Path(__file__).with_name('_run_policy_support.py')
    spec = importlib.util.spec_from_file_location('_run_policy_support', support_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f'Unable to load run-policy support at {support_path}')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module._FakeEvidence


_FakeEvidence = _load_fake_evidence()

# ============================================================================
# Tests
# ============================================================================


def test_policy_list_compact_output_shows_summary_and_runnable_steps_only(monkeypatch):
    emitted = []
    monkeypatch.setattr(policy_listing, 'emit_line', emitted.append)
    steps = [
        {
            'label': 'Run script policy',
            'command': ['python', 'scripts/checks/check_script_private_access.py'],
            'requires': ['scripts'],
            'group': 'Repo Structure',
        },
        {
            'label': 'Skip docs policy',
            'command': ['python', 'scripts/checks/check_doc_registry.py'],
            'requires': ['docs_ssot_md'],
            'group': 'Repo Structure',
        },
    ]
    policy_listing._print_steps(  # noqa: SLF001
        steps,
        changed_only=True,
        flags={'scripts': True, 'docs_ssot_md': False},
        changed_files=['scripts/run/run_policy.py'],
        policy_mode='local',
        list_verbose=False,
    )
    assert any(line.startswith('Summary: run=1 skip=1 total=2') for line in emitted)
    assert any(line == '  [run] Run script policy' for line in emitted)
    assert not any('Skip docs policy' in line for line in emitted)
    assert not any('scripts/checks/check_script_private_access.py' in line for line in emitted)
    assert any(line.startswith('Tip: add --list-verbose') for line in emitted)


def test_policy_list_verbose_output_includes_skipped_steps_and_commands(monkeypatch):
    emitted = []
    monkeypatch.setattr(policy_listing, 'emit_line', emitted.append)
    steps = [
        {
            'label': 'Run script policy',
            'command': ['python', 'scripts/checks/check_script_private_access.py'],
            'requires': ['scripts'],
            'group': 'Repo Structure',
        },
        {
            'label': 'Skip docs policy',
            'command': ['python', 'scripts/checks/check_doc_registry.py'],
            'requires': ['docs_ssot_md'],
            'group': 'Repo Structure',
        },
    ]
    policy_listing._print_steps(  # noqa: SLF001
        steps,
        changed_only=True,
        flags={'scripts': True, 'docs_ssot_md': False},
        changed_files=['scripts/run/run_policy.py'],
        policy_mode='local',
        list_verbose=True,
    )
    assert any(line.startswith('[run] Run script policy') for line in emitted)
    assert any(line.startswith('[skip] Skip docs policy') for line in emitted)
    assert any('scripts/checks/check_script_private_access.py' in line for line in emitted)
    assert any('scripts/checks/check_doc_registry.py' in line for line in emitted)


def test_policy_list_payload_contains_summary_totals():
    steps = [
        {
            'label': 'Run script policy',
            'command': ['python', 'scripts/checks/check_script_private_access.py'],
            'requires': ['scripts'],
            'group': 'Repo Structure',
            'group_key': 'repo_structure',
            'group_order': 4,
            'sequence': 10,
        },
        {
            'label': 'Skip docs policy',
            'command': ['python', 'scripts/checks/check_doc_registry.py'],
            'requires': ['docs_ssot_md'],
            'group': 'Repo Structure',
            'group_key': 'repo_structure',
            'group_order': 4,
            'sequence': 11,
        },
    ]
    payload = policy_listing._list_steps_payload(  # noqa: SLF001
        steps,
        changed_only=True,
        flags={'scripts': True, 'docs_ssot_md': False},
        changed_files=['scripts/run/run_policy.py'],
        policy_mode='local',
    )
    assert payload['summary']['run'] == 1
    assert payload['summary']['skip'] == 1
    assert payload['summary']['total'] == 2
    assert payload['summary']['groups'] == [
        {
            'group': 'Repo Structure',
            'run': 1,
            'skip': 1,
            'total': 2,
        }
    ]


def test_policy_execution_suppresses_skip_lines_without_verbose(tmp_path):
    evidence = _FakeEvidence()
    args = SimpleNamespace(changed_only=True, policy_mode='local', verbose_output=False)
    steps = [
        {
            'label': 'Run script policy',
            'command': ['python', 'scripts/checks/check_script_private_access.py'],
            'requires': ['scripts'],
            'group': 'Repo Structure',
        },
        {
            'label': 'Skip docs policy',
            'command': ['python', 'scripts/checks/check_doc_registry.py'],
            'requires': ['docs_ssot_md'],
            'group': 'Repo Structure',
        },
    ]
    exit_code, ran_any, _timings = policy_execution._run_steps(  # noqa: SLF001
        steps,
        args=args,
        env={},
        root=tmp_path,
        evidence=evidence,
        change_flags={'scripts': True, 'docs_ssot_md': False},
        changed_files=['scripts/run/run_policy.py'],
    )
    assert exit_code == 0
    assert ran_any is True
    assert any('Policy group: Repo Structure (run=1, skip=1)' in line for line in evidence.lines)
    assert not any(line.startswith('Skipping ') for line in evidence.lines)


def test_policy_execution_emits_skip_lines_when_verbose(tmp_path):
    evidence = _FakeEvidence()
    args = SimpleNamespace(changed_only=True, policy_mode='local', verbose_output=True)
    steps = [
        {
            'label': 'Run script policy',
            'command': ['python', 'scripts/checks/check_script_private_access.py'],
            'requires': ['scripts'],
            'group': 'Repo Structure',
        },
        {
            'label': 'Skip docs policy',
            'command': ['python', 'scripts/checks/check_doc_registry.py'],
            'requires': ['docs_ssot_md'],
            'group': 'Repo Structure',
        },
    ]
    exit_code, ran_any, _timings = policy_execution._run_steps(  # noqa: SLF001
        steps,
        args=args,
        env={},
        root=tmp_path,
        evidence=evidence,
        change_flags={'scripts': True, 'docs_ssot_md': False},
        changed_files=['scripts/run/run_policy.py'],
    )
    assert exit_code == 0
    assert ran_any is True
    assert any(line.startswith('Skipping Skip docs policy') for line in evidence.lines)


def test_policy_execution_parallel_readonly_enabled_by_default(monkeypatch):
    args = SimpleNamespace(changed_only=True, policy_mode='local', verbose_output=False)
    monkeypatch.delenv('DI_EFFECT_POLICY_PARALLEL_READONLY', raising=False)
    assert policy_execution._parallel_readonly_enabled(args) is True  # noqa: SLF001


def test_policy_execution_parallel_readonly_enabled_in_full_mode(monkeypatch):
    args = SimpleNamespace(changed_only=False, policy_mode='full', verbose_output=False)
    monkeypatch.delenv('DI_EFFECT_POLICY_PARALLEL_READONLY', raising=False)
    assert policy_execution._parallel_readonly_enabled(args) is True  # noqa: SLF001


def test_policy_execution_parallel_readonly_classifier():
    assert (
        policy_execution._is_read_only_parallel_step(  # noqa: SLF001
            {
                'label': 'Check script literals',
                'command': [
                    'python',
                    '-m',
                    'scripts.checks.check_script_literals',
                    '--changed-only',
                ],
            }
        )
        is True
    )
    assert (
        policy_execution._is_read_only_parallel_step(  # noqa: SLF001
            {
                'label': 'Sync templates',
                'command': ['python', '-m', 'scripts.sync.sync_ci_templates'],
            }
        )
        is False
    )


def test_policy_timing_telemetry_writes_jsonl(tmp_path, monkeypatch):
    evidence = _FakeEvidence()
    events = tmp_path / 'policy-timing.jsonl'
    monkeypatch.setenv('DI_EFFECT_POLICY_TIMING_EVENTS', str(events))
    code = policy_execution._record_timing_telemetry(  # noqa: SLF001
        evidence=evidence,
        root=tmp_path,
        policy_mode='local',
        changed_only=True,
        timings=[{'label': 'Check script literals', 'seconds': 0.5, 'exit_code': 0}],
        exit_code=0,
    )
    assert code == 0
    lines = events.read_text(encoding='utf-8').splitlines()
    assert len(lines) == 1
    payload = json.loads(lines[0])
    assert payload['event'] == 'policy_timing'
    assert payload['policy_mode'] == 'local'
    assert payload['changed_only'] is True
    assert payload['step_count'] == 1
    assert payload['total_seconds'] == 0.5
    assert payload['budget_exceeded'] is False


def test_policy_timing_telemetry_can_enforce_budget(tmp_path, monkeypatch):
    evidence = _FakeEvidence()
    events = tmp_path / 'policy-timing.jsonl'
    monkeypatch.setenv('DI_EFFECT_POLICY_TIMING_EVENTS', str(events))
    monkeypatch.setenv('DI_EFFECT_POLICY_PERF_ENFORCE', '1')
    monkeypatch.setenv('DI_EFFECT_POLICY_LOCAL_BUDGET_SECONDS', '0.2')
    code = policy_execution._record_timing_telemetry(  # noqa: SLF001
        evidence=evidence,
        root=tmp_path,
        policy_mode='local',
        changed_only=False,
        timings=[{'label': 'Check script literals', 'seconds': 0.5, 'exit_code': 0}],
        exit_code=0,
    )
    assert code == 2
    assert any('budget exceeded' in line.lower() for line in evidence.lines)
