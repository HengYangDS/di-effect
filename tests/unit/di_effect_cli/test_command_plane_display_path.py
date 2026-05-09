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
