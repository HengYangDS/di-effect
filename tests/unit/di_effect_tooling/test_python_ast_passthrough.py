"""Tests for Python AST pass-through helpers."""

# ============================================================================
# Imports
# ============================================================================

import ast

from di_effect_tooling.repo.python_ast._passthrough import function_passthrough_target

# ============================================================================
# Tests
# ============================================================================


def test_function_passthrough_target_skips_python312_ast_docstring() -> None:
    tree = ast.parse(
        '\n'.join(
            [
                'import runtime as runtime_module',
                '',
                'def _run(args):',
                '    """Forward without adding behavior."""',
                '    return runtime_module.execute(args)',
            ]
        )
        + '\n'
    )
    node = tree.body[1]
    node.body[0].value = ast.Constant(value='Forward without adding behavior.')

    assert (
        function_passthrough_target(
            node,
            module_aliases={'runtime_module': 'runtime'},
            module_functions={'_run'},
            require_private=True,
        )
        == 'runtime.execute'
    )
