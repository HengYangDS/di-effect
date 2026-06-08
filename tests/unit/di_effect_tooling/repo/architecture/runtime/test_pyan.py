"""Tests for the pyan architecture runtime."""

# ============================================================================
# Imports
# ============================================================================

import logging
from pathlib import Path
from typing import TYPE_CHECKING
from typing import cast

import pytest
from attrs import frozen

import di_effect_tooling.repo.architecture.runtime.pyan as module
from di_effect_stdlib.io.text import read_text
from tests._namespace import TestNamespace

if TYPE_CHECKING:
    from collections.abc import MutableMapping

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


def test_inner_scope_patch_preserves_pyan260_inner_namespace() -> None:
    exits = []

    class Node:
        def __init__(self, name: str) -> None:
            self.name = name

        def get_name(self) -> str:
            return self.name

    class Analyzer:
        def __init__(self) -> None:
            self.name_stack = ['pkg']
            self.scopes = {'pkg.<listcomp>': _Scope(type='function', defs={})}
            self.scope_stack = []
            self.context_stack = []

        def get_node_of_current_namespace(self) -> Node:
            return Node('.'.join(self.name_stack))

    class ExecuteInInnerScope:
        def __init__(self, analyzer: Analyzer, scopename: str) -> None:
            self.analyzer = analyzer
            self.scopename = scopename

        def __enter__(self) -> object:
            raise AssertionError('patched __enter__ should replace this method')

        def __exit__(self, _errtype: object, _errvalue: object, _traceback: object) -> bool:
            exits.append(self.inner_ns)
            return False

    pyan_module = TestNamespace(anutils=TestNamespace(ExecuteInInnerScope=ExecuteInInnerScope))

    module._patch_pyan_inner_scopes(cast('module._PyanModule', pyan_module))

    analyzer = Analyzer()
    context = ExecuteInInnerScope(analyzer, '<listcomp>')

    assert context.__enter__() is context
    assert context.inner_ns == 'pkg.<listcomp>'
    assert analyzer.context_stack == ['<listcomp>']
    assert len(analyzer.scope_stack) == 1
    assert context.__exit__(None, None, None) is False
    assert exits == ['pkg.<listcomp>']


def test_inner_scope_patch_exposes_fallback_namespace_when_scope_is_skipped() -> None:
    exits = []

    class Node:
        def __init__(self, name: str) -> None:
            self.name = name

        def get_name(self) -> str:
            return self.name

    class Analyzer:
        def __init__(self) -> None:
            self.name_stack = ['pkg']
            self.scopes = {'pkg': _Scope(type='module', defs={})}
            self.scope_stack = []
            self.context_stack = []

        def get_node_of_current_namespace(self) -> Node:
            return Node('.'.join(self.name_stack))

    class ExecuteInInnerScope:
        def __init__(self, analyzer: Analyzer, scopename: str) -> None:
            self.analyzer = analyzer
            self.scopename = scopename

        def __enter__(self) -> object:
            raise AssertionError('patched __enter__ should replace this method')

        def __exit__(self, _errtype: object, _errvalue: object, _traceback: object) -> bool:
            exits.append('original exit called')
            return False

    pyan_module = TestNamespace(anutils=TestNamespace(ExecuteInInnerScope=ExecuteInInnerScope))

    module._patch_pyan_inner_scopes(cast('module._PyanModule', pyan_module))

    analyzer = Analyzer()
    context = ExecuteInInnerScope(analyzer, '<listcomp>')

    assert context.__enter__() is context
    assert context.inner_ns == 'pkg'
    assert context.inner_scope_node.get_name() == 'pkg'
    assert context._skip_inner_scope is True
    assert analyzer.name_stack == ['pkg']
    assert analyzer.scope_stack == []
    assert analyzer.context_stack == []
    assert context.__exit__(None, None, None) is False
    assert exits == []


def test_pep695_type_parameter_scopes_project_to_pyan_function_names() -> None:
    class_scope = _Scope(type='class', defs={'from_callable': None})
    function_scope = _Scope(type='function', defs={'fn': None})
    nested_function_scope = _Scope(type='function', defs={'value': None})
    unrelated_nested_scope = _Scope(type='class', defs={'method': None})
    scopes: MutableMapping[str, module._PyanScope] = cast(
        'MutableMapping[str, module._PyanScope]',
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
