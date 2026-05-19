"""Validation adapters for optional third-party libraries.

Responsibility: Normalize validation library outcomes into core validation reports.
Usage: Import when adapting pydantic or marshmallow models into di-effect flows.
Boundary: No orchestration or registry ownership.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Iterable
from collections.abc import Mapping
from collections.abc import Sequence
from typing import cast

from di_effect_core.diagnostics.validation import ValidationReport
from di_effect_core.diagnostics.validation import issue
from di_effect_core.normalize.tokens.text import text_token
from di_effect_core.optional.core import require_callable
from di_effect_core.optional.frameworks.pydantic import normalize_pydantic_errors
from di_effect_core.optional.frameworks.pydantic import resolve_model_validator
from di_effect_core.optional.frameworks.pydantic import resolve_pydantic_error
from di_effect_core.result.base import Result
from di_effect_core.result.outcomes import Failure
from di_effect_core.result.outcomes import Success
from di_effect_stdlib.dependencies import stdlib_optional_dependency
from di_effect_stdlib.registry import DEPENDENCY_MARSHMALLOW
from di_effect_stdlib.registry import DEPENDENCY_PYDANTIC
from di_effect_stdlib.registry import DEPENDENCY_PYDANTIC_ANY
from di_effect_stdlib.registry import DEPENDENCY_PYDANTIC_V2

# ============================================================================
# Types and Constants
# ============================================================================

_PYDANTIC = stdlib_optional_dependency(DEPENDENCY_PYDANTIC)
_PYDANTIC_V2 = stdlib_optional_dependency(DEPENDENCY_PYDANTIC_V2)
_PYDANTIC_ANY = stdlib_optional_dependency(DEPENDENCY_PYDANTIC_ANY)
_MARSHMALLOW = stdlib_optional_dependency(DEPENDENCY_MARSHMALLOW)

# ============================================================================
# Public API
# ============================================================================


def report_from_pydantic_error(error: Exception) -> ValidationReport:
    """Build a report from a pydantic ValidationError."""
    return _report_from_pydantic_entries(
        normalize_pydantic_errors(error),
        fallback_error=error,
    )


def report_from_pydantic2_error(error: Exception) -> ValidationReport:
    """Build a report from a pydantic v2 ValidationError."""
    return _report_from_pydantic_entries(
        normalize_pydantic_errors(error),
        fallback_error=error,
    )


def report_from_marshmallow_error(error: Exception) -> ValidationReport:
    """Build a report from a marshmallow ValidationError."""
    issues = []
    messages = getattr(error, 'messages', None)
    if not isinstance(messages, Mapping):
        return ValidationReport((issue(str(error), code=error.__class__.__name__),))

    def _walk(prefix: Sequence[str], data: object) -> None:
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


def validate_pydantic(
    model_cls: object, data: Mapping[str, object]
) -> Result[ValidationReport, object]:
    """Validate input mapping using pydantic v1."""
    pydantic = _PYDANTIC.require('di_effect_stdlib.interop.validation.pydantic')
    pydantic_error = resolve_pydantic_error(pydantic)
    parse_obj = require_callable(
        getattr(model_cls, 'parse_obj', None),
        message='pydantic model parse_obj not found',
    )

    try:
        model = parse_obj(dict(data))
    except (pydantic_error, RuntimeError, TypeError, ValueError) as exc:
        return Failure(report_from_pydantic_error(exc))
    return Success(model)


def validate_pydantic2(
    model_cls: object, data: Mapping[str, object]
) -> Result[ValidationReport, object]:
    """Validate input mapping using pydantic v2."""
    pydantic = _PYDANTIC_V2.require('di_effect_stdlib.interop.validation.pydantic2')
    pydantic_error = resolve_pydantic_error(pydantic)
    model_validate = require_callable(
        getattr(model_cls, 'model_validate', None),
        message='pydantic model_validate not found',
    )

    try:
        model = model_validate(dict(data))
    except (pydantic_error, RuntimeError, TypeError, ValueError) as exc:
        return Failure(report_from_pydantic2_error(exc))
    return Success(model)


def validate_pydantic_any(
    model_cls: object, data: Mapping[str, object]
) -> Result[ValidationReport, object]:
    """Validate input mapping using pydantic v1 or v2."""
    pydantic = _PYDANTIC_ANY.require('di_effect_stdlib.interop.validation.pydantic_any')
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


def validate_marshmallow(
    schema: object, data: Mapping[str, object]
) -> Result[ValidationReport, object]:
    """Validate input mapping using marshmallow schema."""
    marshmallow = _MARSHMALLOW.require('di_effect_stdlib.interop.validation.marshmallow')
    marshmallow_error = cast(type[Exception], getattr(marshmallow, 'ValidationError', ValueError))
    load = require_callable(getattr(schema, 'load', None), message='marshmallow load not found')

    try:
        loaded = load(dict(data))
    except (marshmallow_error, RuntimeError, TypeError, ValueError) as exc:
        return Failure(report_from_marshmallow_error(exc))
    return Success(loaded)


# ============================================================================
# Private Helpers
# ============================================================================


def _report_from_pydantic_entries(
    errors: Sequence[Mapping[str, object]],
    *,
    fallback_error: Exception,
) -> ValidationReport:
    """Build a validation report from normalized pydantic error entries."""
    if not errors:
        return ValidationReport(
            (issue(str(fallback_error), code=fallback_error.__class__.__name__),)
        )

    issues = []
    for entry in errors:
        loc = entry.get('loc', ())
        msg = text_token(entry.get('msg')) or 'Validation error'
        code = text_token(entry.get('type')) or None
        path = (
            loc
            if isinstance(loc, Sequence) and not isinstance(loc, (str, bytes))
            else (loc,)
            if loc
            else ()
        )
        issues.append(
            issue(
                msg,
                code=code,
                path=tuple(str(item) for item in path),
                meta={k: v for k, v in entry.items() if k not in {'loc', 'msg', 'type'}},
            )
        )
    return ValidationReport(tuple(issues))
