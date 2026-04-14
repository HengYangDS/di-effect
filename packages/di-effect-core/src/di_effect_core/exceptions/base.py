"""Core exception base with structured context.

Responsibility: Define the shared Error base type so failures stay explicit.
Usage: Subclass for domain-specific error types.
Boundary: No formatting or logging side effects.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Dict
from typing import Mapping
from typing import Optional

from di_effect_compat.map_backend import map_backend as pmap
from di_effect_core.diagnostics import DiagnosticsReport

# ============================================================================
# Exports
# ============================================================================

__all__ = ['Error']

# ============================================================================
# Types and Constants
# ============================================================================

MAX_CONTEXT_KEYS = 8

# ============================================================================
# Public API
# ============================================================================


class Error(Exception):
    """Framework base error with structured context.

    Attributes:
        default_code (Optional[str]): Default error code used when no explicit code is provided.
    """

    __slots__ = ('code', 'context', 'diagnostics', 'message')
    default_code: Optional[str] = None

    def __init__(self, message: str, code: Optional[str] = None, **context: Any) -> None:
        """Initialize the error with message, code, and context.

        Args:
            message (str): Error message text.
            code (Optional[str]): Optional error code override.
            **context (Any): Structured context values.
        """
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
        self.context = pmap(_limit_context(context))

    def with_context(self, **context: Any) -> 'Error':
        """Return a new error with additional context merged in.

        Args:
            **context (Any): Context values to merge.

        Returns:
            Error: New error instance with merged context.
        """
        merged = self.context.to_dict()
        merged.update(context)
        return self.__class__(self.message, code=self.code, **_limit_context(merged))

    def with_code(self, code: str) -> 'Error':
        """Return a new error with the provided code.

        Args:
            code (str): Error code to assign.

        Returns:
            Error: New error instance with updated code.
        """
        return self.__class__(
            self.message,
            code=code,
            **_limit_context(self.context.to_dict()),
        )

    def to_log_dict(self) -> Dict[str, Any]:
        """Serialize error details for structured logging.

        Returns:
            Dict[str, Any]: Mapping with type, message, code, and context.
        """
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
        """Return a stable fingerprint for grouping errors.

        Returns:
            str: Fingerprint string combining type and optional code.
        """
        if self.code:
            return f'{self.__class__.__name__}:{self.code}'
        return self.__class__.__name__


# ============================================================================
# Private Helpers
# ============================================================================


def _limit_context(context: Mapping[str, Any]) -> Dict[str, Any]:
    """Limit structured context to the configured number of keys.

    Args:
        context (Mapping[str, Any]): Structured context values.

    Returns:
        Dict[str, Any]: Context limited to the configured key budget.
    """
    if len(context) <= MAX_CONTEXT_KEYS:
        return dict(context)
    items = list(context.items())[-MAX_CONTEXT_KEYS:]
    return dict(items)
