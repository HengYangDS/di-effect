"""Tests for scripts.run.run_policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib
import json
from pathlib import Path
from types import SimpleNamespace

from scripts.run import run_policy
from scripts.run.policy import execution as policy_execution
from scripts.run.policy import listing as policy_listing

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


class _FakeEvidence:
    def __init__(self, evidence_dir=None):
        self.lines = []
        self.evidence_dir = evidence_dir
        self.latest = []
        self.closed = []

    def emit(self, line):  # noqa: ANN001
        self.lines.append(str(line))

    def run_command(self, _command, env=None, cwd=None):  # noqa: ANN001
        _ = (env, cwd)
        return 0

    def record_latest(self, name, extra=None):  # noqa: ANN001
        self.latest.append((name, extra))

    def close(self, status, exit_code):  # noqa: ANN001
        self.closed.append((status, exit_code))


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


def test_build_change_flags_includes_ci_templates_and_mcp_flags():
    flags = run_policy._build_change_flags(  # noqa: SLF001
        [
            '.github/workflows/ci.yml',
            'tools/mcp/mcp.shared.json',
            'scripts/run/run_policy.py',
            'tests/unit/scripts/test_run_policy.py',
            'docs/guide.md',
            '.config/tooling/repo/lint_gates.toml',
        ]
    )
    assert flags['ci_templates'] is True
    assert flags['mcp'] is True
    assert flags['scripts'] is True
    assert flags['tools'] is True
    assert flags['tests'] is True
    assert flags['markdown'] is True
    assert flags['quality_inventory'] is True
    assert flags['governance_reporting'] is True


def test_build_change_flags_keep_quality_and_governance_false_for_unrelated_markdown():
    flags = run_policy._build_change_flags(  # noqa: SLF001
        [
            'docs/studies/guide.md',
        ]
    )
    assert flags['quality_inventory'] is False
    assert flags['governance_reporting'] is False


def test_build_change_flags_treat_tool_stack_registry_as_quality_and_governance_input():
    flags = run_policy._build_change_flags(  # noqa: SLF001
        [
            '.config/tooling/repo/tool_stack_registry.toml',
        ]
    )
    assert flags['quality_inventory'] is True
    assert flags['governance_reporting'] is True


def test_build_change_flags_detects_handoff_contract_scope():
    flags = run_policy._build_change_flags(  # noqa: SLF001
        [
            'var/reports/agent_session_handoffs/2026-03-07/index.md',
        ]
    )
    assert flags['handoff'] is True


def test_build_change_flags_detects_doc_naming_policy_scope():
    flags = run_policy._build_change_flags(  # noqa: SLF001
        [
            'docs/operations/release/CHANGELOG.md',
            '.config/tooling/repo/doc_naming.toml',
        ]
    )
    assert flags['docs_md'] is True
    assert flags['doc_naming_policy'] is True


def test_attach_step_groups_assigns_metadata_and_sorts_by_group_order():
    steps = [
        {
            'label': 'Check spec deltas',
            'command': ['python', 'scripts/checks/check_spec_deltas.py'],
        },
        {
            'label': 'Check dependency consistency',
            'command': ['python', 'scripts/checks/check_dependency_consistency.py'],
        },
        {'label': 'Check ruff lint', 'command': ['python', '-m', 'ruff', 'check']},
    ]

    grouped = run_policy._attach_step_groups(steps)  # noqa: SLF001

    assert [step['label'] for step in grouped] == [
        'Check dependency consistency',
        'Check spec deltas',
        'Check ruff lint',
    ]
    assert all('group' in step for step in grouped)
    assert all('group_order' in step for step in grouped)
    assert all('sequence' in step for step in grouped)


def test_policy_steps_group_order_is_monotonic(tmp_path):
    changed_files = ['scripts/run/run_policy.py']
    flags = run_policy._build_change_flags(changed_files)  # noqa: SLF001
    flags.update(run_policy._resolve_cli_change_flags(tmp_path, changed_files))  # noqa: SLF001
    steps = run_policy._policy_steps(  # noqa: SLF001
        True,
        None,
        None,
        tmp_path,
        changed_files,
        changed_files,
        True,
        True,
        True,
        flags,
        'local',
        None,
        None,
        None,
    )
    grouped = run_policy._attach_step_groups(steps)  # noqa: SLF001
    group_orders = [int(step['group_order']) for step in grouped]
    assert group_orders == sorted(group_orders)


def test_policy_steps_enable_full_module_layout_env_in_full_mode(tmp_path):
    changed_files = ['scripts/run/run_policy.py']
    flags = run_policy._build_change_flags(changed_files)  # noqa: SLF001
    flags.update(run_policy._resolve_cli_change_flags(tmp_path, changed_files))  # noqa: SLF001
    steps = run_policy._policy_steps(  # noqa: SLF001
        False,
        None,
        None,
        tmp_path,
        changed_files,
        None,
        False,
        False,
        False,
        flags,
        'full',
        None,
        None,
        None,
    )
    module_layout_step = {step['label']: step for step in steps}['Check module layout']

    assert '--changed-only' not in module_layout_step['command']
    assert module_layout_step['env'] == {'DI_EFFECT_MODULE_LAYOUT_FULL': '1'}


def test_step_env_applies_step_specific_overrides():
    step_env = run_policy._step_env(  # noqa: SLF001
        'Check module layout',
        {'PYTHONPATH': 'repo-root'},
        policy_mode='full',
        step={'env': {'DI_EFFECT_MODULE_LAYOUT_FULL': '1'}},
    )

    assert step_env['PYTHONPATH'] == 'repo-root'
    assert step_env['DI_EFFECT_MODULE_LAYOUT_FULL'] == '1'


def test_step_env_applies_safe_cache_overrides_in_full_mode():
    step_env = run_policy._step_env(  # noqa: SLF001
        'Check markdown lint',
        {},
        policy_mode='full',
        step={},
    )

    assert step_env['DI_EFFECT_MARKDOWN_LINT_CACHE'] == '1'


def test_run_policy_materializes_changed_scope_manifest_for_steps(monkeypatch, tmp_path):
    captured = {}
    evidence_dir = tmp_path / 'var' / 'evidence' / 'policy-run'
    fake_evidence = _FakeEvidence(evidence_dir=evidence_dir)

    monkeypatch.setattr(run_policy, 'apply_cli_options', lambda *_args, **_kwargs: None)
    monkeypatch.setattr(run_policy, 'validate_evidence_options', lambda *_args, **_kwargs: None)
    monkeypatch.setattr(run_policy, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        run_policy,
        '_resolve_changed',
        lambda _root, _args: (
            ['.config/tooling/repo/config_layout_policy.toml', 'scripts/demo.py'],
            {'config': True, 'scripts': True},
        ),
    )
    monkeypatch.setattr(run_policy, '_resolve_docs_scoped_files', lambda *_args: [])
    monkeypatch.setattr(
        run_policy,
        '_policy_steps',
        lambda *_args, **_kwargs: [
            {
                'label': 'Check config layout',
                'command': ['python', 'scripts/checks/check_config_layout.py'],
            }
        ],
    )
    monkeypatch.setattr(
        run_policy,
        '_handle_changed_only',
        lambda *args, **_kwargs: (args[1], args[2], args[3], args[5]),
    )
    monkeypatch.setattr(run_policy, '_attach_step_groups', lambda steps: steps)
    monkeypatch.setattr(run_policy, 'apply_pythonpath', dict)
    monkeypatch.setattr(
        run_policy,
        'EvidenceSession',
        SimpleNamespace(from_args=lambda **_kwargs: fake_evidence),
    )
    monkeypatch.setattr(run_policy, '_emit_timing_summary', lambda *_args, **_kwargs: None)
    monkeypatch.setattr(run_policy, '_record_timing_telemetry', lambda **_kwargs: 0)
    monkeypatch.setattr(run_policy, '_resolve_section_governance_stage', lambda _mode: 'changed')
    monkeypatch.setattr(
        run_policy,
        '_resolve_active_scope_legacy_terms_enabled',
        lambda _mode: False,
    )
    monkeypatch.setattr(run_policy, '_resolve_non_semantic_naming_enabled', lambda _mode: False)

    def _capture_run_steps(steps, *, args, env, root, evidence, change_flags, changed_files):  # noqa: ANN001
        _ = (steps, args, root, evidence, change_flags)
        captured['changed_files'] = list(changed_files or [])
        captured['manifest_path'] = env['DI_EFFECT_CHANGED_FILES_MANIFEST']
        captured['manifest_body'] = (
            Path(env['DI_EFFECT_CHANGED_FILES_MANIFEST']).read_text(encoding='utf-8').splitlines()
        )
        return 0, True, []

    monkeypatch.setattr(run_policy, '_run_steps', _capture_run_steps)

    exit_code = run_policy.run(
        None,
        verbose_output=False,
        evidence_dir=None,
        evidence_tag=None,
        list_gates=False,
        list_json=False,
        list_verbose=False,
        policy_mode='fast',
        fast=False,
        changed_only=True,
        base='origin/main',
        head='HEAD',
        docs_changed_only=True,
        mypy_changed_only=True,
        cli_changed_only=True,
    )

    assert exit_code == 0
    assert Path(captured['manifest_path']).parent == evidence_dir
    assert captured['manifest_body'] == [
        '.config/tooling/repo/config_layout_policy.toml',
        'scripts/demo.py',
    ]
    assert captured['changed_files'] == [
        '.config/tooling/repo/config_layout_policy.toml',
        'scripts/demo.py',
    ]


def test_run_policy_clears_inherited_changed_scope_manifest_in_full_mode(monkeypatch, tmp_path):
    captured = {}
    fake_evidence = _FakeEvidence(evidence_dir=tmp_path / 'var' / 'evidence' / 'policy-run')

    monkeypatch.setattr(run_policy, 'apply_cli_options', lambda *_args, **_kwargs: None)
    monkeypatch.setattr(run_policy, 'validate_evidence_options', lambda *_args, **_kwargs: None)
    monkeypatch.setattr(run_policy, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(run_policy, '_resolve_changed', lambda _root, _args: (None, {}))
    monkeypatch.setattr(run_policy, '_resolve_docs_scoped_files', lambda *_args: None)
    monkeypatch.setattr(
        run_policy,
        '_policy_steps',
        lambda *_args, **_kwargs: [
            {
                'label': 'Check config layout',
                'command': ['python', 'scripts/checks/check_config_layout.py'],
            }
        ],
    )
    monkeypatch.setattr(
        run_policy,
        '_handle_changed_only',
        lambda *args, **_kwargs: (args[1], args[2], args[3], args[5]),
    )
    monkeypatch.setattr(run_policy, '_attach_step_groups', lambda steps: steps)
    monkeypatch.setattr(
        run_policy,
        'apply_pythonpath',
        lambda: {'DI_EFFECT_CHANGED_FILES_MANIFEST': str(tmp_path / 'stale-manifest.txt')},
    )
    monkeypatch.setattr(
        run_policy,
        'EvidenceSession',
        SimpleNamespace(from_args=lambda **_kwargs: fake_evidence),
    )
    monkeypatch.setattr(run_policy, '_emit_timing_summary', lambda *_args, **_kwargs: None)
    monkeypatch.setattr(run_policy, '_record_timing_telemetry', lambda **_kwargs: 0)
    monkeypatch.setattr(run_policy, '_resolve_section_governance_stage', lambda _mode: 'full')
    monkeypatch.setattr(
        run_policy,
        '_resolve_active_scope_legacy_terms_enabled',
        lambda _mode: False,
    )
    monkeypatch.setattr(run_policy, '_resolve_non_semantic_naming_enabled', lambda _mode: False)

    def _capture_run_steps(steps, *, args, env, root, evidence, change_flags, changed_files):  # noqa: ANN001
        _ = (steps, args, root, evidence, change_flags, changed_files)
        captured['env'] = dict(env)
        return 0, True, []

    monkeypatch.setattr(run_policy, '_run_steps', _capture_run_steps)

    exit_code = run_policy.run(
        None,
        verbose_output=False,
        evidence_dir=None,
        evidence_tag=None,
        list_gates=False,
        list_json=False,
        list_verbose=False,
        policy_mode='full',
        fast=False,
        changed_only=False,
        base=None,
        head=None,
        docs_changed_only=False,
        mypy_changed_only=False,
        cli_changed_only=False,
    )

    assert exit_code == 0
    assert 'DI_EFFECT_CHANGED_FILES_MANIFEST' not in captured['env']


def test_policy_steps_local_mode_skips_full_warning_format_selection(tmp_path):
    docs_file = tmp_path / 'docs' / 'guide.md'
    docs_file.parent.mkdir(parents=True, exist_ok=True)
    docs_file.write_text('# guide\n', encoding='utf-8')
    changed_files = ['docs/guide.md']
    flags = run_policy._build_change_flags(changed_files)  # noqa: SLF001
    flags.update(run_policy._resolve_cli_change_flags(tmp_path, changed_files))  # noqa: SLF001
    steps = run_policy._policy_steps(  # noqa: SLF001
        True,
        None,
        None,
        tmp_path,
        changed_files,
        changed_files,
        True,
        True,
        True,
        flags,
        'local',
        None,
        None,
        None,
    )
    by_label = {step['label']: step for step in steps}
    full_warning = by_label['Check format selection (full, warning)']
    changed_blocking = by_label['Check format selection (changed, blocking)']

    assert (
        run_policy._should_run_step(  # noqa: SLF001
            full_warning,
            changed_only=True,
            flags=flags,
            changed_files=changed_files,
            policy_mode='local',
        )
        is False
    )
    assert (
        run_policy._should_run_step(  # noqa: SLF001
            changed_blocking,
            changed_only=True,
            flags=flags,
            changed_files=changed_files,
            policy_mode='local',
        )
        is True
    )


def test_policy_steps_define_refined_requires_for_fast_mode(tmp_path):
    docs_file = tmp_path / 'docs' / 'guide.md'
    docs_file.parent.mkdir(parents=True, exist_ok=True)
    docs_file.write_text('# guide\n', encoding='utf-8')
    changed_files = ['docs/guide.md']
    flags = run_policy._build_change_flags(changed_files)  # noqa: SLF001
    flags.update(run_policy._resolve_cli_change_flags(tmp_path, changed_files))  # noqa: SLF001
    steps = run_policy._policy_steps(  # noqa: SLF001
        True,
        None,
        None,
        tmp_path,
        changed_files,
        changed_files,
        True,
        True,
        True,
        flags,
        'local',
        None,
        None,
        None,
    )
    by_label = {step['label']: step for step in steps}

    assert by_label['Check CI template consistency']['requires'] == ['ci_templates']
    assert by_label['Check OpenSpec artifact path contract']['requires'] == [
        'markdown',
        'ci_templates',
    ]
    assert by_label['Check agent backend contract']['requires'] == ['markdown']
    assert by_label['Check doc registry sync']['requires'] == ['docs', 'scripts']
    assert by_label['Check doc naming']['requires'] == ['docs_md', 'doc_naming_policy']
    assert by_label['Check doc filename casing']['requires'] == ['markdown', 'doc_naming_policy']
    assert by_label['Check doc path guidance']['requires'] == ['markdown']
    assert by_label['Check OpenSpec archive layout']['requires'] == []
    assert by_label['Check action profile contracts']['requires'] == ['scripts', 'config']
    assert by_label['Check MCP render contract']['requires'] == ['mcp', 'config']
    assert by_label['Check tools state']['requires'] == ['tools', 'config']
    assert by_label['Check test layout']['requires'] == ['tests']
    assert by_label['Check non-canonical artifact paths']['requires'] == ['markdown']
    assert by_label['Check script literals']['requires'] == ['text']
    assert by_label['Check tool-stack drift']['requires'] == ['text']
    assert by_label['Check Temporal runtime governance']['requires'] == ['text']
    assert by_label['Check Temporal domain boundaries']['requires'] == ['text']
    assert by_label['Check opportunity discovery scope']['requires'] == [
        'packages',
        'scripts',
        'tests',
        'examples',
        'tools',
    ]
    assert by_label['Check design doc counts']['modes'] == ['full', 'scheduled']
    assert by_label['Check quality tooling inventory']['requires'] == ['quality_inventory']
    assert by_label['Check quality tooling inventory coverage']['requires'] == ['quality_inventory']
    assert by_label['Check governance mapping']['requires'] == ['governance_reporting']
    assert by_label['Generate governance scorecard']['requires'] == ['governance_reporting']
    assert by_label['Check package import contracts']['requires'] == [
        'packages',
        'config',
    ]
    assert by_label['Check module dependency contracts']['requires'] == [
        'packages',
        'config',
    ]
    assert by_label['Check import boundary contracts']['requires'] == [
        'packages',
        'tests',
        'examples',
        'scripts',
        'tools',
        'config',
    ]


def test_policy_steps_run_pydoclint_and_docstring_coverage_for_script_python_changes(tmp_path):
    script_path = tmp_path / 'scripts' / 'run' / 'demo.py'
    script_path.parent.mkdir(parents=True, exist_ok=True)
    script_path.write_text('def demo() -> None:\n    return None\n', encoding='utf-8')
    changed_files = ['scripts/run/demo.py']
    flags = run_policy._build_change_flags(changed_files)  # noqa: SLF001
    flags.update(run_policy._resolve_cli_change_flags(tmp_path, changed_files))  # noqa: SLF001
    steps = run_policy._policy_steps(  # noqa: SLF001
        True,
        None,
        None,
        tmp_path,
        changed_files,
        changed_files,
        True,
        True,
        True,
        flags,
        'local',
        None,
        None,
        None,
    )
    by_label = {step['label']: step for step in steps}
    pydoclint_step = by_label['Check pydoclint']
    public_import_step = by_label['Check public import contracts']
    docstr_step = by_label['Check docstring coverage']

    assert pydoclint_step['requires'] == ['python']
    assert docstr_step['requires'] == ['python']
    assert 'scripts/run/demo.py' in pydoclint_step['command']
    assert 'scripts/run/demo.py' in public_import_step['command']
    assert 'scripts/run/demo.py' in docstr_step['command']
    assert (
        run_policy._should_run_step(  # noqa: SLF001
            pydoclint_step,
            changed_only=True,
            flags=flags,
            changed_files=changed_files,
            policy_mode='local',
        )
        is True
    )
    assert (
        run_policy._should_run_step(  # noqa: SLF001
            public_import_step,
            changed_only=True,
            flags=flags,
            changed_files=changed_files,
            policy_mode='local',
        )
        is True
    )
    assert (
        run_policy._should_run_step(  # noqa: SLF001
            docstr_step,
            changed_only=True,
            flags=flags,
            changed_files=changed_files,
            policy_mode='local',
        )
        is True
    )


def test_policy_steps_run_public_import_contracts_for_doc_changes(tmp_path):
    doc_path = tmp_path / 'docs' / 'guide.md'
    doc_path.parent.mkdir(parents=True, exist_ok=True)
    doc_path.write_text('# Guide\n', encoding='utf-8')
    changed_files = ['docs/guide.md']
    flags = run_policy._build_change_flags(changed_files)  # noqa: SLF001
    flags.update(run_policy._resolve_cli_change_flags(tmp_path, changed_files))  # noqa: SLF001
    steps = run_policy._policy_steps(  # noqa: SLF001
        True,
        None,
        None,
        tmp_path,
        changed_files,
        changed_files,
        True,
        True,
        True,
        flags,
        'local',
        None,
        None,
        None,
    )
    by_label = {step['label']: step for step in steps}
    public_import_step = by_label['Check public import contracts']

    assert public_import_step['command'] == [
        run_policy.sys.executable,
        'scripts/checks/check_public_import_contracts.py',
        'docs/guide.md',
    ]


def test_build_change_flags_omit_retired_ty_baseline_flag():
    flags = run_policy._build_change_flags(  # noqa: SLF001
        ['rules/lint/baselines/ty-baseline.json']
    )

    assert 'ty_baseline' not in flags


def test_policy_steps_skip_quality_inventory_and_governance_without_relevant_changes(tmp_path):
    script_path = tmp_path / 'scripts' / 'run' / 'demo.py'
    script_path.parent.mkdir(parents=True, exist_ok=True)
    script_path.write_text('def demo() -> None:\n    return None\n', encoding='utf-8')
    changed_files = ['scripts/run/demo.py']
    flags = run_policy._build_change_flags(changed_files)  # noqa: SLF001
    flags.update(run_policy._resolve_cli_change_flags(tmp_path, changed_files))  # noqa: SLF001
    steps = run_policy._policy_steps(  # noqa: SLF001
        True,
        None,
        None,
        tmp_path,
        changed_files,
        changed_files,
        True,
        True,
        True,
        flags,
        'local',
        None,
        None,
        None,
    )
    by_label = {step['label']: step for step in steps}
    quality_inventory_step = by_label['Check quality tooling inventory']
    quality_inventory_coverage_step = by_label['Check quality tooling inventory coverage']
    governance_mapping_step = by_label['Check governance mapping']
    governance_scorecard_step = by_label['Generate governance scorecard']

    assert (
        run_policy._should_run_step(  # noqa: SLF001
            quality_inventory_step,
            changed_only=True,
            flags=flags,
            changed_files=changed_files,
            policy_mode='local',
        )
        is False
    )
    assert (
        run_policy._should_run_step(  # noqa: SLF001
            quality_inventory_coverage_step,
            changed_only=True,
            flags=flags,
            changed_files=changed_files,
            policy_mode='local',
        )
        is False
    )
    assert (
        run_policy._should_run_step(  # noqa: SLF001
            governance_mapping_step,
            changed_only=True,
            flags=flags,
            changed_files=changed_files,
            policy_mode='local',
        )
        is False
    )
    assert (
        run_policy._should_run_step(  # noqa: SLF001
            governance_scorecard_step,
            changed_only=True,
            flags=flags,
            changed_files=changed_files,
            policy_mode='local',
        )
        is False
    )


def test_policy_steps_run_quality_inventory_and_governance_when_relevant_inputs_change(tmp_path):
    lint_gate_path = tmp_path / '.config' / 'tooling' / 'repo' / 'lint_gates.toml'
    lint_gate_path.parent.mkdir(parents=True, exist_ok=True)
    lint_gate_path.write_text('[meta]\nversion = 1\n', encoding='utf-8')
    changed_files = ['.config/tooling/repo/lint_gates.toml']
    flags = run_policy._build_change_flags(changed_files)  # noqa: SLF001
    flags.update(run_policy._resolve_cli_change_flags(tmp_path, changed_files))  # noqa: SLF001
    steps = run_policy._policy_steps(  # noqa: SLF001
        True,
        None,
        None,
        tmp_path,
        changed_files,
        changed_files,
        True,
        True,
        True,
        flags,
        'full',
        None,
        None,
        None,
    )
    by_label = {step['label']: step for step in steps}
    quality_inventory_step = by_label['Check quality tooling inventory']
    quality_inventory_coverage_step = by_label['Check quality tooling inventory coverage']
    governance_mapping_step = by_label['Check governance mapping']
    governance_scorecard_step = by_label['Generate governance scorecard']

    assert flags['quality_inventory'] is True
    assert flags['governance_reporting'] is True
    assert (
        run_policy._should_run_step(  # noqa: SLF001
            quality_inventory_step,
            changed_only=True,
            flags=flags,
            changed_files=changed_files,
            policy_mode='full',
        )
        is True
    )
    assert (
        run_policy._should_run_step(  # noqa: SLF001
            quality_inventory_coverage_step,
            changed_only=True,
            flags=flags,
            changed_files=changed_files,
            policy_mode='full',
        )
        is False
    )
    assert (
        run_policy._should_run_step(  # noqa: SLF001
            governance_mapping_step,
            changed_only=True,
            flags=flags,
            changed_files=changed_files,
            policy_mode='full',
        )
        is True
    )
    assert (
        run_policy._should_run_step(  # noqa: SLF001
            governance_scorecard_step,
            changed_only=True,
            flags=flags,
            changed_files=changed_files,
            policy_mode='full',
        )
        is True
    )


def test_policy_steps_skip_report_generation_in_local_mode(tmp_path):
    ssot_doc = tmp_path / 'docs' / 'ssot' / 'guide.md'
    ssot_doc.parent.mkdir(parents=True, exist_ok=True)
    ssot_doc.write_text('# guide\n', encoding='utf-8')
    changed_files = ['docs/guides/guide.md']
    flags = run_policy._build_change_flags(changed_files)  # noqa: SLF001
    flags.update(run_policy._resolve_cli_change_flags(tmp_path, changed_files))  # noqa: SLF001
    steps = run_policy._policy_steps(  # noqa: SLF001
        True,
        None,
        None,
        tmp_path,
        changed_files,
        changed_files,
        True,
        True,
        True,
        flags,
        'local',
        None,
        None,
        None,
    )
    by_label = {step['label']: step for step in steps}
    governance_mapping_step = by_label['Check governance mapping']
    governance_scorecard_step = by_label['Generate governance scorecard']
    compliance_report_step = by_label['Generate compliance report']
    format_migration_audit_step = by_label['Generate format migration audit']

    assert (
        run_policy._should_run_step(  # noqa: SLF001
            governance_mapping_step,
            changed_only=True,
            flags=flags,
            changed_files=changed_files,
            policy_mode='local',
        )
        is True
    )
    assert (
        run_policy._should_run_step(  # noqa: SLF001
            governance_scorecard_step,
            changed_only=True,
            flags=flags,
            changed_files=changed_files,
            policy_mode='local',
        )
        is False
    )
    assert (
        run_policy._should_run_step(  # noqa: SLF001
            compliance_report_step,
            changed_only=True,
            flags=flags,
            changed_files=changed_files,
            policy_mode='local',
        )
        is False
    )
    assert (
        run_policy._should_run_step(  # noqa: SLF001
            format_migration_audit_step,
            changed_only=True,
            flags=flags,
            changed_files=changed_files,
            policy_mode='local',
        )
        is False
    )


def test_policy_steps_scope_doc_checks_to_changed_ssot_paths(tmp_path):
    guide = tmp_path / 'docs' / 'guides' / 'reference' / 'spec-workflow.md'
    dec = tmp_path / 'docs' / 'dec' / 'accepted' / 'dec-001-open-spec-governance.md'
    guide.parent.mkdir(parents=True, exist_ok=True)
    dec.parent.mkdir(parents=True, exist_ok=True)
    guide.write_text('# guide\n', encoding='utf-8')
    dec.write_text('# dec\n', encoding='utf-8')
    changed_files = [
        'docs/guides/reference/spec-workflow.md',
        'docs/dec/accepted/dec-001-open-spec-governance.md',
    ]
    flags = run_policy._build_change_flags(changed_files)  # noqa: SLF001
    flags.update(run_policy._resolve_cli_change_flags(tmp_path, changed_files))  # noqa: SLF001
    steps = run_policy._policy_steps(  # noqa: SLF001
        True,
        None,
        None,
        tmp_path,
        changed_files,
        changed_files,
        True,
        True,
        True,
        flags,
        'local',
        None,
        None,
        None,
    )
    by_label = {step['label']: step for step in steps}
    doc_registry_sync_step = by_label['Check doc registry sync']
    doc_naming_step = by_label['Check doc naming']
    doc_filename_step = by_label['Check doc filename casing']
    doc_path_guidance_step = by_label['Check doc path guidance']
    doc_registry_step = by_label['Check doc registry']

    assert doc_registry_sync_step['command'] == [
        run_policy.sys.executable,
        '-m',
        'scripts.docs.generate_ssot_views',
        '--check',
    ]
    assert doc_naming_step['command'][:4] == [
        run_policy.sys.executable,
        'scripts/checks/check_doc_naming.py',
        '--root',
        'docs',
    ]
    assert doc_naming_step['command'][4:] == changed_files
    assert doc_filename_step['command'] == [
        run_policy.sys.executable,
        'scripts/checks/check_doc_filename_casing.py',
        *changed_files,
    ]
    assert doc_path_guidance_step['command'] == [
        run_policy.sys.executable,
        'scripts/checks/check_doc_path_guidance.py',
    ]
    assert doc_registry_step['command'] == [
        run_policy.sys.executable,
        'scripts/checks/check_doc_registry.py',
        *changed_files,
    ]


def test_policy_steps_run_doc_registry_sync_for_docs_meta_and_generator_changes(tmp_path):
    registry_path = tmp_path / 'docs' / '_meta' / 'registry.toml'
    generator_path = tmp_path / 'scripts' / 'docs' / 'generate_ssot_views.py'
    registry_path.parent.mkdir(parents=True, exist_ok=True)
    generator_path.parent.mkdir(parents=True, exist_ok=True)
    registry_path.write_text('version = 1\n', encoding='utf-8')
    generator_path.write_text('print("ok")\n', encoding='utf-8')

    docs_changed_files = ['docs/_meta/registry.toml']
    docs_flags = run_policy._build_change_flags(docs_changed_files)  # noqa: SLF001
    docs_flags.update(run_policy._resolve_cli_change_flags(tmp_path, docs_changed_files))  # noqa: SLF001
    docs_steps = run_policy._policy_steps(  # noqa: SLF001
        True,
        None,
        None,
        tmp_path,
        docs_changed_files,
        docs_changed_files,
        True,
        True,
        True,
        docs_flags,
        'local',
        None,
        None,
        None,
    )
    docs_step = {step['label']: step for step in docs_steps}['Check doc registry sync']

    assert (
        run_policy._should_run_step(  # noqa: SLF001
            docs_step,
            changed_only=True,
            flags=docs_flags,
            changed_files=docs_changed_files,
            policy_mode='local',
        )
        is True
    )

    generator_changed_files = ['scripts/docs/generate_ssot_views.py']
    generator_flags = run_policy._build_change_flags(generator_changed_files)  # noqa: SLF001
    generator_flags.update(  # noqa: SLF001
        run_policy._resolve_cli_change_flags(tmp_path, generator_changed_files)
    )
    generator_steps = run_policy._policy_steps(  # noqa: SLF001
        True,
        None,
        None,
        tmp_path,
        generator_changed_files,
        generator_changed_files,
        True,
        True,
        True,
        generator_flags,
        'local',
        None,
        None,
        None,
    )
    generator_step = {step['label']: step for step in generator_steps}['Check doc registry sync']

    assert (
        run_policy._should_run_step(  # noqa: SLF001
            generator_step,
            changed_only=True,
            flags=generator_flags,
            changed_files=generator_changed_files,
            policy_mode='local',
        )
        is True
    )


def test_policy_steps_run_doc_filename_casing_for_root_markdown_changes(tmp_path):
    agents = tmp_path / 'AGENTS.md'
    agents.write_text('# Agent Entry Points\n', encoding='utf-8')
    changed_files = ['AGENTS.md']
    flags = run_policy._build_change_flags(changed_files)  # noqa: SLF001
    flags.update(run_policy._resolve_cli_change_flags(tmp_path, changed_files))  # noqa: SLF001
    steps = run_policy._policy_steps(  # noqa: SLF001
        True,
        None,
        None,
        tmp_path,
        changed_files,
        changed_files,
        True,
        True,
        True,
        flags,
        'local',
        None,
        None,
        None,
    )
    by_label = {step['label']: step for step in steps}
    casing_step = by_label['Check doc filename casing']

    assert flags['markdown'] is True
    assert casing_step['command'] == [
        run_policy.sys.executable,
        'scripts/checks/check_doc_filename_casing.py',
        'AGENTS.md',
    ]
    assert (
        run_policy._should_run_step(  # noqa: SLF001
            casing_step,
            changed_only=True,
            flags=flags,
            changed_files=changed_files,
            policy_mode='local',
        )
        is True
    )


def test_policy_steps_run_doc_naming_for_non_ssot_docs_changes(tmp_path):
    changelog = tmp_path / 'docs' / 'operations' / 'release' / 'CHANGELOG.md'
    changelog.parent.mkdir(parents=True, exist_ok=True)
    changelog.write_text('# Changelog\n', encoding='utf-8')
    changed_files = ['docs/operations/release/CHANGELOG.md']
    flags = run_policy._build_change_flags(changed_files)  # noqa: SLF001
    flags.update(run_policy._resolve_cli_change_flags(tmp_path, changed_files))  # noqa: SLF001
    steps = run_policy._policy_steps(  # noqa: SLF001
        True,
        None,
        None,
        tmp_path,
        changed_files,
        changed_files,
        True,
        True,
        True,
        flags,
        'local',
        None,
        None,
        None,
    )
    by_label = {step['label']: step for step in steps}
    naming_step = by_label['Check doc naming']

    assert flags['docs_md'] is True
    assert naming_step['command'] == [
        run_policy.sys.executable,
        'scripts/checks/check_doc_naming.py',
        '--root',
        'docs',
        'docs/operations/release/CHANGELOG.md',
    ]
    assert (
        run_policy._should_run_step(  # noqa: SLF001
            naming_step,
            changed_only=True,
            flags=flags,
            changed_files=changed_files,
            policy_mode='local',
        )
        is True
    )


def test_policy_steps_run_doc_path_guidance_for_root_markdown_changes(tmp_path):
    agents = tmp_path / 'AGENTS.md'
    agents.write_text('# Agent Entry Points\n', encoding='utf-8')
    changed_files = ['AGENTS.md']
    flags = run_policy._build_change_flags(changed_files)  # noqa: SLF001
    flags.update(run_policy._resolve_cli_change_flags(tmp_path, changed_files))  # noqa: SLF001
    steps = run_policy._policy_steps(  # noqa: SLF001
        True,
        None,
        None,
        tmp_path,
        changed_files,
        changed_files,
        True,
        True,
        True,
        flags,
        'local',
        None,
        None,
        None,
    )
    by_label = {step['label']: step for step in steps}
    guidance_step = by_label['Check doc path guidance']

    assert flags['markdown'] is True
    assert (
        run_policy._should_run_step(  # noqa: SLF001
            guidance_step,
            changed_only=True,
            flags=flags,
            changed_files=changed_files,
            policy_mode='local',
        )
        is True
    )


def test_policy_steps_do_not_include_retired_ty_baseline_steps(tmp_path):
    changed_files = ['scripts/run/run_policy.py']
    flags = run_policy._build_change_flags(changed_files)  # noqa: SLF001
    flags.update(run_policy._resolve_cli_change_flags(tmp_path, changed_files))  # noqa: SLF001
    steps = run_policy._policy_steps(  # noqa: SLF001
        True,
        None,
        None,
        tmp_path,
        changed_files,
        changed_files,
        True,
        True,
        True,
        flags,
        'local',
        None,
        None,
        None,
    )
    by_label = {step['label']: step for step in steps}
    assert 'Check ty baseline policy' not in by_label
    assert 'Generate ty baseline report' not in by_label
    assert 'Generate ty baseline debt wave plan' not in by_label


def test_policy_steps_include_work_tracking_and_summary_contract_checks(tmp_path):
    changed_files = ['scripts/run/run_policy.py']
    flags = run_policy._build_change_flags(changed_files)  # noqa: SLF001
    flags.update(run_policy._resolve_cli_change_flags(tmp_path, changed_files))  # noqa: SLF001
    steps = run_policy._policy_steps(  # noqa: SLF001
        True,
        None,
        None,
        tmp_path,
        changed_files,
        changed_files,
        True,
        True,
        True,
        flags,
        'local',
        None,
        None,
        None,
    )
    by_label = {step['label']: step for step in steps}
    section_step = by_label['Check section governance']
    lock_step = by_label['Check work-tracking control-plane lock']
    assert section_step['command'] == [
        run_policy.sys.executable,
        '-m',
        'scripts.checks.check_section_governance',
        '--check',
        '--atlas-out',
        'var/reports/compliance/section-governance.json',
        '--changed-only',
    ]
    assert lock_step['command'] == [
        run_policy.sys.executable,
        'scripts/checks/check_work_tracking_control_plane_lock.py',
    ]
    summary_step = by_label['Check agentic workflow summary contract']
    assert summary_step['command'] == [
        run_policy.sys.executable,
        'scripts/checks/check_agentic_workflow_summary_contract.py',
    ]
    handoff_generate_step = by_label['Generate handoff recovery contract']
    assert handoff_generate_step['command'] == [
        run_policy.sys.executable,
        '-m',
        'scripts.maintenance.generate_handoff_recovery_contract',
    ]
    assert handoff_generate_step['requires'] == ['handoff', 'scripts']
    handoff_check_step = by_label['Check handoff recovery contract']
    assert handoff_check_step['command'] == [
        run_policy.sys.executable,
        'scripts/checks/check_handoff_recovery_contract.py',
    ]
    assert handoff_check_step['requires'] == ['handoff', 'scripts']
    backup_step = by_label['Check tracked backup/residual artifacts']
    assert backup_step['command'] == [
        run_policy.sys.executable,
        'scripts/checks/check_no_backup_artifacts.py',
    ]
    openspec_artifact_step = by_label['Check OpenSpec artifact path contract']
    assert openspec_artifact_step['command'] == [
        run_policy.sys.executable,
        'scripts/checks/check_openspec_artifact_paths.py',
    ]
    openspec_taxonomy_step = by_label['Check OpenSpec taxonomy overview']
    assert openspec_taxonomy_step['command'] == [
        run_policy.sys.executable,
        'scripts/checks/check_openspec_taxonomy_overview.py',
    ]
    openspec_routing_step = by_label['Generate OpenSpec routing signals']
    assert openspec_routing_step['command'] == [
        run_policy.sys.executable,
        '-m',
        'scripts.maintenance.generate_openspec_routing_signals',
    ]
    agent_backend_step = by_label['Check agent backend contract']
    assert agent_backend_step['command'] == [
        run_policy.sys.executable,
        'scripts/checks/check_agent_backend_contract.py',
    ]
    openspec_archive_step = by_label['Check OpenSpec archive layout']
    assert openspec_archive_step['command'] == [
        run_policy.sys.executable,
        '-m',
        'scripts.maintenance.normalize_openspec_archive_layout',
        '--check',
    ]


def test_policy_steps_enable_non_semantic_naming_gate(tmp_path):
    changed_files = ['scripts/run/run_policy.py']
    flags = run_policy._build_change_flags(changed_files)  # noqa: SLF001
    flags.update(run_policy._resolve_cli_change_flags(tmp_path, changed_files))  # noqa: SLF001
    steps = run_policy._policy_steps(  # noqa: SLF001
        True,
        'origin/main',
        'HEAD',
        tmp_path,
        changed_files,
        changed_files,
        True,
        True,
        True,
        flags,
        'local',
        None,
        None,
        None,
        False,
        False,
        False,
        False,
        False,
        False,
        False,
        False,
        True,
    )
    by_label = {step['label']: step for step in steps}
    non_semantic_step = by_label['Check non-semantic naming']
    identifier_review_step = by_label['Check semantic identifier review']
    doc_redirect_mapping_step = by_label['Check doc redirect mapping duplication']
    package_metadata_step = by_label['Check package metadata policy tables']
    script_literals_step = by_label['Check script literals']
    tool_stack_step = by_label['Check tool-stack drift']
    cross_platform_step = by_label['Check cross-platform compatibility']
    assert non_semantic_step['command'] == [
        run_policy.sys.executable,
        '-m',
        'scripts.checks.check_non_semantic_naming',
        '--changed-only',
        '--base',
        'origin/main',
        '--head',
        'HEAD',
    ]
    assert identifier_review_step['command'] == [
        run_policy.sys.executable,
        '-m',
        'scripts.checks.check_semantic_identifier_review',
        '--changed-only',
        '--base',
        'origin/main',
        '--head',
        'HEAD',
    ]
    assert doc_redirect_mapping_step['command'] == [
        run_policy.sys.executable,
        '-m',
        'scripts.checks.check_doc_redirect_mapping_duplication',
        '--changed-only',
        '--base',
        'origin/main',
        '--head',
        'HEAD',
    ]
    assert package_metadata_step['command'] == [
        run_policy.sys.executable,
        'scripts/sync/sync_package_metadata_policy.py',
        '--check',
        '--changed-only',
        '--base',
        'origin/main',
        '--head',
        'HEAD',
        'scripts/run/run_policy.py',
    ]
    assert script_literals_step['command'] == [
        run_policy.sys.executable,
        'scripts/checks/check_script_literals.py',
        '--changed-only',
        '--base',
        'origin/main',
        '--head',
        'HEAD',
        'scripts/run/run_policy.py',
    ]
    assert tool_stack_step['command'] == [
        run_policy.sys.executable,
        'scripts/checks/check_tool_stack_drift.py',
        '--changed-only',
        '--base',
        'origin/main',
        '--head',
        'HEAD',
        'scripts/run/run_policy.py',
    ]
    assert cross_platform_step['command'] == [
        run_policy.sys.executable,
        'scripts/checks/check_cross_platform_compat.py',
        '--report-path',
        'var/reports/compliance/cross-platform-compat.json',
        '--changed-only',
        '--base',
        'origin/main',
        '--head',
        'HEAD',
        'scripts/run/run_policy.py',
    ]
    assert non_semantic_step['requires'] == ['text']
    assert doc_redirect_mapping_step['requires'] == ['text']


def test_policy_steps_enable_active_scope_legacy_terms_gate(tmp_path):
    changed_files = ['scripts/run/run_policy.py']
    flags = run_policy._build_change_flags(changed_files)  # noqa: SLF001
    flags.update(run_policy._resolve_cli_change_flags(tmp_path, changed_files))  # noqa: SLF001
    steps = run_policy._policy_steps(  # noqa: SLF001
        True,
        None,
        None,
        tmp_path,
        changed_files,
        changed_files,
        True,
        True,
        True,
        flags,
        'local',
        None,
        None,
        None,
        False,
        False,
        False,
        False,
        False,
        False,
        True,
    )
    by_label = {step['label']: step for step in steps}
    legacy_terms_step = by_label['Check active-scope legacy terms']
    assert legacy_terms_step['command'] == [
        run_policy.sys.executable,
        '-m',
        'scripts.checks.check_active_legacy_terms',
    ]


def test_policy_steps_enable_planning_archive_candidate_queue_dry_run_gate(tmp_path):
    changed_files = ['scripts/run/run_policy.py']
    flags = run_policy._build_change_flags(changed_files)  # noqa: SLF001
    flags.update(run_policy._resolve_cli_change_flags(tmp_path, changed_files))  # noqa: SLF001
    steps = run_policy._policy_steps(  # noqa: SLF001
        True,
        None,
        None,
        tmp_path,
        changed_files,
        changed_files,
        True,
        True,
        True,
        flags,
        'local',
        None,
        None,
        None,
        False,
        False,
        False,
        False,
        False,
        False,
        False,
        True,
    )
    by_label = {step['label']: step for step in steps}
    dry_run_step = by_label['Run planning/02 archive queue dry-run']
    assert dry_run_step['command'] == [
        run_policy.sys.executable,
        '-m',
        'scripts.run.run_planning_archive_candidate_queue_dry_run',
        '--no-run-gates',
        '--report-json',
        'var/artifacts/docs/planning_archive_candidate_queue_dry_run.policy.json',
    ]


def test_resolve_active_scope_legacy_terms_enabled_defaults_true_for_scheduled(monkeypatch):
    captured = {}

    def _fake_get_env_bool(name, default=False):  # noqa: ANN001
        captured['name'] = name
        captured['default'] = default
        return bool(default)

    monkeypatch.setattr(run_policy, 'get_env_bool', _fake_get_env_bool)
    assert run_policy._resolve_active_scope_legacy_terms_enabled('scheduled') is True  # noqa: SLF001
    assert captured['name'] == run_policy._POLICY_ACTIVE_SCOPE_LEGACY_TERMS_ENV  # noqa: SLF001
    assert captured['default'] is True


def test_resolve_active_scope_legacy_terms_enabled_defaults_false_for_local(monkeypatch):
    captured = {}

    def _fake_get_env_bool(name, default=False):  # noqa: ANN001
        captured['name'] = name
        captured['default'] = default
        return bool(default)

    monkeypatch.setattr(run_policy, 'get_env_bool', _fake_get_env_bool)
    assert run_policy._resolve_active_scope_legacy_terms_enabled('local') is False  # noqa: SLF001
    assert captured['name'] == run_policy._POLICY_ACTIVE_SCOPE_LEGACY_TERMS_ENV  # noqa: SLF001
    assert captured['default'] is False


def test_resolve_non_semantic_naming_enabled_defaults_true(monkeypatch):
    captured = {}

    def _fake_get_env_bool(name, default=False):  # noqa: ANN001
        captured['name'] = name
        captured['default'] = default
        return bool(default)

    monkeypatch.setattr(run_policy, 'get_env_bool', _fake_get_env_bool)
    assert run_policy._resolve_non_semantic_naming_enabled('local') is True  # noqa: SLF001
    assert captured['name'] == run_policy._POLICY_NON_SEMANTIC_NAMING_ENV  # noqa: SLF001
    assert captured['default'] is True


def test_module_defaults_can_load_profile_override(monkeypatch, tmp_path):
    profile_path = tmp_path / 'run_policy.toml'
    profile_path.write_text(
        '\n'.join(
            [
                '[defaults]',
                'verbose_output = true',
                'evidence_dir = "var/evidence/policy"',
                'evidence_tag = "policy"',
                'list_gates = true',
                'list_json = true',
                'list_verbose = true',
                'policy_mode = "scheduled"',
                'fast = true',
                'changed_only = true',
                'base = "origin/main"',
                'head = "HEAD"',
                'docs_changed_only = "true"',
                'mypy_changed_only = "false"',
                'cli_changed_only = "true"',
                'mermaid_jobs = "4"',
                'mermaid_cache = "false"',
                'mermaid_config = ".config/lint/mermaid.json"',
            ]
        )
        + '\n',
        encoding='utf-8',
    )
    monkeypatch.setenv('DI_EFFECT_RUN_POLICY_PROFILE_PATH', str(profile_path))
    reloaded = importlib.reload(run_policy)
    try:
        assert reloaded._DEFAULTS.verbose_output is True  # noqa: SLF001
        assert reloaded._DEFAULTS.evidence_dir == 'var/evidence/policy'  # noqa: SLF001
        assert reloaded._DEFAULTS.evidence_tag == 'policy'  # noqa: SLF001
        assert reloaded._DEFAULTS.list_gates is True  # noqa: SLF001
        assert reloaded._DEFAULTS.list_json is True  # noqa: SLF001
        assert reloaded._DEFAULTS.list_verbose is True  # noqa: SLF001
        assert reloaded._DEFAULTS.policy_mode == 'scheduled'  # noqa: SLF001
        assert reloaded._DEFAULTS.fast is True  # noqa: SLF001
        assert reloaded._DEFAULTS.changed_only is True  # noqa: SLF001
        assert reloaded._DEFAULTS.base == 'origin/main'  # noqa: SLF001
        assert reloaded._DEFAULTS.head == 'HEAD'  # noqa: SLF001
        assert reloaded._DEFAULTS.docs_changed_only is True  # noqa: SLF001
        assert reloaded._DEFAULTS.mypy_changed_only is False  # noqa: SLF001
        assert reloaded._DEFAULTS.cli_changed_only is True  # noqa: SLF001
        assert reloaded._DEFAULTS.mermaid_jobs == 4  # noqa: SLF001
        assert reloaded._DEFAULTS.mermaid_cache is False  # noqa: SLF001
        assert reloaded._DEFAULTS.mermaid_config == '.config/lint/mermaid.json'  # noqa: SLF001
    finally:
        monkeypatch.delenv('DI_EFFECT_RUN_POLICY_PROFILE_PATH', raising=False)
        importlib.reload(reloaded)
