"""CLI context namespace helpers.

Responsibility: Build CLI argument namespaces from Typer context objects.
Usage: Use from agent CLI command registration modules.
Boundary: Pure context shaping; no command execution.
"""

# ============================================================================
# Imports
# ============================================================================

from types import SimpleNamespace
from typing import Any

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'ctx_args',
]

# ============================================================================
# Public API
# ============================================================================


def ctx_args(ctx: Any, **kwargs: Any) -> SimpleNamespace:
    """Build one command namespace from Typer context and explicit keyword args.

    Args:
        ctx (Any): Typer context carrying shared CLI state.
        **kwargs (Any): Explicit command arguments to merge into the namespace.

    Returns:
        SimpleNamespace: Command namespace used by command handlers.
    """
    agent = None
    if getattr(ctx, 'obj', None) and hasattr(ctx.obj, 'agent'):
        agent = ctx.obj.agent
    if agent and 'agent' not in kwargs:
        kwargs['agent'] = agent
    return SimpleNamespace(**kwargs)
