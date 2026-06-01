"""Tests for public command-plane display path normalization."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_cli.command_plane.commands as module
from tests._namespace import TestNamespace

# ============================================================================
# Tests
# ============================================================================


def test_display_command_path_strips_python_module_entrypoint() -> None:
    """Public help must not leak the internal module launcher."""
    ctx = TestNamespace(command_path='python -m di_effect_cli.doctor repo check mcp render')

    assert module._display_command_path(ctx) == 'di-effect repo check mcp render'  # noqa: SLF001


def test_display_command_path_keeps_existing_public_entrypoint() -> None:
    """Already-public command paths should remain unchanged."""
    ctx = TestNamespace(command_path='di-effect repo check mcp render')

    assert module._display_command_path(ctx) == 'di-effect repo check mcp render'  # noqa: SLF001


def test_invoke_cyclopts_app_passes_context_args() -> None:
    """Cyclopts pilot leaves receive passthrough command-plane arguments."""
    captured = []

    def app(tokens: object = None, **kwargs: object) -> int:
        captured.append((tokens, kwargs))
        return 0

    ctx = TestNamespace(args=('--flag', 'value'))

    assert module._invoke_cyclopts_app(ctx, command_app=app) == 0  # noqa: SLF001
    assert captured == [
        (
            ['--flag', 'value'],
            {
                'exit_on_error': False,
                'print_error': False,
                'result_action': 'return_int_as_exit_code_else_zero',
            },
        )
    ]
