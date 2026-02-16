"""Adapters for third-party validation libraries."""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Iterable
from typing import Mapping
from typing import Sequence

from di_effect_core.optional import optional
from di_effect_core.result.core import Failure
from di_effect_core.result.core import Result
from di_effect_core.result.core import Success
from di_effect_core.validation import ValidationReport
from di_effect_core.validation import issue

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'validate_pydantic',
    'validate_marshmallow',
    'report_from_pydantic_error',
    'report_from_marshmallow_error',
]

# ============================================================================
# Types and Constants
# ============================================================================

PYDANTIC = optional('pydantic', '<2')
MARSHMALLOW = optional('marshmallow')

# ============================================================================
# Public API
# ============================================================================


def report_from_pydantic_error(error: Exception) -> ValidationReport:
    """Build a report from a pydantic ValidationError."""
    issues = []
    errors = []
    if hasattr(error, 'errors'):
        try:
            errors = list(error.errors())
        except (AttributeError, RuntimeError, TypeError, ValueError):
            errors = []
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


def report_from_marshmallow_error(error: Exception) -> ValidationReport:
    """Build a report from a marshmallow ValidationError."""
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
    """Validate input mapping using pydantic v1."""
    PYDANTIC.require('di_effect_validators.pydantic')
    from pydantic import ValidationError as PydanticValidationError

    try:
        model = model_cls.parse_obj(dict(data))
    except (PydanticValidationError, RuntimeError, TypeError, ValueError) as exc:
        return Failure(report_from_pydantic_error(exc))
    except Exception as exc:
        if hasattr(exc, 'errors'):
            return Failure(report_from_pydantic_error(exc))
        raise
    return Success(model)


def validate_marshmallow(schema: Any, data: Mapping[str, Any]) -> Result[ValidationReport, Any]:
    """Validate input mapping using marshmallow schema."""
    MARSHMALLOW.require('di_effect_validators.marshmallow')
    from marshmallow import ValidationError as MarshmallowValidationError

    try:
        loaded = schema.load(dict(data))
    except (MarshmallowValidationError, RuntimeError, TypeError, ValueError) as exc:
        return Failure(report_from_marshmallow_error(exc))
    except Exception as exc:
        if hasattr(exc, 'messages'):
            return Failure(report_from_marshmallow_error(exc))
        raise
    return Success(loaded)
