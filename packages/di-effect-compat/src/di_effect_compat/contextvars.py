"""Contextvars compatibility helpers (Python 3.6-3.13)."""

# ============================================================================
# Imports
# ============================================================================

try:
    import contextvars as _contextvars
except Exception as exc:
    raise ImportError(
        "contextvars is required. Install the 'contextvars' backport for Python 3.6."
    ) from exc

__all__ = [
    'Context',
    'ContextVar',
    'Token',
    'copy_context',
]

Context = _contextvars.Context
ContextVar = _contextvars.ContextVar
Token = _contextvars.Token
copy_context = _contextvars.copy_context
