"""External data-quality engine adapters.

Responsibility: Implement runtime adapters for external data-quality engines.
Usage: Use to bridge Great Expectations into canonical quality flows.
Boundary: No orchestration or lifecycle management beyond the adapter surface.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Iterable
from collections.abc import Iterable as IterableABC
from collections.abc import Mapping
from collections.abc import Mapping as MappingABC

from di_effect_core.diagnostics.validation import ValidationReport
from di_effect_core.diagnostics.validation import issue
from di_effect_core.normalize.projection.mapping import mapping_payload
from di_effect_core.optional.core import require_callable
from di_effect_core.typing.dynamic import as_dynamic
from di_effect_data.quality.definitions import DataQualityCheck
from di_effect_data.quality.definitions import run_quality_checks
from di_effect_data.quality.integrations.dependencies import quality_optional_dependency
from di_effect_data.quality.integrations.dependencies import require_quality_dependency
from di_effect_data.quality.integrations.registry import INTEGRATION_GREAT_EXPECTATIONS
from di_effect_data.runtime.integrations.dependencies import data_runtime_optional_dependency
from di_effect_data.runtime.integrations.registry import DEPENDENCY_PANDAS

# ============================================================================
# Types and Constants
# ============================================================================

_PANDAS = data_runtime_optional_dependency(DEPENDENCY_PANDAS)
_GREAT_EXPECTATIONS = quality_optional_dependency(INTEGRATION_GREAT_EXPECTATIONS)

# ============================================================================
# Public API
# ============================================================================


def run_builtin_checks(data: object, checks: Iterable[DataQualityCheck]) -> ValidationReport:
    """Run built-in quality checks and return a report."""
    return run_quality_checks(data, checks)


def run_great_expectations_checks(
    data: object,
    expectations: Iterable[Mapping[str, object]],
    *,
    ge_module: object | None = None,
    pandas_module: object | None = None,
) -> ValidationReport:
    """Run Great Expectations expectations against data."""
    module = require_quality_dependency(
        INTEGRATION_GREAT_EXPECTATIONS,
        feature="great_expectations",
        label="great_expectations",
        module=ge_module,
    )
    dataframe = _ensure_dataframe(data, pandas_module=pandas_module)
    dataset = _resolve_ge_dataset(module, dataframe)

    issues = []
    for idx, item in enumerate(_normalize_expectations(expectations)):
        expectation_type = item.get("expectation_type")
        if not expectation_type:
            issues.append(
                issue(
                    "expectation_type is required",
                    code="ge.missing",
                    path=("expectations", str(idx)),
                )
            )
            continue
        raw_kwargs = item.get("kwargs")
        kwargs_map = mapping_payload(raw_kwargs)
        method = getattr(dataset, str(expectation_type), None)
        if not callable(method):
            issues.append(
                issue(
                    "expectation not found",
                    code="ge.unknown",
                    meta={"expectation": str(expectation_type)},
                )
            )
            continue
        try:
            result = method(**dict(kwargs_map))
        except (AttributeError, KeyError, LookupError, RuntimeError, TypeError, ValueError) as exc:
            issues.append(
                issue(
                    str(exc),
                    code="ge.error",
                    meta={"expectation": str(expectation_type)},
                )
            )
            continue
        success = bool(result.get("success")) if isinstance(result, MappingABC) else bool(result)
        if not success:
            issues.append(
                issue(
                    "expectation failed",
                    code="ge.fail",
                    meta={"expectation": str(expectation_type), "result": result},
                )
            )
    return ValidationReport(tuple(issues))


# ============================================================================
# Private Helpers
# ============================================================================


def _ensure_dataframe(data: object, *, pandas_module: object | None) -> object:
    """Ensure dataframe."""
    pandas = _PANDAS.require("pandas") if pandas_module is None else as_dynamic(pandas_module)
    dataframe_type = getattr(pandas, "DataFrame", None)
    if isinstance(dataframe_type, type) and isinstance(data, dataframe_type):
        return data
    dataframe_factory = require_callable(dataframe_type, message="pandas DataFrame not found")
    rows = (
        list(data)
        if isinstance(data, IterableABC)
        and not isinstance(data, (str, bytes, bytearray, MappingABC))
        else [data]
    )
    return dataframe_factory(rows)


def _resolve_ge_dataset(module: object, dataframe: object) -> object:
    """Resolve ge dataset."""
    factory = getattr(module, "from_pandas", None)
    if callable(factory):
        return factory(dataframe)
    dataset_module = getattr(module, "dataset", None)
    if dataset_module is not None:
        dataset_cls = getattr(dataset_module, "PandasDataset", None)
        if dataset_cls is not None:
            return require_callable(
                dataset_cls,
                message="Great Expectations pandas dataset class not found",
            )(dataframe)
    raise AttributeError("Great Expectations pandas dataset factory not found")


def _normalize_expectations(
    expectations: Iterable[Mapping[str, object]],
) -> list[Mapping[str, object]]:
    """Normalize expectations."""
    normalized: list[Mapping[str, object]] = [
        mapping_payload(item) for item in expectations if isinstance(item, MappingABC)
    ]
    return normalized
