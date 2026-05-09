"""Tests for the generic examples workflow control."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.workflow.execution.examples as module
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_required_command_plane_tool_command,
)
from tests._factories import default_args
from tests._namespace import TestNamespace
from tests.unit.di_effect_tooling.support.evidence import capture_evidence_session

# ============================================================================
# Test Data
# ============================================================================

_EXAMPLES_ARG_DEFAULTS = {
    'verbose_output': False,
    'evidence_dir': None,
    'evidence_tag': None,
    'example': (),
}

# ============================================================================
# Tests
# ============================================================================


def test_run_examples_executes_default_steps_and_finalizes(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    evidence_dir = tmp_path / 'evidence'
    evidence_dir.mkdir(parents=True, exist_ok=True)
    fake_evidence, messages = capture_evidence_session(evidence_dir)
    finalize_calls = []
    assumption_calls = []

    monkeypatch.setattr(module, 'validate_evidence_options', lambda *args, **kwargs: None)
    monkeypatch.setattr(module, 'apply_pythonpath', lambda *, root: {'PYTHONPATH': 'repo-path'})
    monkeypatch.setattr(
        module, 'EvidenceSession', TestNamespace(from_args=lambda **kwargs: fake_evidence)
    )
    monkeypatch.setattr(
        module,
        '_example_steps',
        lambda root, *, selected_examples=(): [
            {'label': 'Running alpha', 'command': ['python', 'alpha.py']}
        ],
    )
    monkeypatch.setattr(
        module, 'record_assumption', lambda *args, **kwargs: assumption_calls.append(kwargs)
    )
    monkeypatch.setattr(module, 'run_labeled_steps_serial', lambda steps, **kwargs: 0)
    monkeypatch.setattr(
        module,
        'finalize_evidence_run',
        lambda *args, **kwargs: finalize_calls.append(kwargs),
    )

    code = module.run_examples(
        default_args(_EXAMPLES_ARG_DEFAULTS, verbose_output=True, evidence_dir=str(evidence_dir)),
        root=tmp_path,
    )

    assert code == 0
    assert assumption_calls
    assert messages == ['PYTHONPATH=repo-path', 'Examples completed successfully.']
    assert finalize_calls[0]['exit_code'] == 0


def test_run_examples_finalizes_failure_when_example_is_missing(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    evidence_dir = tmp_path / 'evidence'
    evidence_dir.mkdir(parents=True, exist_ok=True)
    fake_evidence, messages = capture_evidence_session(evidence_dir)
    finalize_calls = []

    monkeypatch.setattr(module, 'validate_evidence_options', lambda *args, **kwargs: None)
    monkeypatch.setattr(module, 'apply_pythonpath', lambda *, root: {'PYTHONPATH': 'repo-path'})
    monkeypatch.setattr(
        module, 'EvidenceSession', TestNamespace(from_args=lambda **kwargs: fake_evidence)
    )
    monkeypatch.setattr(
        module,
        'finalize_evidence_run',
        lambda *args, **kwargs: finalize_calls.append(kwargs),
    )

    code = module.run_examples(
        default_args(_EXAMPLES_ARG_DEFAULTS, evidence_dir=str(evidence_dir)),
        root=tmp_path,
    )

    expected = tmp_path / 'examples' / 'foundations' / 'dependency_injection' / 'injector_basics.py'
    assert code == 1
    assert messages == [f'ERROR: Example not found: {expected}']
    assert finalize_calls[0]['exit_code'] == 1


def test_example_steps_keep_example_files_path_based_and_wrapper_module_canonical(
    tmp_path: Path,
) -> None:
    for relative_path in (
        'examples/foundations/dependency_injection/injector_basics.py',
        'examples/foundations/dependency_injection/injector_async.py',
        'examples/orchestration/web_flask.py',
        'examples/dsl_and_pipelines/pipeline_hello_world.py',
        'examples/data_ingestion/connectors/dataframe.py',
        'examples/data_ingestion/connectors/rdbms.py',
    ):
        path = tmp_path / relative_path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('print("ok")\n', encoding='utf-8')

    steps = module._example_steps(tmp_path)  # noqa: SLF001

    assert steps[0]['command'][:2] == [
        module.sys.executable,
        str(tmp_path / 'examples/foundations/dependency_injection/injector_basics.py'),
    ]
    assert steps[-1]['command'] == build_required_command_plane_tool_command(
        'repo.workflow.wsgi-service',
        '--smoke-test',
        '--port',
        '0',
        python_executable=module.sys.executable,
    )


def test_example_steps_support_focused_module_selection(tmp_path: Path) -> None:
    path = tmp_path / 'examples' / 'foundations' / 'results' / 'result_basics.py'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('print("ok")\n', encoding='utf-8')

    steps = module._example_steps(  # noqa: SLF001
        tmp_path,
        selected_examples=('examples.foundations.results.result_basics',),
    )

    assert steps == [
        {
            'label': f'Running {path}',
            'command': [module.sys.executable, str(path)],
        }
    ]
