"""Request normalization for the policy step builder.

Responsibility: define the normalized step-builder request payload and coerce
positional or keyword callers into that shared shape.
Usage: import from the step-builder API or focused helpers that need the shared
request contract.
Boundary: request normalization only; no command construction, step assembly,
or execution.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Callable
from typing import Dict
from typing import List
from typing import Mapping
from typing import Optional
from typing import Tuple
from typing import cast

from di_effect_compat.runtime.attrs import frozen

# ============================================================================
# Types and Constants
# ============================================================================

_POLICY_STEP_REQUEST_FIELDS = (
    'changed_only',
    'base',
    'head',
    'root',
    'changed_files',
    'docs_scoped_files',
    'docs_changed_only',
    'mypy_changed_only',
    'cli_changed_only',
    'flags',
    'policy_mode',
    'mermaid_jobs',
    'mermaid_cache',
    'mermaid_config',
    'work_tracking_lock_strict_readiness',
    'active_scope_retired_terms_enabled',
    'planning_archive_candidate_queue_dry_run_enabled',
    'non_semantic_naming_enabled',
    'env_get',
    'env_get_bool_fn',
)

# ============================================================================
# Private Helpers
# ============================================================================


@frozen
class _PolicyStepBuildRequest:
    changed_only: bool
    base: Optional[str]
    head: Optional[str]
    root: Path
    changed_files: Optional[List[str]]
    docs_scoped_files: Optional[List[str]]
    docs_changed_only: bool
    mypy_changed_only: bool
    cli_changed_only: bool
    flags: Dict[str, bool]
    policy_mode: str
    mermaid_jobs: Optional[int]
    mermaid_cache: Optional[bool]
    mermaid_config: Optional[str]
    work_tracking_lock_strict_readiness: bool = False
    active_scope_retired_terms_enabled: bool = False
    planning_archive_candidate_queue_dry_run_enabled: bool = False
    non_semantic_naming_enabled: bool = False
    env_get: Optional[Callable[[str, Optional[str]], Optional[str]]] = None
    env_get_bool_fn: Optional[Callable[[str, bool], bool]] = None


def _resolve_policy_step_request(
    *,
    args: Tuple[object, ...],
    request: Optional[_PolicyStepBuildRequest],
    kwargs: Dict[str, object],
) -> _PolicyStepBuildRequest:
    if request is not None:
        if args or kwargs:
            raise TypeError('request, positional fields, and keyword fields are mutually exclusive')
        return request
    if args:
        if len(args) > len(_POLICY_STEP_REQUEST_FIELDS):
            raise TypeError('too many positional fields for _PolicyStepBuildRequest')
        payload = dict(zip(_POLICY_STEP_REQUEST_FIELDS, args))
        overlap = sorted(name for name in kwargs if name in payload)
        if overlap:
            message = 'duplicate policy-step request fields: {}'.format(', '.join(overlap))
            raise TypeError(message)
        payload.update(kwargs)
        return _build_policy_step_request(payload)
    return _build_policy_step_request(kwargs)


def _build_policy_step_request(payload: Mapping[str, object]) -> _PolicyStepBuildRequest:
    return _PolicyStepBuildRequest(
        changed_only=_required_bool(payload, 'changed_only'),
        base=_optional_str(payload, 'base'),
        head=_optional_str(payload, 'head'),
        root=_required_path(payload, 'root'),
        changed_files=_optional_str_list(payload, 'changed_files'),
        docs_scoped_files=_optional_str_list(payload, 'docs_scoped_files'),
        docs_changed_only=_required_bool(payload, 'docs_changed_only'),
        mypy_changed_only=_required_bool(payload, 'mypy_changed_only'),
        cli_changed_only=_required_bool(payload, 'cli_changed_only'),
        flags=_required_bool_flags(payload, 'flags'),
        policy_mode=_required_str(payload, 'policy_mode'),
        mermaid_jobs=_optional_int(payload, 'mermaid_jobs'),
        mermaid_cache=_optional_bool(payload, 'mermaid_cache'),
        mermaid_config=_optional_str(payload, 'mermaid_config'),
        work_tracking_lock_strict_readiness=_defaulted_bool(
            payload,
            'work_tracking_lock_strict_readiness',
            default=False,
        ),
        active_scope_retired_terms_enabled=_defaulted_bool(
            payload,
            'active_scope_retired_terms_enabled',
            default=False,
        ),
        planning_archive_candidate_queue_dry_run_enabled=_defaulted_bool(
            payload,
            'planning_archive_candidate_queue_dry_run_enabled',
            default=False,
        ),
        non_semantic_naming_enabled=_defaulted_bool(
            payload,
            'non_semantic_naming_enabled',
            default=False,
        ),
        env_get=_optional_env_get(payload, 'env_get'),
        env_get_bool_fn=_optional_env_get_bool(payload, 'env_get_bool_fn'),
    )


def _required_value(payload: Mapping[str, object], field: str) -> object:
    if field not in payload:
        raise TypeError(f'missing policy-step request field: {field}')
    return payload[field]


def _optional_value(payload: Mapping[str, object], field: str, default: object) -> object:
    if field not in payload:
        return default
    return payload[field]


def _type_error(field: str, expected: str, value: object) -> TypeError:
    value_type = type(value).__name__
    return TypeError(f'policy-step request field {field} must be {expected}; got {value_type}')


def _required_bool(payload: Mapping[str, object], field: str) -> bool:
    value = _required_value(payload, field)
    if isinstance(value, bool):
        return value
    raise _type_error(field, 'bool', value)


def _optional_bool(
    payload: Mapping[str, object],
    field: str,
    *,
    default: Optional[bool] = None,
) -> Optional[bool]:
    value = _optional_value(payload, field, default)
    if value is None or isinstance(value, bool):
        return value
    raise _type_error(field, 'bool or None', value)


def _defaulted_bool(payload: Mapping[str, object], field: str, *, default: bool) -> bool:
    value = _optional_bool(payload, field, default=default)
    if value is None:
        return default
    return value


def _required_str(payload: Mapping[str, object], field: str) -> str:
    value = _required_value(payload, field)
    if isinstance(value, str):
        return value
    raise _type_error(field, 'str', value)


def _optional_str(payload: Mapping[str, object], field: str) -> Optional[str]:
    value = _optional_value(payload, field, None)
    if value is None or isinstance(value, str):
        return value
    raise _type_error(field, 'str or None', value)


def _optional_int(payload: Mapping[str, object], field: str) -> Optional[int]:
    value = _optional_value(payload, field, None)
    if value is None:
        return None
    if isinstance(value, int) and not isinstance(value, bool):
        return value
    raise _type_error(field, 'int or None', value)


def _required_path(payload: Mapping[str, object], field: str) -> Path:
    value = _required_value(payload, field)
    if isinstance(value, Path):
        return value
    raise _type_error(field, 'Path', value)


def _optional_str_list(payload: Mapping[str, object], field: str) -> Optional[List[str]]:
    value = _optional_value(payload, field, None)
    if value is None:
        return None
    if isinstance(value, list):
        items: List[str] = []
        for item in value:
            if not isinstance(item, str):
                raise _type_error(field, 'list[str] or None', value)
            items.append(item)
        return items
    raise _type_error(field, 'list[str] or None', value)


def _required_bool_flags(payload: Mapping[str, object], field: str) -> Dict[str, bool]:
    value = _required_value(payload, field)
    if not isinstance(value, Mapping):
        raise _type_error(field, 'mapping[str, bool]', value)
    flags: Dict[str, bool] = {}
    for key, item in value.items():
        if not isinstance(key, str) or not isinstance(item, bool):
            raise _type_error(field, 'mapping[str, bool]', value)
        flags[key] = item
    return flags


def _optional_env_get(
    payload: Mapping[str, object],
    field: str,
) -> Optional[Callable[[str, Optional[str]], Optional[str]]]:
    value = _optional_value(payload, field, None)
    if value is None:
        return None
    if callable(value):
        return cast(Callable[[str, Optional[str]], Optional[str]], value)
    raise _type_error(field, 'callable or None', value)


def _optional_env_get_bool(
    payload: Mapping[str, object],
    field: str,
) -> Optional[Callable[[str, bool], bool]]:
    value = _optional_value(payload, field, None)
    if value is None:
        return None
    if callable(value):
        return cast(Callable[[str, bool], bool], value)
    raise _type_error(field, 'callable or None', value)
