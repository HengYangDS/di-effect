"""Core exception base with structured context.

Responsibility: Define the shared Error base type so failures stay explicit.
Usage: Subclass for domain-specific error types.
Boundary: No formatting or logging side effects.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from typing import Self

from di_effect_core.diagnostics.core import DiagnosticsReport
from di_effect_core.runtime.maps.backend import map_backend

# ============================================================================
# Types and Constants
# ============================================================================

_MAX_CONTEXT_KEYS = 8

# ============================================================================
# Exceptions
# ============================================================================


class Error(Exception):
    """Framework base error with structured context."""

    __slots__ = ("code", "context", "diagnostics", "message")
    default_code: str | None = None

    def __init__(self, message: str, code: str | None = None, **context: object) -> None:
        """Initialize the error with message, code, and context."""
        super().__init__(message)
        self.message = message
        self.code = code if code is not None else self.default_code
        diagnostics = context.get("diagnostics")
        if diagnostics is not None:
            diagnostics = DiagnosticsReport.from_payload(
                diagnostics,
                code=self.code,
                message=message,
            )
            context["diagnostics"] = diagnostics
        self.diagnostics = diagnostics
        self.context = map_backend(_limit_context(context))

    def with_context(self, **context: object) -> Self:
        """Return a copy of this error with additional context merged in."""
        merged = self.context.to_dict()
        merged.update(context)
        return self._copy(code=self.code, context=merged)

    def with_code(self, code: str) -> Self:
        """Return a copy of this error with the provided code."""
        return self._copy(code=code, context=self.context.to_dict())

    def to_log_dict(self) -> dict[str, object]:
        """Serialize error details for structured logging."""
        context = self.context.to_dict()
        diagnostics = context.get("diagnostics")
        if isinstance(diagnostics, DiagnosticsReport):
            context["diagnostics"] = diagnostics.to_dict()
        return {
            "type": self.__class__.__name__,
            "message": self.message,
            "code": self.code,
            "context": context,
        }

    def _copy(self, *, code: str | None, context: dict[str, object]) -> Self:
        """Copy this error without its constructor, so every subclass can be copied."""
        copy = type(self).__new__(type(self))
        copy.__dict__.update(vars(self))
        Error.__init__(copy, self.message, code=code, **context)
        return copy

    @property
    def fingerprint(self) -> str:
        """Return a stable fingerprint for grouping errors."""
        if self.code:
            return f"{self.__class__.__name__}:{self.code}"
        return self.__class__.__name__


# ============================================================================
# Private Helpers
# ============================================================================


def _limit_context(context: Mapping[str, object]) -> dict[str, object]:
    """Limit structured context to the configured number of keys."""
    if len(context) <= _MAX_CONTEXT_KEYS:
        return dict(context)
    items = list(context.items())[-_MAX_CONTEXT_KEYS:]
    return dict(items)
