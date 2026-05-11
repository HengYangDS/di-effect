"""LangChain provider helpers.

Responsibility: Invoke LangChain-compatible runnables through a minimal contract.
Usage: Import when an AI workflow needs to call a LangChain runnable.
Boundary: Provider invocation only; no prompt modeling, registry management, or orchestration.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Callable
from typing import Mapping
from typing import Optional

from di_effect_ai.providers.dependencies import ai_provider_optional_dependency
from di_effect_ai.providers.registry import PROVIDER_LANGCHAIN
from di_effect_core.optional.core import require_callable

# ============================================================================
# Types and Constants
# ============================================================================

_LANGCHAIN = ai_provider_optional_dependency(PROVIDER_LANGCHAIN)

# ============================================================================
# Public API
# ============================================================================


def langchain_invoke(
    runnable: object,
    payload: object,
    *,
    config: Optional[Mapping[str, object]] = None,
    langchain_module: Optional[object] = None,
    **kwargs: object,
) -> object:
    """Invoke a LangChain runnable with a minimal interface contract."""
    _ = langchain_module or _LANGCHAIN.require('langchain')
    invoke = _optional_callable(getattr(runnable, 'invoke', None), message='langchain invoke')
    if invoke is not None:
        if config is None:
            return invoke(payload, **kwargs)
        return invoke(payload, config=config, **kwargs)
    run = _optional_callable(getattr(runnable, 'run', None), message='langchain run')
    if run is not None:
        return run(payload, **kwargs)
    runnable_fn = _optional_callable(runnable, message='langchain runnable interface not found')
    if runnable_fn is not None:
        return runnable_fn(payload, **kwargs)
    raise AttributeError('langchain runnable interface not found')


# ============================================================================
# Private Helpers
# ============================================================================


def _optional_callable(
    value: object,
    *,
    message: str,
) -> Optional[Callable[..., object]]:
    """Return a callable or ``None`` for optional call paths."""
    if value is None:
        return None
    try:
        return require_callable(value, message=message)
    except AttributeError:
        return None
