"""Tests for di_effect_tooling.repo.python_ast.taint."""

# ============================================================================
# Imports
# ============================================================================

import ast
from textwrap import dedent
from typing import Iterable
from typing import Set

from di_effect_tooling.repo.python_ast.taint.assignment import SingleScopeAssignmentTrackingVisitor
from di_effect_tooling.repo.python_ast.taint.dual_scope import DualScopeAssignmentTrackingVisitor
from di_effect_tooling.repo.python_ast.taint.loop import SingleScopeLoopAssignmentTrackingVisitor
from di_effect_tooling.repo.python_ast.taint.scopes import InheritedScopes
from di_effect_tooling.repo.python_ast.taint.targets import iter_target_names
from di_effect_tooling.repo.python_ast.taint.targets import iter_with_optional_target_names

# ============================================================================
# Private Helpers
# ============================================================================


class _AssignmentProbeVisitor(SingleScopeAssignmentTrackingVisitor[Set[str]]):
    """Track simple name taint through assignments and nested scopes."""

    def __init__(self) -> None:
        super().__init__(rel_path='sample.py', initial_scope=set(), copy_scope=set)

    def _mark_targets(self, targets: Iterable[ast.AST], value: ast.AST) -> None:
        if not isinstance(value, ast.Name):
            return
        if value.id != 'seed' and value.id not in self.current_scope:
            return
        for target in targets:
            self.current_scope.update(iter_target_names(target))

    def visit_Call(self, node: ast.Call) -> None:  # noqa: N802
        if (
            isinstance(node.func, ast.Name)
            and node.func.id == 'use'
            and node.args
            and isinstance(node.args[0], ast.Name)
            and node.args[0].id in self.current_scope
        ):
            self._record_issue(lineno=node.lineno, issue_label='tainted')
        self.generic_visit(node)


class _LoopProbeVisitor(SingleScopeLoopAssignmentTrackingVisitor[Set[str]]):
    """Track simple name taint through loop iterables."""

    def __init__(self) -> None:
        super().__init__(rel_path='sample.py', initial_scope=set(), copy_scope=set)

    def _mark_targets(self, targets: Iterable[ast.AST], value: ast.AST) -> None:
        if not isinstance(value, ast.Name):
            return
        if value.id != 'seed' and value.id not in self.current_scope:
            return
        for target in targets:
            self.current_scope.update(iter_target_names(target))

    def visit_Call(self, node: ast.Call) -> None:  # noqa: N802
        if (
            isinstance(node.func, ast.Name)
            and node.func.id == 'use'
            and node.args
            and isinstance(node.args[0], ast.Name)
            and node.args[0].id in self.current_scope
        ):
            self._record_issue(lineno=node.lineno, issue_label='tainted')
        self.generic_visit(node)


class _DualScopeProbeVisitor(DualScopeAssignmentTrackingVisitor[Set[str], Set[str]]):
    """Track one tainted value scope plus one handle-binding scope."""

    def __init__(self) -> None:
        super().__init__(
            rel_path='sample.py',
            primary_initial_scope=set(),
            primary_copy_scope=set,
            secondary_initial_scope=set(),
            secondary_copy_scope=set,
        )

    def _mark_targets(self, targets: Iterable[ast.AST], value: ast.AST) -> None:
        if isinstance(value, ast.Name):
            if value.id == 'seed' or value.id in self.current_primary_scope:
                for target in targets:
                    self.current_primary_scope.update(iter_target_names(target))
            if value.id == 'handle_seed' or value.id in self.current_secondary_scope:
                for target in targets:
                    self.current_secondary_scope.update(iter_target_names(target))

    def visit_With(self, node: ast.With) -> None:  # noqa: N802
        extra_handles = set(
            iter_with_optional_target_names(
                node,
                context_matcher=lambda ctx: isinstance(ctx, ast.Name) and ctx.id == 'manager',
            )
        )
        self._visit_with_pushed_scopes(
            node,
            secondary_mutate=lambda handles: handles.update(extra_handles),
        )

    def visit_Call(self, node: ast.Call) -> None:  # noqa: N802
        if (
            isinstance(node.func, ast.Name)
            and node.func.id == 'use_value'
            and node.args
            and isinstance(node.args[0], ast.Name)
            and node.args[0].id in self.current_primary_scope
        ):
            self._record_issue(lineno=node.lineno, issue_label='value')
        if (
            isinstance(node.func, ast.Name)
            and node.func.id == 'use_handle'
            and node.args
            and isinstance(node.args[0], ast.Name)
            and node.args[0].id in self.current_secondary_scope
        ):
            self._record_issue(lineno=node.lineno, issue_label='handle')
        self.generic_visit(node)


# ============================================================================
# Tests
# ============================================================================


def test_iter_target_names_collects_nested_tuple_and_list_targets() -> None:
    tree = ast.parse('a, [b, (c, d)] = payload\n')
    assign = tree.body[0]

    assert isinstance(assign, ast.Assign)
    assert list(iter_target_names(assign.targets[0])) == ['a', 'b', 'c', 'd']


def test_inherited_scopes_copy_parent_and_discard_child_mutations() -> None:
    scopes: InheritedScopes[Set[str]] = InheritedScopes({'root'}, copy_scope=set)

    scopes.push(mutate=lambda names: names.add('child'))
    scopes.current.add('leaf')

    assert scopes.current == {'root', 'child', 'leaf'}

    scopes.pop()

    assert scopes.current == {'root'}


def test_assignment_tracking_visitor_keeps_nested_bindings_local() -> None:
    visitor = _AssignmentProbeVisitor()
    visitor.visit(
        ast.parse(
            dedent(
                """
                value = seed
                def inner():
                    nested = value
                    use(nested)
                use(value)
                use(nested)
                """
            ).lstrip()
        )
    )

    assert visitor.issues == [
        'sample.py:4: tainted',
        'sample.py:5: tainted',
    ]


def test_loop_assignment_tracking_visitor_marks_targets_from_iterables() -> None:
    visitor = _LoopProbeVisitor()
    visitor.visit(
        ast.parse(
            dedent(
                """
                items = seed
                for item in items:
                    use(item)
                """
            ).lstrip()
        )
    )

    assert visitor.issues == ['sample.py:3: tainted']


def test_dual_scope_assignment_tracking_visitor_keeps_scopes_independent() -> None:
    visitor = _DualScopeProbeVisitor()
    visitor.visit(
        ast.parse(
            dedent(
                """
                value = seed
                alias = value
                use_value(alias)
                with manager as handle:
                    use_handle(handle)
                    clone = handle
                    use_handle(clone)
                use_handle(handle)
                use_value(clone)
                """
            ).lstrip()
        )
    )

    assert visitor.issues == [
        'sample.py:3: value',
        'sample.py:5: handle',
        'sample.py:7: handle',
    ]
