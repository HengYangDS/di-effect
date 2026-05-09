"""External data-quality engine adapters.

Responsibility: Implement runtime adapters for external data-quality engines.
Usage: Use to bridge Great Expectations and Soda Core into canonical quality flows.
Boundary: No orchestration or lifecycle management beyond the adapter surface.
"""

# ============================================================================
# Imports
# ============================================================================

import importlib
from collections.abc import Iterable as IterableABC
from collections.abc import Mapping as MappingABC
from collections.abc import Sequence as SequenceABC
from typing import Callable
from typing import Iterable
from typing import List
from typing import Mapping
from typing import Optional

from di_effect_compat.typing.dynamic import as_dynamic
from di_effect_core.diagnostics.validation import ValidationReport
from di_effect_core.diagnostics.validation import issue
from di_effect_core.normalize.projection.mapping import mapping_payload
from di_effect_core.optional.core import require_callable
from di_effect_data.quality.definitions import DataQualityCheck
from di_effect_data.quality.definitions import run_quality_checks
from di_effect_data.quality.integrations.dependencies import quality_optional_dependency
from di_effect_data.quality.integrations.dependencies import require_quality_dependency
from di_effect_data.quality.integrations.registry import INTEGRATION_GREAT_EXPECTATIONS
from di_effect_data.quality.integrations.registry import INTEGRATION_SODA
from di_effect_data.runtime.integrations.dependencies import data_runtime_optional_dependency
from di_effect_data.runtime.integrations.registry import DEPENDENCY_PANDAS

# ============================================================================
# Types and Constants
# ============================================================================

_PANDAS = data_runtime_optional_dependency(DEPENDENCY_PANDAS)
_GREAT_EXPECTATIONS = quality_optional_dependency(INTEGRATION_GREAT_EXPECTATIONS)
_SODA_CORE = quality_optional_dependency(INTEGRATION_SODA)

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
    ge_module: Optional[object] = None,
    pandas_module: Optional[object] = None,
) -> ValidationReport:
    """Run Great Expectations expectations against data."""
    module = require_quality_dependency(
        INTEGRATION_GREAT_EXPECTATIONS,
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
        kwargs_map = mapping_payload(raw_kwargs)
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
        success = bool(result.get('success')) if isinstance(result, MappingABC) else bool(result)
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
    data: object,
    checks: object,
    *,
    soda_module: Optional[object] = None,
    pandas_module: Optional[object] = None,
    dataset_name: str = 'dataset',
    data_source: str = 'pandas',
) -> ValidationReport:
    """Run Soda Core checks against data."""
    module = require_quality_dependency(
        INTEGRATION_SODA,
        feature='soda',
        label='soda-core-pandas-dask',
        module=soda_module,
    )
    scan_cls = _resolve_soda_scan(module)
    if scan_cls is None:
        raise AttributeError('Soda Scan class not found')
    dataframe = _ensure_dataframe(data, pandas_module=pandas_module)
    scan = scan_cls()

    set_data_source_name = getattr(scan, 'set_data_source_name', None)
    if callable(set_data_source_name):
        set_data_source_name(data_source)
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

    execute = require_callable(
        getattr(scan, 'execute', None), message='Soda scan execute not found'
    )
    execute()
    results = None
    get_scan_results = getattr(scan, 'get_scan_results', None)
    if callable(get_scan_results):
        results = get_scan_results()
    else:
        results = getattr(scan, 'scan_results', None)

    issues = []
    if isinstance(results, MappingABC):
        checks_result = results.get('checks')
        if isinstance(checks_result, list):
            for item in checks_result:
                if not isinstance(item, MappingABC):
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


def _ensure_dataframe(data: object, *, pandas_module: Optional[object]) -> object:
    """Ensure dataframe."""
    pandas = _PANDAS.require('pandas') if pandas_module is None else as_dynamic(pandas_module)
    dataframe_type = getattr(pandas, 'DataFrame', None)
    if isinstance(dataframe_type, type) and isinstance(data, dataframe_type):
        return data
    dataframe_factory = require_callable(dataframe_type, message='pandas DataFrame not found')
    rows = (
        list(data)
        if isinstance(data, IterableABC)
        and not isinstance(data, (str, bytes, bytearray, MappingABC))
        else [data]
    )
    return dataframe_factory(rows)


def _resolve_ge_dataset(module: object, dataframe: object) -> object:
    """Resolve ge dataset."""
    factory = getattr(module, 'from_pandas', None)
    if callable(factory):
        return factory(dataframe)
    dataset_module = getattr(module, 'dataset', None)
    if dataset_module is not None:
        dataset_cls = getattr(dataset_module, 'PandasDataset', None)
        if dataset_cls is not None:
            return require_callable(
                dataset_cls,
                message='Great Expectations pandas dataset class not found',
            )(dataframe)
    raise AttributeError('Great Expectations pandas dataset factory not found')


def _normalize_expectations(
    expectations: Iterable[Mapping[str, object]],
) -> List[Mapping[str, object]]:
    """Normalize expectations."""
    normalized: List[Mapping[str, object]] = []
    for item in expectations:
        if isinstance(item, MappingABC):
            normalized.append(mapping_payload(item))
    return normalized


def _resolve_soda_scan(module: object) -> Optional[Callable[..., object]]:
    """Resolve soda scan."""
    scan_cls = getattr(module, 'Scan', None)
    if callable(scan_cls):
        return scan_cls
    try:
        scan_module = importlib.import_module('soda.scan')
    except ImportError:
        return None
    scan_cls = getattr(scan_module, 'Scan', None)
    return scan_cls if callable(scan_cls) else None


def _normalize_soda_checks(checks: object) -> str:
    """Normalize soda checks."""
    if isinstance(checks, str):
        return checks
    if isinstance(checks, SequenceABC):
        lines = [str(item) for item in checks if item]
        return '\n'.join(lines)
    raise TypeError('soda checks must be a YAML string or a list of lines')
