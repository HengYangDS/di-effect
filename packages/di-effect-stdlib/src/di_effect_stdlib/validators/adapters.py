"""Adapters for third-party validation libraries.

Responsibility: Adapt third-party validation libraries.
Usage: Use to bridge external systems into di-effect.
Boundary: No orchestration or lifecycle management beyond the adapter surface.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Iterable
from typing import Mapping
from typing import Sequence
from typing import Type
from typing import cast

from di_effect_compat.pydantic import normalize_pydantic_errors
from di_effect_compat.pydantic import resolve_model_validator
from di_effect_compat.pydantic import resolve_pydantic_error
from di_effect_core.diagnostics.validation import ValidationReport
from di_effect_core.diagnostics.validation import issue
from di_effect_core.optional.core import optional
from di_effect_core.result.base import Result
from di_effect_core.result.outcomes import Failure
from di_effect_core.result.outcomes import Success

# ============================================================================
# Dependency Guard
# ============================================================================

_PYDANTIC = optional('pydantic', '<2')
_PYDANTIC_V2 = optional('pydantic', '>=2')
_PYDANTIC_ANY = optional('pydantic')
_MARSHMALLOW = optional('marshmallow')

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'validate_pydantic',
    'validate_pydantic2',
    'validate_pydantic_any',
    'validate_marshmallow',
    'report_from_pydantic_error',
    'report_from_pydantic2_error',
    'report_from_marshmallow_error',
]

# ============================================================================
# Public API
# ============================================================================


def report_from_pydantic_error(error: Exception) -> ValidationReport:
    """Build a report from a pydantic ValidationError.

    Args:
        error (Exception): Input error.

    Returns:
        ValidationReport: Computed result.
    """
    issues = []
    errors = normalize_pydantic_errors(error)
    if not errors:
        return ValidationReport((issue(str(error), code=error.__class__.__name__),))

    for entry in errors:
        loc = entry.get('loc', ())
        msg = entry.get('msg', 'Validation error')
        code = entry.get('type')
        issues.append(
            issue(
                msg,
                code=code,
                path=tuple(str(item) for item in loc),
                meta={k: v for k, v in entry.items() if k not in {'loc', 'msg', 'type'}},
            )
        )
    return ValidationReport(tuple(issues))


def report_from_pydantic2_error(error: Exception) -> ValidationReport:
    """Build a report from a pydantic v2 ValidationError.

    Args:
        error (Exception): Input error.

    Returns:
        ValidationReport: Computed result.
    """
    return report_from_pydantic_error(error)


def report_from_marshmallow_error(error: Exception) -> ValidationReport:
    """Build a report from a marshmallow ValidationError.

    Args:
        error (Exception): Input error.

    Returns:
        ValidationReport: Computed result.
    """
    issues = []
    messages = getattr(error, 'messages', None)
    if not isinstance(messages, Mapping):
        return ValidationReport((issue(str(error), code=error.__class__.__name__),))

    def _walk(prefix: Sequence[str], data: Any) -> None:
        if isinstance(data, Mapping):
            for key, value in data.items():
                _walk((*prefix, str(key)), value)
            return
        if isinstance(data, Iterable) and not isinstance(data, (str, bytes)):
            for entry in data:
                if isinstance(entry, Mapping):
                    _walk(prefix, entry)
                else:
                    issues.append(issue(str(entry), path=prefix))
            return
        issues.append(issue(str(data), path=prefix))

    _walk((), messages)
    return ValidationReport(tuple(issues))


def validate_pydantic(model_cls: Any, data: Mapping[str, Any]) -> Result[ValidationReport, Any]:
    """Validate input mapping using pydantic v1.

    Args:
        model_cls (Any): Input model cls.
        data (Mapping[str, Any]): Input data.

    Returns:
        Result[ValidationReport, Any]: Computed result.
    """
    pydantic = _PYDANTIC.require('di_effect_stdlib.validators.pydantic')
    pydantic_error = resolve_pydantic_error(pydantic)

    try:
        model = model_cls.parse_obj(dict(data))
    except (pydantic_error, RuntimeError, TypeError, ValueError) as exc:
        return Failure(report_from_pydantic_error(exc))
    return Success(model)


def validate_pydantic2(model_cls: Any, data: Mapping[str, Any]) -> Result[ValidationReport, Any]:
    """Validate input mapping using pydantic v2.

    Args:
        model_cls (Any): Input model cls.
        data (Mapping[str, Any]): Input data.

    Returns:
        Result[ValidationReport, Any]: Computed result.
    """
    pydantic = _PYDANTIC_V2.require('di_effect_stdlib.validators.pydantic2')
    pydantic_error = resolve_pydantic_error(pydantic)

    try:
        model = model_cls.model_validate(dict(data))
    except (pydantic_error, RuntimeError, TypeError, ValueError) as exc:
        return Failure(report_from_pydantic2_error(exc))
    return Success(model)


def validate_pydantic_any(model_cls: Any, data: Mapping[str, Any]) -> Result[ValidationReport, Any]:
    """Validate input mapping using pydantic v1 or v2.

    Args:
        model_cls (Any): Pydantic model class.
        data (Mapping[str, Any]): Input data mapping.

    Returns:
        Result[ValidationReport, Any]: Validation result or failure report.
    """
    pydantic = _PYDANTIC_ANY.require('di_effect_stdlib.validators.pydantic_any')
    pydantic_error = resolve_pydantic_error(pydantic)
    errors = (pydantic_error, RuntimeError, TypeError, ValueError)

    version, validator = resolve_model_validator(model_cls)

    try:
        model = validator(dict(data))
    except errors as exc:
        if version == 'v2':
            return Failure(report_from_pydantic2_error(exc))
        return Failure(report_from_pydantic_error(exc))
    return Success(model)


def validate_marshmallow(schema: Any, data: Mapping[str, Any]) -> Result[ValidationReport, Any]:
    """Validate input mapping using marshmallow schema.

    Args:
        schema (Any): Input schema.
        data (Mapping[str, Any]): Input data.

    Returns:
        Result[ValidationReport, Any]: Computed result.
    """
    marshmallow = _MARSHMALLOW.require('di_effect_stdlib.validators.marshmallow')
    marshmallow_error = cast(Type[Exception], getattr(marshmallow, 'ValidationError', ValueError))

    try:
        loaded = schema.load(dict(data))
    except (marshmallow_error, RuntimeError, TypeError, ValueError) as exc:
        return Failure(report_from_marshmallow_error(exc))
    return Success(loaded)
