"""Core exception base with structured context.

Responsibility: Define the shared Error base type so failures stay explicit.
Usage: Subclass for domain-specific error types.
Boundary: No formatting or logging side effects.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Mapping
from typing import Optional

from di_effect_compat.runtime.map_backend import map_backend
from di_effect_core.diagnostics.core import DiagnosticsReport

# ============================================================================
# Types and Constants
# ============================================================================

_MAX_CONTEXT_KEYS = 8

# ============================================================================
# Exceptions
# ============================================================================


class Error(Exception):
    """Framework base error with structured context."""

    __slots__ = ('code', 'context', 'diagnostics', 'message')
    default_code: Optional[str] = None

    def __init__(self, message: str, code: Optional[str] = None, **context: object) -> None:
        """Initialize the error with message, code, and context."""
        super().__init__(message)
        self.message = message
        self.code = code if code is not None else self.default_code
        diagnostics = context.get('diagnostics')
        if diagnostics is not None:
            diagnostics = DiagnosticsReport.from_payload(
                diagnostics,
                code=self.code,
                message=message,
            )
            context['diagnostics'] = diagnostics
        self.diagnostics = diagnostics
        self.context = map_backend(_limit_context(context))

    def with_context(self, **context: object) -> 'Error':
        """Return a new error with additional context merged in."""
        merged = self.context.to_dict()
        merged.update(context)
        return self.__class__(self.message, code=self.code, **_limit_context(merged))

    def with_code(self, code: str) -> 'Error':
        """Return a new error with the provided code."""
        return self.__class__(
            self.message,
            code=code,
            **_limit_context(self.context.to_dict()),
        )

    def to_log_dict(self) -> Dict[str, object]:
        """Serialize error details for structured logging."""
        context = self.context.to_dict()
        diagnostics = context.get('diagnostics')
        if isinstance(diagnostics, DiagnosticsReport):
            context['diagnostics'] = diagnostics.to_dict()
        return {
            'type': self.__class__.__name__,
            'message': self.message,
            'code': self.code,
            'context': context,
        }

    @property
    def fingerprint(self) -> str:
        """Return a stable fingerprint for grouping errors."""
        if self.code:
            return f'{self.__class__.__name__}:{self.code}'
        return self.__class__.__name__


# ============================================================================
# Private Helpers
# ============================================================================


def _limit_context(context: Mapping[str, object]) -> Dict[str, object]:
    """Limit structured context to the configured number of keys."""
    if len(context) <= _MAX_CONTEXT_KEYS:
        return dict(context)
    items = list(context.items())[-_MAX_CONTEXT_KEYS:]
    return dict(items)
