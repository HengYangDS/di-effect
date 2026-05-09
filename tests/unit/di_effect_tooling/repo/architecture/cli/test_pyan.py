"""Tests for the pyan CLI runtime."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.architecture.cli.pyan as module
from tests._namespace import TestNamespace
from tests.unit.di_effect_tooling.support.command_kernel import assert_main_delegates_to_run_app
from tests.unit.di_effect_tooling.support.reporting import capture_emit_lines

# ============================================================================
# Tests
# ============================================================================


def test_run_emits_output_path(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        'build_call_graph_artifact',
        lambda **kwargs: {
            'output': tmp_path / 'var' / 'artifacts' / 'diagrams' / 'pyan' / 'call-graph.dot',
            'file_count': 2,
        },
    )
    messages = capture_emit_lines(monkeypatch, module)

    exit_code = module.run(
        TestNamespace(
            targets=[tmp_path / 'packages' / 'di-effect-core' / 'src'],
            output='var/artifacts/diagrams/pyan/call-graph.dot',
            output_format='dot',
            uses=True,
            defines=False,
            grouped=True,
            colored=True,
            annotated=True,
            exclude=None,
        )
    )

    assert exit_code == 0
    assert messages == ['Output: var/artifacts/diagrams/pyan/call-graph.dot']


def test_main_delegates_to_run_app(monkeypatch: pytest.MonkeyPatch) -> None:
    assert_main_delegates_to_run_app(monkeypatch, module)
