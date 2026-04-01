"""Tests for di_effect_tooling.repo.python_ast_scan."""

# ============================================================================
# Imports
# ============================================================================

import ast

from di_effect_tooling.repo.python_ast_scan import has_future_annotations_import
from di_effect_tooling.repo.python_ast_scan import iter_annotation_nodes
from di_effect_tooling.repo.python_ast_scan import iter_import_targets
from di_effect_tooling.repo.python_ast_scan import iter_inline_python_commands
from di_effect_tooling.repo.python_ast_scan import iter_top_level_symbol_definitions
from di_effect_tooling.repo.python_ast_scan import iter_typevar_definitions

# ============================================================================
# Tests
# ============================================================================


class Str(ast.AST):
    _fields = ('s',)

    def __init__(self, value: str) -> None:
        self.s = value


def _legacy_str_node(value: str) -> ast.AST:
    return Str(value)


def test_iter_import_targets_includes_import_and_from_import():
    tree = ast.parse(
        '\n'.join(
            [
                'import os',
                'import di_effect_core.injector.plan_ops as plan_ops',
                'from di_effect_core.injector import services',
                'from .local import value',
            ]
        )
    )
    targets = list(iter_import_targets(tree))
    modules = [target.module for target in targets]
    assert 'os' in modules
    assert 'di_effect_core.injector.plan_ops' in modules
    assert 'di_effect_core.injector' in modules
    assert all(not module.startswith('.') for module in modules)


def test_iter_import_targets_can_include_private_from_aliases():
    tree = ast.parse(
        '\n'.join(
            [
                'from package.module import _private_symbol',
                'from package.module import public_symbol',
            ]
        )
    )
    targets = list(iter_import_targets(tree, include_private_from_aliases=True))
    modules = [target.module for target in targets]
    assert 'package.module' in modules
    assert 'package.module._private_symbol' in modules
    assert 'package.module.public_symbol' not in modules


def test_iter_top_level_symbol_definitions_reports_kinds():
    tree = ast.parse(
        '\n'.join(
            [
                'class Result: pass',
                'def Injector(): pass',
                'async def AsyncInjector(): pass',
                'Computation = 1',
                'Effect, Value = (2, 3)',
                'ThreadSafeInjector: int = 4',
                'def outer():',
                '    Result = 7',
            ]
        )
    )
    definitions = list(iter_top_level_symbol_definitions(tree))
    by_name = {item.name: item.kind for item in definitions}
    assert by_name['Result'] == 'class'
    assert by_name['Injector'] == 'function'
    assert by_name['AsyncInjector'] == 'async_function'
    assert by_name['Computation'] == 'assignment'
    assert by_name['Effect'] == 'assignment'
    assert by_name['ThreadSafeInjector'] == 'assignment'
    assert 'outer' in by_name


def test_iter_typevar_definitions_collects_assign_and_annassign():
    tree = ast.parse(
        '\n'.join(
            [
                'from typing import TypeVar',
                "T = TypeVar('T')",
                "U: object = TypeVar('U')",
                "Alias = Value = TypeVar('Alias')",
                'def f() -> None:',
                "    Local = TypeVar('Local')",
            ]
        )
    )
    names = [item.name for item in iter_typevar_definitions(tree)]
    assert 'T' in names
    assert 'U' in names
    assert 'Alias' in names
    assert 'Value' in names
    assert 'Local' in names


def test_iter_annotation_nodes_yields_function_and_assignment_annotations():
    tree = ast.parse(
        '\n'.join(
            [
                'from typing import Optional',
                'x: int = 1',
                'def f(a: str, *args: int, **kwargs: bool) -> Optional[int]:',
                '    return 1',
            ]
        )
    )
    annotations = list(iter_annotation_nodes(tree))
    assert len(annotations) >= 5
    assert any(isinstance(node, ast.Name) and node.id == 'int' for node in annotations)
    assert any(isinstance(node, ast.Name) and node.id == 'str' for node in annotations)


def test_has_future_annotations_import_detects_import():
    tree = ast.parse(
        '\n'.join(
            [
                'from __future__ import annotations',
                'x: int = 1',
            ]
        )
    )
    assert has_future_annotations_import(tree)


def test_iter_inline_python_commands_supports_ast_str_literals():
    tree = ast.Module(
        body=[
            ast.Assign(
                targets=[ast.Name(id='script', ctx=ast.Store())],
                value=ast.Call(
                    func=ast.Attribute(
                        value=_legacy_str_node('\n'),
                        attr='join',
                        ctx=ast.Load(),
                    ),
                    args=[
                        ast.List(
                            elts=[
                                _legacy_str_node('import importlib.metadata as metadata'),
                                _legacy_str_node('print(metadata.version("pip"))'),
                            ],
                            ctx=ast.Load(),
                        )
                    ],
                    keywords=[],
                ),
            ),
            ast.Expr(
                value=ast.Call(
                    func=ast.Name(id='run', ctx=ast.Load()),
                    args=[
                        ast.List(
                            elts=[
                                _legacy_str_node('python'),
                                _legacy_str_node('-c'),
                                ast.Name(id='script', ctx=ast.Load()),
                            ],
                            ctx=ast.Load(),
                        )
                    ],
                    keywords=[],
                )
            ),
        ],
        type_ignores=[],
    )
    tree = ast.fix_missing_locations(tree)

    commands = list(iter_inline_python_commands(tree))

    assert len(commands) == 1
    assert commands[0].script_text == '\n'.join(
        [
            'import importlib.metadata as metadata',
            'print(metadata.version("pip"))',
        ]
    )
