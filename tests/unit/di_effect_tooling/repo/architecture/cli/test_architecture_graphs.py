"""Tests for the architecture graph workflow CLI runtime."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.architecture.cli.architecture_graphs as module
from di_effect_stdlib.io.text import read_text
from tests._json import load_json_mapping_file
from tests._namespace import TestNamespace
from tests.unit.di_effect_tooling.support.command_kernel import assert_main_delegates_to_run_app
from tests.unit.di_effect_tooling.support.reporting import capture_emit_lines

# ============================================================================
# Private Helpers
# ============================================================================


def _args(tmp_path: Path, **overrides: object) -> TestNamespace:
    values = {
        'package': 'di_effect_core',
        'source': tmp_path / 'packages' / 'di-effect-core' / 'src',
        'likec4_dir': tmp_path / 'tools' / 'likec4' / 'models',
        'likec4_outdir': tmp_path / 'var' / 'artifacts' / 'diagrams' / 'likec4',
        'summary': tmp_path / 'var' / 'reports' / 'architecture' / 'graph-summary.json',
        'continue_on_error': False,
        'changed_only': False,
        'base': 'origin/dev',
        'head': 'HEAD',
        'skip_likec4': True,
        'skip_import_linter': True,
        'skip_grimp': True,
        'skip_pydeps': True,
        'skip_pyan': True,
        'skip_pyreverse': True,
    }
    values.update(overrides)
    return TestNamespace(**values)


# ============================================================================
# Tests
# ============================================================================


def test_run_changed_only_skip_writes_summary_and_marker(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    reason = 'No relevant architecture changes detected; skipping graph generation.'

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        'DEFAULT_SKIP_MARKER',
        tmp_path / 'var' / 'artifacts' / 'diagrams' / 'skip.txt',
    )
    monkeypatch.setattr(module, '_should_skip_changed_only', lambda root, args: True)
    messages = capture_emit_lines(monkeypatch, module)

    exit_code = module.run(_args(tmp_path, changed_only=True))

    summary_path = tmp_path / 'var' / 'reports' / 'architecture' / 'graph-summary.json'
    payload = load_json_mapping_file(summary_path)

    assert exit_code == 0
    assert payload['status'] == 'skipped'
    assert payload['reason'] == reason
    assert payload['steps'] == [{'name': 'change_detection', 'status': 'skipped'}]
    assert read_text(tmp_path / 'var' / 'artifacts' / 'diagrams' / 'skip.txt') == reason + '\n'
    assert messages == [
        reason,
        'Skip marker: var/artifacts/diagrams/skip.txt',
        'Summary: var/reports/architecture/graph-summary.json',
    ]


def test_run_stops_after_first_failed_required_step(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    calls = []

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    messages = capture_emit_lines(monkeypatch, module)
    monkeypatch.setattr(
        module.import_linter,
        'run',
        lambda args: calls.append(('import_linter', args)) or 0,
    )
    monkeypatch.setattr(module.grimp, 'run', lambda args: calls.append(('grimp', args)) or 7)
    monkeypatch.setattr(module.pydeps, 'run', lambda args: calls.append(('pydeps', args)) or 0)

    exit_code = module.run(
        _args(
            tmp_path,
            skip_import_linter=False,
            skip_grimp=False,
            skip_pydeps=False,
        )
    )

    payload = load_json_mapping_file(
        tmp_path / 'var' / 'reports' / 'architecture' / 'graph-summary.json'
    )
    step_names = [str(step['name']) for step in payload['steps']]
    import_linter_step = payload['steps'][1]
    grimp_step = payload['steps'][-1]

    assert exit_code == 7
    assert [name for name, _ in calls] == ['import_linter', 'grimp']
    assert payload['status'] == 'failed'
    assert step_names == ['likec4', 'import_linter', 'grimp']
    assert import_linter_step['command'] == [
        'di-effect',
        'repo',
        'check',
        'quality',
        'import-linter',
    ]
    assert grimp_step['status'] == 'failed'
    assert grimp_step['exit_code'] == 7
    assert grimp_step['command'][:4] == [
        'di-effect',
        'repo',
        'architecture',
        'grimp',
    ]
    assert grimp_step['outputs'] == {
        'json': str(tmp_path / 'var' / 'artifacts' / 'diagrams' / 'grimp' / 'import-graph.json'),
        'mermaid': str(
            tmp_path / 'var' / 'artifacts' / 'diagrams' / 'grimp' / 'di_effect_core.mmd'
        ),
        'dot': str(tmp_path / 'var' / 'artifacts' / 'diagrams' / 'grimp' / 'di_effect_core.dot'),
    }
    assert messages[-1] == 'Summary: var/reports/architecture/graph-summary.json'


def test_run_records_canonical_pydeps_command(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    calls = []

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module.import_linter,
        'run',
        lambda args: calls.append(('import_linter', args)) or 0,
    )
    monkeypatch.setattr(module.grimp, 'run', lambda args: calls.append(('grimp', args)) or 0)
    monkeypatch.setattr(module.pydeps, 'run', lambda args: calls.append(('pydeps', args)) or 7)

    exit_code = module.run(
        _args(
            tmp_path,
            skip_import_linter=False,
            skip_grimp=False,
            skip_pydeps=False,
        )
    )

    payload = load_json_mapping_file(
        tmp_path / 'var' / 'reports' / 'architecture' / 'graph-summary.json'
    )
    pydeps_step = payload['steps'][-1]

    assert exit_code == 7
    assert [name for name, _ in calls] == ['import_linter', 'grimp', 'pydeps']
    assert payload['status'] == 'failed'
    assert pydeps_step['name'] == 'pydeps'
    assert pydeps_step['status'] == 'failed'
    assert pydeps_step['command'][:4] == [
        'di-effect',
        'repo',
        'architecture',
        'pydeps',
    ]
    assert pydeps_step['outputs'] == {
        'dot': str(tmp_path / 'var' / 'artifacts' / 'diagrams' / 'pydeps' / 'di_effect_core.dot')
    }


def test_run_records_canonical_pyan_command(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    calls = []

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module.import_linter,
        'run',
        lambda args: calls.append(('import_linter', args)) or 0,
    )
    monkeypatch.setattr(module.grimp, 'run', lambda args: calls.append(('grimp', args)) or 0)
    monkeypatch.setattr(module.pydeps, 'run', lambda args: calls.append(('pydeps', args)) or 0)
    monkeypatch.setattr(module.pyan, 'run', lambda args: calls.append(('pyan', args)) or 0)

    exit_code = module.run(
        _args(
            tmp_path,
            skip_import_linter=False,
            skip_grimp=False,
            skip_pydeps=False,
            skip_pyan=False,
            skip_pyreverse=True,
        )
    )

    payload = load_json_mapping_file(
        tmp_path / 'var' / 'reports' / 'architecture' / 'graph-summary.json'
    )
    pyan_args = calls[-1][1]
    pyan_step = payload['steps'][-2]

    assert exit_code == 0
    assert [name for name, _ in calls] == ['import_linter', 'grimp', 'pydeps', 'pyan']
    assert pyan_args.output_format == 'dot'
    assert pyan_step['name'] == 'pyan'
    assert pyan_step['status'] == 'ok'
    assert pyan_step['command'][:4] == [
        'di-effect',
        'repo',
        'architecture',
        'pyan',
    ]
    assert pyan_step['command'][-2:] == ['--format', 'dot']
    assert pyan_step['outputs'] == {
        'dot': str(
            tmp_path / 'var' / 'artifacts' / 'diagrams' / 'pyan' / 'di_effect_core-call-graph.dot'
        )
    }


def test_run_records_canonical_pyreverse_command(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    calls = []

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module.import_linter,
        'run',
        lambda args: calls.append(('import_linter', args)) or 0,
    )
    monkeypatch.setattr(module.grimp, 'run', lambda args: calls.append(('grimp', args)) or 0)
    monkeypatch.setattr(module.pydeps, 'run', lambda args: calls.append(('pydeps', args)) or 0)
    monkeypatch.setattr(module.pyan, 'run', lambda args: calls.append(('pyan', args)) or 0)
    monkeypatch.setattr(
        module.pyreverse,
        'run',
        lambda args: calls.append(('pyreverse', args)) or 0,
    )

    exit_code = module.run(
        _args(
            tmp_path,
            skip_import_linter=False,
            skip_grimp=False,
            skip_pydeps=False,
            skip_pyan=False,
            skip_pyreverse=False,
        )
    )

    payload = load_json_mapping_file(
        tmp_path / 'var' / 'reports' / 'architecture' / 'graph-summary.json'
    )
    pyreverse_args = calls[-1][1]
    pyreverse_step = payload['steps'][-1]

    assert exit_code == 0
    assert [name for name, _ in calls] == [
        'import_linter',
        'grimp',
        'pydeps',
        'pyan',
        'pyreverse',
    ]
    assert pyreverse_args.output_format == 'mmd'
    assert pyreverse_step['name'] == 'pyreverse'
    assert pyreverse_step['status'] == 'ok'
    assert pyreverse_step['command'][:4] == [
        'di-effect',
        'repo',
        'architecture',
        'pyreverse',
    ]
    assert pyreverse_step['command'][-2:] == ['--format', 'mmd']
    assert pyreverse_step['outputs'] == {
        'output': str(tmp_path / 'var' / 'artifacts' / 'diagrams' / 'pyreverse')
    }


def test_run_records_step_exception_summary(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    calls = []

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    messages = capture_emit_lines(monkeypatch, module)
    monkeypatch.setattr(
        module.import_linter,
        'run',
        lambda args: calls.append(('import_linter', args)) or 0,
    )
    monkeypatch.setattr(module.grimp, 'run', lambda args: calls.append(('grimp', args)) or 0)
    monkeypatch.setattr(module.pydeps, 'run', lambda args: calls.append(('pydeps', args)) or 0)

    def _raise_missing_output_format(args: object) -> int:
        calls.append(('pyan', args))
        raise KeyError('output_format')

    monkeypatch.setattr(module.pyan, 'run', _raise_missing_output_format)

    exit_code = module.run(
        _args(
            tmp_path,
            skip_import_linter=False,
            skip_grimp=False,
            skip_pydeps=False,
            skip_pyan=False,
        )
    )

    payload = load_json_mapping_file(
        tmp_path / 'var' / 'reports' / 'architecture' / 'graph-summary.json'
    )
    pyan_step = payload['steps'][-1]

    assert exit_code == 1
    assert [name for name, _ in calls] == ['import_linter', 'grimp', 'pydeps', 'pyan']
    assert payload['status'] == 'failed'
    assert pyan_step['name'] == 'pyan'
    assert pyan_step['status'] == 'failed'
    assert pyan_step['exit_code'] == 1
    assert pyan_step['error'] == 'output_format'
    assert messages[-2:] == [
        'pyan failed: output_format',
        'Summary: var/reports/architecture/graph-summary.json',
    ]


def test_main_delegates_to_run_app(monkeypatch: pytest.MonkeyPatch) -> None:
    assert_main_delegates_to_run_app(monkeypatch, module)
