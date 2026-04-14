"""External data quality engine adapters (Great Expectations, Soda Core).

Responsibility: Implement external data quality engine adapters (Great Expectations, Soda Core).
Usage: Use to bridge external systems into di-effect.
Boundary: No orchestration or lifecycle management beyond the adapter surface.
"""

# ============================================================================
# Imports
# ============================================================================

import importlib
from typing import Any
from typing import Iterable
from typing import List
from typing import Mapping
from typing import Optional
from typing import Sequence

from di_effect_core.diagnostics.validation import ValidationReport
from di_effect_core.diagnostics.validation import issue
from di_effect_core.optional.core import optional
from di_effect_core.optional.core import require_callable
from di_effect_core.optional.core import require_optional
from di_effect_data.dataeng.quality.core import DataQualityCheck
from di_effect_data.dataeng.quality.core import run_quality_checks

# ============================================================================
# Dependency Guard
# ============================================================================

_PANDAS = optional('pandas')
_GREAT_EXPECTATIONS = optional('great-expectations', import_path='great_expectations')
_SODA_CORE = optional('soda-core-pandas-dask', import_path='soda')

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'run_builtin_checks',
    'run_great_expectations_checks',
    'run_soda_checks',
]

# ============================================================================
# Public API
# ============================================================================


def run_builtin_checks(data: Any, checks: Iterable[DataQualityCheck]) -> ValidationReport:
    """Run built-in quality checks and return a report.

    Args:
        data (Any): Input data.
        checks (Iterable[DataQualityCheck]): Input checks.

    Returns:
        ValidationReport: Computed result.
    """
    return run_quality_checks(data, checks)


def run_great_expectations_checks(
    data: Any,
    expectations: Iterable[Mapping[str, Any]],
    *,
    ge_module: Optional[Any] = None,
    pandas_module: Optional[Any] = None,
) -> ValidationReport:
    """Run Great Expectations expectations against data.

    Args:
        data (Any): Input data.
        expectations (Iterable[Mapping[str, Any]]): Input expectations.
        ge_module (Optional[Any]): Input ge module.
        pandas_module (Optional[Any]): Input pandas module.

    Returns:
        ValidationReport: Computed result.
    """
    module = require_optional(
        _GREAT_EXPECTATIONS,
        feature='great_expectations',
        label='great_expectations',
        module=ge_module,
    )
    dataframe = _ensure_dataframe(data, pandas_module=pandas_module)
    dataset = _resolve_ge_dataset(module, dataframe)

    issues = []
    for idx, item in enumerate(_normalize_expectations(expectations)):
        expectation_type = item.get('expectation_type')
        if not expectation_type:
            issues.append(
                issue(
                    'expectation_type is required',
                    code='ge.missing',
                    path=('expectations', str(idx)),
                )
            )
            continue
        raw_kwargs = item.get('kwargs')
        kwargs_map: Mapping[str, Any] = raw_kwargs if isinstance(raw_kwargs, Mapping) else {}
        method = getattr(dataset, str(expectation_type), None)
        if not callable(method):
            issues.append(
                issue(
                    'expectation not found',
                    code='ge.unknown',
                    meta={'expectation': str(expectation_type)},
                )
            )
            continue
        try:
            result = method(**dict(kwargs_map))
        except (AttributeError, KeyError, LookupError, RuntimeError, TypeError, ValueError) as exc:
            issues.append(
                issue(
                    str(exc),
                    code='ge.error',
                    meta={'expectation': str(expectation_type)},
                )
            )
            continue
        success = bool(result.get('success')) if isinstance(result, Mapping) else bool(result)
        if not success:
            issues.append(
                issue(
                    'expectation failed',
                    code='ge.fail',
                    meta={'expectation': str(expectation_type), 'result': result},
                )
            )
    return ValidationReport(tuple(issues))


