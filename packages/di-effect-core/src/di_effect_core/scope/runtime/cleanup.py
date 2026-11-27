"""Scope cleanup helpers.

Responsibility: dispose scoped instances and summarize cleanup failures.
Usage: import when request or session scopes need deterministic teardown.
Boundary: cleanup only; no contextvar activation or injector resolution.
"""

# ============================================================================
# Imports
# ============================================================================

import logging

from di_effect_core.exceptions.configuration.violation import ContractError
from di_effect_core.keys.identity import key_id
from di_effect_core.scope.context import ScopeContext

# ============================================================================
# Types and Constants
# ============================================================================

# Scope cleanup boundary: narrower than DEFAULT_SAFE_EXCEPTIONS to avoid
# swallowing OSError/ArithmeticError during resource disposal.
_SCOPE_CLEANUP_EXCEPTIONS = (AttributeError, RuntimeError, TypeError, ValueError)
_DISPOSE_CATCH_EXCEPTIONS = (ContractError, *_SCOPE_CLEANUP_EXCEPTIONS)
_logger = logging.getLogger(__name__)

# ============================================================================
# Public API
# ============================================================================


def dispose_scope_instance(instance: object) -> None:
    """Dispose a scoped instance."""
    exit_ = getattr(instance, "__exit__", None)
    if callable(exit_):
        try:
            exit_(None, None, None)
        except _SCOPE_CLEANUP_EXCEPTIONS as exc:
            _logger.debug(
                "Scope cleanup __exit__ failed for %s", type(instance).__name__, exc_info=True
            )
            raise ContractError(f"Scope cleanup failed: {exc}") from exc
        return
    close = getattr(instance, "close", None)
    if callable(close):
        try:
            close()
        except _SCOPE_CLEANUP_EXCEPTIONS as exc:
            _logger.debug(
                "Scope cleanup close() failed for %s", type(instance).__name__, exc_info=True
            )
            raise ContractError(f"Scope cleanup failed: {exc}") from exc


def dispose_scope_instances(scope_context: ScopeContext) -> None:
    """Dispose each distinct scoped resource once per cleanup attempt.

    Continues disposing remaining instances when one fails, then raises
    a ContractError summarising all failures.

    """
    items = sorted(scope_context._instances.items(), key=lambda item: key_id(item[0]))
    disposed: set[int] = set()
    errors = []
    for dep_key, instance in items:
        identity = id(instance)
        if identity in disposed:
            continue
        disposed.add(identity)
        try:
            dispose_scope_instance(instance)
        except _DISPOSE_CATCH_EXCEPTIONS as exc:
            errors.append((dep_key, exc))
    if errors:
        summary = "; ".join(f"{key_id(k)}: {e}" for k, e in errors)
        raise ContractError(f"Scope cleanup failed for {len(errors)} instance(s): {summary}")
