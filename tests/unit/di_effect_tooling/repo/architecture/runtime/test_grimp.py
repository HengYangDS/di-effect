"""Tests for the grimp architecture runtime."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Set

import pytest

import di_effect_tooling.repo.architecture.runtime.grimp as module
from di_effect_stdlib.io.text import read_text
from tests._json import load_json_mapping_file
from tests._namespace import TestNamespace

# ============================================================================
# Private Helpers
# ============================================================================


class _Graph:
    modules = {'pkg.alpha', 'pkg.beta'}

    @staticmethod
    def find_modules_directly_imported_by(module_name: str) -> Set[str]:
        if module_name == 'pkg.alpha':
            return {'pkg.beta'}
        return set()

    @staticmethod
    def count_imports() -> int:
        return 1


# ============================================================================
# Tests
# ============================================================================


def test_build_import_graph_artifacts_writes_all_outputs(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setattr(
        module,
        '_load_grimp',
        lambda: TestNamespace(build_graph=lambda *args, **kwargs: _Graph()),
    )

    result = module.build_import_graph_artifacts(
        packages=['pkg'],
        output=tmp_path / 'graph.json',
        include_external=False,
        include_type_checking=False,
        cache=True,
        cache_dir=tmp_path / 'cache',
        mermaid=tmp_path / 'graph.mmd',
        graphviz=tmp_path / 'graph.dot',
    )

    payload = load_json_mapping_file(tmp_path / 'graph.json')

    assert payload == {
        'packages': ['pkg'],
        'module_count': 2,
        'import_count': 1,
        'include_external': False,
        'include_type_checking': False,
        'modules': ['pkg.alpha', 'pkg.beta'],
        'edges': [{'importer': 'pkg.alpha', 'imported': 'pkg.beta'}],
    }
    assert result['output'] == tmp_path / 'graph.json'
    assert read_text(tmp_path / 'graph.mmd') == (
        'flowchart LR\n    m1["pkg.alpha"]\n    m2["pkg.beta"]\n    m1 --> m2\n'
    )
    assert read_text(tmp_path / 'graph.dot') == (
        'digraph import_graph {\n'
        '  rankdir=LR;\n'
        '  node [shape=box];\n'
        '  "pkg.alpha";\n'
        '  "pkg.beta";\n'
        '  "pkg.alpha" -> "pkg.beta";\n'
        '}\n'
    )