def run_soda_checks(  # noqa: C901
    data: Any,
    checks: Any,
    *,
    soda_module: Optional[Any] = None,
    pandas_module: Optional[Any] = None,
    dataset_name: str = 'dataset',
    data_source: str = 'pandas',
) -> ValidationReport:
    """Run Soda Core checks against data.

    Args:
        data (Any): Input data.
        checks (Any): Input checks.
        soda_module (Optional[Any]): Input soda module.
        pandas_module (Optional[Any]): Input pandas module.
        dataset_name (str): Input dataset name.
        data_source (str): Input data source.

    Returns:
        ValidationReport: Computed result.

    Raises:
        AttributeError: Raised when the operation fails.
    """
    module = require_optional(
        _SODA_CORE,
        feature='soda',
        label='soda-core-pandas-dask',
        module=soda_module,
    )
    scan_cls = _resolve_soda_scan(module)
    if scan_cls is None:
        raise AttributeError('Soda Scan class not found')
    dataframe = _ensure_dataframe(data, pandas_module=pandas_module)
    scan = scan_cls()

    if hasattr(scan, 'set_data_source_name'):
        scan.set_data_source_name(data_source)
    add_df = getattr(scan, 'add_pandas_dataframe', None) or getattr(scan, 'add_dataframe', None)
    add_df = require_callable(add_df, message='Soda scan cannot register pandas dataframes')
    try:
        add_df(dataset_name, dataframe, data_source_name=data_source)
    except TypeError:
        add_df(dataset_name, dataframe)

    yaml_text = _normalize_soda_checks(checks)
    add_yaml = getattr(scan, 'add_sodacl_yaml_str', None)
    add_yaml = require_callable(add_yaml, message='Soda scan add_sodacl_yaml_str not found')
    add_yaml(yaml_text)

    scan.execute()
    results = None
    if hasattr(scan, 'get_scan_results'):
        results = scan.get_scan_results()
    else:
        results = getattr(scan, 'scan_results', None)

    issues = []
    if isinstance(results, Mapping):
        checks_result = results.get('checks')
        if isinstance(checks_result, list):
            for item in checks_result:
                if not isinstance(item, Mapping):
                    continue
                outcome = item.get('outcome') or item.get('result')
                if str(outcome).lower() in ('fail', 'failed', 'error', 'false'):
                    issues.append(
                        issue(
                            'soda check failed',
                            code='soda.fail',
                            meta={'check': dict(item)},
                        )
                    )
        elif results.get('hasErrors'):
            issues.append(issue('soda scan error', code='soda.error', meta={'result': results}))
    elif results is None:
        issues.append(issue('soda scan results unavailable', code='soda.error'))

    return ValidationReport(tuple(issues))


# ============================================================================
# Private Helpers
# ============================================================================


def _ensure_dataframe(data: Any, *, pandas_module: Optional[Any]) -> Any:
    """Ensure dataframe.

    Args:
        data (Any): Input data.
        pandas_module (Optional[Any]): Input pandas module.

    Returns:
        Any: Computed result.
    """
    pandas = require_optional(_PANDAS, feature='pandas', label='pandas', module=pandas_module)
    if hasattr(pandas, 'DataFrame') and isinstance(data, pandas.DataFrame):
        return data
    return pandas.DataFrame(list(data))


def _resolve_ge_dataset(module: Any, dataframe: Any) -> Any:
    """Resolve ge dataset.

    Args:
        module (Any): Input module.
        dataframe (Any): Input dataframe.

    Returns:
        Any: Computed result.

    Raises:
        AttributeError: Raised when the operation fails.
    """
    factory = getattr(module, 'from_pandas', None)
    if callable(factory):
        return factory(dataframe)
    dataset_module = getattr(module, 'dataset', None)
    if dataset_module is not None:
        dataset_cls = getattr(dataset_module, 'PandasDataset', None)
        if dataset_cls is not None:
            return dataset_cls(dataframe)
    raise AttributeError('Great Expectations pandas dataset factory not found')


def _normalize_expectations(expectations: Iterable[Mapping[str, Any]]) -> List[Mapping[str, Any]]:
    """Normalize expectations.

    Args:
        expectations (Iterable[Mapping[str, Any]]): Input expectations.

    Returns:
        List[Mapping[str, Any]]: Computed result.
    """
    normalized: List[Mapping[str, Any]] = []
    for item in expectations:
        if isinstance(item, Mapping):
            normalized.append(dict(item))
    return normalized


def _resolve_soda_scan(module: Any) -> Any:
    """Resolve soda scan.

    Args:
        module (Any): Input module.

    Returns:
        Any: Computed result.
    """
    scan_cls = getattr(module, 'Scan', None)
    if scan_cls is not None:
        return scan_cls
    try:
        scan_module = importlib.import_module('soda.scan')
    except ImportError:
        return None
    return getattr(scan_module, 'Scan', None)


def _normalize_soda_checks(checks: Any) -> str:
    """Normalize soda checks.

    Args:
        checks (Any): Input checks.

    Returns:
        str: Computed result.

    Raises:
        TypeError: Raised when the operation fails.
    """
    if isinstance(checks, str):
        return checks
    if isinstance(checks, Sequence):
        lines = [str(item) for item in checks if item]
        return '\n'.join(lines)
    raise TypeError('soda checks must be a YAML string or a list of lines')
