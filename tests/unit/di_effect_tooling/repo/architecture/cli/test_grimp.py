"""Tests for the grimp CLI runtime."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.architecture.cli.grimp as module
from tests._namespace import TestNamespace
from tests.unit.di_effect_tooling.support.command_kernel import assert_main_delegates_to_run_app
from tests.unit.di_effect_tooling.support.reporting import capture_emit_lines

# ============================================================================
# Tests
# ============================================================================


def test_run_emits_paths_and_counts(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        'build_import_graph_artifacts',
        lambda **kwargs: {
            'payload': {'module_count': 3, 'import_count': 2},
            'output': tmp_path / 'var' / 'artifacts' / 'diagrams' / 'grimp' / 'import-graph.json',
            'mermaid': tmp_path / 'var' / 'artifacts' / 'diagrams' / 'grimp' / 'graph.mmd',
            'graphviz': tmp_path / 'var' / 'artifacts' / 'diagrams' / 'grimp' / 'graph.dot',
        },
    )
    messages = capture_emit_lines(monkeypatch, module)

    exit_code = module.run(
        TestNamespace(
            packages=['di_effect_core'],
            output='graph.json',
            include_external=False,
            include_type_checking=False,
            cache=True,
            cache_dir='var/cache/grimp',
            mermaid='graph.mmd',
            graphviz='graph.dot',
        )
    )

    assert exit_code == 0
    assert messages == [
        'Mermaid: var/artifacts/diagrams/grimp/graph.mmd',
        'GraphViz: var/artifacts/diagrams/grimp/graph.dot',
        'Modules: 3',
        'Imports: 2',
        'Output: var/artifacts/diagrams/grimp/import-graph.json',
    ]


def test_main_delegates_to_run_app(monkeypatch: pytest.MonkeyPatch) -> None:
    assert_main_delegates_to_run_app(monkeypatch, module)
