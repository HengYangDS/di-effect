"""Structural regression coverage for tracked `.githooks` root entrypoint surfaces."""

# ============================================================================
# Imports
# ============================================================================

import ast
from typing import Any

from di_effect_tooling.repo.python_ast.resolution.literals import is_literal_value
from di_effect_tooling.repo.python_ast.resolution.literals import string_literal_value
from tests._factories import repository_root

# ============================================================================
# Private Helpers
# ============================================================================


def _parse_module(rel_path: str) -> ast.Module:
    """Parse one tracked repo-relative Python module."""
    root = repository_root()
    path = root / rel_path
    return ast.parse(path.read_text(encoding='utf-8'), filename=rel_path)


def _body_without_docstring(module: ast.Module) -> list[ast.stmt]:
    """Return module body without a leading docstring expression."""
    return _statements_without_docstring(module.body)


def _statements_without_docstring(statements: list[ast.stmt]) -> list[ast.stmt]:
    """Return statements without a leading docstring expression."""
    body = list(statements)
    if body and isinstance(body[0], ast.Expr) and string_literal_value(body[0].value) is not None:
        return body[1:]
    return body


def _assert_entrypoint_guard_shape(
    node: ast.stmt,
    *,
    callable_name: str,
    call_kwargs: dict[str, Any] | None = None,
) -> None:
    """Assert one module keeps the canonical entrypoint guard shape."""
    assert isinstance(node, ast.If)
    assert isinstance(node.test, ast.Compare)
    assert isinstance(node.test.left, ast.Name)
    assert node.test.left.id == '__name__'
    assert len(node.test.ops) == 1
    assert isinstance(node.test.ops[0], ast.Eq)
    assert len(node.test.comparators) == 1
    assert is_literal_value(node.test.comparators[0], '__main__')
    assert len(node.body) == 1
    assert isinstance(node.body[0], ast.Raise)
    raise_node = node.body[0]
    assert isinstance(raise_node.exc, ast.Call)
    assert isinstance(raise_node.exc.func, ast.Name)
    assert raise_node.exc.func.id == 'SystemExit'
    assert len(raise_node.exc.args) == 1
    assert isinstance(raise_node.exc.args[0], ast.Call)
    callable_call = raise_node.exc.args[0]
    assert isinstance(callable_call.func, ast.Name)
    assert callable_call.func.id == callable_name
    assert callable_call.args == []
    expected_kwargs = dict(call_kwargs or {})
    observed_kwargs = {
        keyword.arg: ast.literal_eval(keyword.value) for keyword in callable_call.keywords
    }
    assert observed_kwargs == expected_kwargs
    assert node.orelse == []


def _assert_bootstrapped_entrypoint_shape(
    rel_path: str,
    *,
    target_module: str,
    imported_name: str,
    call_kwargs: dict[str, Any] | None = None,
) -> None:
    """Assert one tracked hook surface bootstraps and calls its canonical callable directly."""
    module = _parse_module(rel_path)
    body = _body_without_docstring(module)

    assert len(body) == 3
    interpreter_import, main_node, guard_node = body
    assert isinstance(interpreter_import, ast.Import)
    assert [(alias.name, alias.asname) for alias in interpreter_import.names] == [
        ('_hook.repo.interpreter', 'hook_interpreter')
    ]
    assert isinstance(main_node, ast.FunctionDef)
    assert main_node.name == 'main'

    main_body = _statements_without_docstring(list(main_node.body))
    assert len(main_body) == 5
    runtime_guard_call, repo_loading_import, bootstrap_call, target_import, return_node = main_body
    assert isinstance(runtime_guard_call, ast.Expr)
    assert isinstance(runtime_guard_call.value, ast.Call)
    assert isinstance(runtime_guard_call.value.func, ast.Attribute)
    assert runtime_guard_call.value.func.attr == 'ensure_hook_runtime'
    assert isinstance(runtime_guard_call.value.func.value, ast.Name)
    assert runtime_guard_call.value.func.value.id == 'hook_interpreter'
    assert isinstance(repo_loading_import, ast.Import)
    assert [(alias.name, alias.asname) for alias in repo_loading_import.names] == [
        ('_hook.repo.loading', 'repo_loading')
    ]
    assert isinstance(bootstrap_call, ast.Expr)
    assert isinstance(bootstrap_call.value, ast.Call)
    assert isinstance(bootstrap_call.value.func, ast.Attribute)
    assert bootstrap_call.value.func.attr == 'ensure_repo_import_paths'
    assert isinstance(bootstrap_call.value.func.value, ast.Name)
    assert bootstrap_call.value.func.value.id == 'repo_loading'
    assert isinstance(target_import, ast.ImportFrom)
    assert target_import.level == 0
    assert target_import.module == target_module
    assert len(target_import.names) == 1
    imported_alias = target_import.names[0]
    assert imported_alias.name == imported_name
    assert imported_alias.asname is None
    assert isinstance(return_node, ast.Return)
    assert isinstance(return_node.value, ast.Call)
    assert isinstance(return_node.value.func, ast.Name)
    assert return_node.value.func.id == 'int'
    assert len(return_node.value.args) == 1
    canonical_call = return_node.value.args[0]
    assert isinstance(canonical_call, ast.Call)
    assert isinstance(canonical_call.func, ast.Name)
    assert canonical_call.func.id == imported_name
    expected_kwargs = dict(call_kwargs or {})
    observed_kwargs = {
        keyword.arg: ast.literal_eval(keyword.value) for keyword in canonical_call.keywords
    }
    assert observed_kwargs == expected_kwargs

    _assert_entrypoint_guard_shape(
        guard_node,
        callable_name='main',
    )


# ============================================================================
# Tests
# ============================================================================


def test_tracked_githook_entrypoints_bind_canonical_execution_surfaces() -> None:
    direct_targets = {
        '.githooks/commit-msg': (
            '_commit_msg.entrypoint',
            'run_commit_msg_validation',
            {},
        ),
        '.githooks/post-checkout': (
            '_post_checkout.entrypoint',
            'run_post_checkout_repair',
            {},
        ),
        '.githooks/post-merge': (
            '_branch_cleanup.entrypoint',
            'run_branch_cleanup',
            {'quiet_default': True},
        ),
        '.githooks/post-rewrite': (
            '_branch_cleanup.entrypoint',
            'run_branch_cleanup',
            {'quiet_default': True},
        ),
        '.githooks/pre-commit': ('_pre_commit.entrypoint', 'run_pre_commit_hook', {}),
        '.githooks/pre-push': ('_pre_push.entrypoint', 'run_pre_push_hook', {}),
        '.githooks/prepare-commit-msg': (
            '_prepare_commit_msg.entrypoint',
            'run_prepare_commit_msg_guard',
            {},
        ),
    }

    for rel_path, (target_module, imported_name, call_kwargs) in direct_targets.items():
        _assert_bootstrapped_entrypoint_shape(
            rel_path,
            target_module=target_module,
            imported_name=imported_name,
            call_kwargs=call_kwargs,
        )
