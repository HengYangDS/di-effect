"""Structural regression coverage for tracked `.githooks` root entrypoint surfaces."""

# ============================================================================
# Imports
# ============================================================================

import ast
from pathlib import Path
from typing import Any
from typing import Dict
from typing import List
from typing import Optional

# ============================================================================
# Private Helpers
# ============================================================================


def _repo_root() -> Path:
    """Return the current repository root."""
    return Path(__file__).resolve().parents[4]


def _parse_module(rel_path: str) -> ast.Module:
    """Parse one tracked repo-relative Python module."""
    root = _repo_root()
    path = root / rel_path
    return ast.parse(path.read_text(encoding='utf-8'), filename=rel_path)


def _body_without_docstring(module: ast.Module) -> List[ast.stmt]:
    """Return module body without a leading docstring expression."""
    body = list(module.body)
    if (
        body
        and isinstance(body[0], ast.Expr)
        and isinstance(body[0].value, ast.Constant)
        and isinstance(body[0].value.value, str)
    ):
        return body[1:]
    return body


def _assert_entrypoint_guard_shape(
    node: ast.stmt,
    *,
    callable_name: str,
    call_kwargs: Optional[Dict[str, Any]] = None,
) -> None:
    """Assert one module keeps the canonical entrypoint guard shape."""
    assert isinstance(node, ast.If)
    assert isinstance(node.test, ast.Compare)
    assert isinstance(node.test.left, ast.Name)
    assert node.test.left.id == '__name__'
    assert len(node.test.ops) == 1
    assert isinstance(node.test.ops[0], ast.Eq)
    assert len(node.test.comparators) == 1
    assert isinstance(node.test.comparators[0], ast.Constant)
    assert node.test.comparators[0].value == '__main__'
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


def _assert_direct_import_binding_shape(
    rel_path: str,
    *,
    target_module: str,
    imported_name: str,
    call_kwargs: Optional[Dict[str, Any]] = None,
) -> None:
    """Assert one tracked hook surface imports and calls its canonical callable directly."""
    module = _parse_module(rel_path)
    body = _body_without_docstring(module)

    assert len(body) == 2
    import_node, guard_node = body
    assert isinstance(import_node, ast.ImportFrom)
    assert import_node.level == 0
    assert import_node.module == target_module
    assert len(import_node.names) == 1
    imported_alias = import_node.names[0]
    assert imported_alias.name == imported_name
    assert imported_alias.asname is None

    _assert_entrypoint_guard_shape(
        guard_node,
        callable_name=imported_name,
        call_kwargs=call_kwargs,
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
        _assert_direct_import_binding_shape(
            rel_path,
            target_module=target_module,
            imported_name=imported_name,
            call_kwargs=call_kwargs,
        )
