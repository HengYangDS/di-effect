"""CLI context namespace helpers.

Responsibility: Build CLI argument namespaces from Typer context objects.
Usage: Use from agent CLI command registration modules.
Boundary: Pure context shaping; no command execution.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.cli.runtime_support.typing.typer import TyperContext
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace

# ============================================================================
# Public API
# ============================================================================


def ctx_args(ctx: TyperContext, **kwargs: object) -> RuntimeNamespace:
    """Build one command namespace from Typer context and explicit keyword args."""
    agent = None
    if getattr(ctx, 'obj', None) and hasattr(ctx.obj, 'agent'):
        agent = ctx.obj.agent
    if agent and 'agent' not in kwargs:
        kwargs['agent'] = agent
    return RuntimeNamespace(**kwargs)
