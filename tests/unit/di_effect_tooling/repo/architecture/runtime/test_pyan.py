"""Tests for the pyan architecture runtime."""

# ============================================================================
# Imports
# ============================================================================

import logging
from collections.abc import MutableMapping
from pathlib import Path
from typing import cast

import pytest

import di_effect_tooling.repo.architecture.runtime.pyan as module
from di_effect_foundation.runtime.attrs import frozen
from di_effect_stdlib.io.text import read_text
from tests._namespace import TestNamespace

# ============================================================================
# Tests
# ============================================================================


@frozen
class _Scope:
    type: str
    defs: dict[str, object]


def test_build_call_graph_artifact_filters_sources_and_writes_output(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    source_dir = tmp_path / 'pkg'
    source_dir.mkdir()
    (source_dir / 'alpha.py').write_text('def alpha():\n    return 1\n', encoding='utf-8')
    (source_dir / 'skip.py').write_text('def skip():\n    return 1\n', encoding='utf-8')
    ignored_dir = tmp_path / '__pycache__'
    ignored_dir.mkdir()
    (ignored_dir / 'ignored.py').write_text('def ignored():\n    return 1\n', encoding='utf-8')

    captured = {}
    monkeypatch.setattr(module, 'DEFAULT_SKIP_PARTS', frozenset())
    monkeypatch.setattr(
        module,
        '_load_pyan',
        lambda: TestNamespace(
            create_callgraph=lambda **kwargs: captured.update(kwargs) or 'digraph G {}\n'
        ),
    )

    result = module.build_call_graph_artifact(
        targets=[tmp_path],
        output=tmp_path / 'var' / 'artifacts' / 'diagrams' / 'pyan' / 'call-graph.dot',
        output_format='dot',
        uses=True,
        defines=False,
        grouped=True,
        colored=True,
        annotated=True,
        exclude=['*/skip.py'],
    )

    assert result == {
        'output': tmp_path / 'var' / 'artifacts' / 'diagrams' / 'pyan' / 'call-graph.dot',
        'file_count': 1,
    }
    assert captured == {
        'filenames': [str(source_dir / 'alpha.py')],
        'format': 'dot',
        'draw_uses': True,
        'draw_defines': False,
        'colored': True,
        'grouped': True,
        'nested_groups': True,
        'annotated': True,
    }
    assert read_text(tmp_path / 'var' / 'artifacts' / 'diagrams' / 'pyan' / 'call-graph.dot') == (
        'digraph G {}\n'
    )


def test_build_call_graph_artifact_suppresses_pyan_info_logs(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    caplog: pytest.LogCaptureFixture,
) -> None:
    source_dir = tmp_path / 'pkg'
    source_dir.mkdir()
    (source_dir / 'alpha.py').write_text('def alpha():\n    return 1\n', encoding='utf-8')

    monkeypatch.setattr(module, 'DEFAULT_SKIP_PARTS', frozenset())

    def create_callgraph(**kwargs: object) -> str:
        logger = logging.getLogger('pyan.analyzer')
        logger.info('verbose pyan analysis line')
        logger.warning('important pyan warning')
        return 'digraph G {}\n'

    monkeypatch.setattr(
        module,
        '_load_pyan',
        lambda: TestNamespace(create_callgraph=create_callgraph),
    )

    caplog.set_level(logging.INFO)

    result = module.build_call_graph_artifact(
        targets=[tmp_path],
        output=tmp_path / 'var' / 'artifacts' / 'diagrams' / 'pyan' / 'call-graph.dot',
        output_format='dot',
        uses=True,
        defines=False,
        grouped=True,
        colored=True,
        annotated=True,
        exclude=[],
    )

    assert result == {
        'output': tmp_path / 'var' / 'artifacts' / 'diagrams' / 'pyan' / 'call-graph.dot',
        'file_count': 1,
    }
    assert 'verbose pyan analysis line' not in caplog.text
    assert 'important pyan warning' in caplog.text


def test_pep695_type_parameter_scopes_project_to_pyan_function_names() -> None:
    class_scope = _Scope(type='class', defs={'from_callable': None})
    function_scope = _Scope(type='function', defs={'fn': None})
    nested_function_scope = _Scope(type='function', defs={'value': None})
    unrelated_nested_scope = _Scope(type='class', defs={'method': None})
    scopes: MutableMapping[str, module._PyanScope] = cast(
        MutableMapping[str, module._PyanScope],
        {
            'pkg.IO': _Scope(type='type parameter', defs={'E': None, 'T': None}),
            'pkg.IO.IO': class_scope,
            'pkg.IO.IO.from_callable': function_scope,
            'pkg.IO.IO.from_callable.run': nested_function_scope,
            'pkg.Other': _Scope(type='class', defs={}),
            'pkg.Other.Other': unrelated_nested_scope,
        },
    )

    module._alias_pep695_type_parameter_scopes(scopes)

    assert scopes['pkg.IO'].defs == {'E': None, 'T': None, 'from_callable': None}
    assert scopes['pkg.IO.from_callable'].defs is function_scope.defs
    assert scopes['pkg.IO.from_callable.run'].defs is nested_function_scope.defs
    assert 'pkg.Other.method' not in scopes
    assert scopes['pkg.Other.Other'].defs is unrelated_nested_scope.defs
