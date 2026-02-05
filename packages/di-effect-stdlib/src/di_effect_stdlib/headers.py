"""Header normalization and extraction helpers."""

from typing import Any
from typing import Iterable
from typing import Mapping
from typing import Optional
from typing import Tuple

from di_effect_compat.constants import DEFAULT_ENCODING
from di_effect_core.normalize import normalize_non_empty_str
from di_effect_core.normalize import normalize_optional_str

__all__ = [
    'coerce_header_value',
    'find_header_value',
    'header_mapping_from',
    'iter_headers',
    'normalize_header_name',
]


def normalize_header_name(name: str) -> str:
    return normalize_non_empty_str(name, field='header', lower=True)


def coerce_header_value(value: Any, field: str) -> Optional[str]:
    if value is None:
        return None
    if isinstance(value, bytes):
        value = value.decode(DEFAULT_ENCODING)
    if not isinstance(value, str):
        raise TypeError(f'{field} header must be str or bytes')
    return normalize_optional_str(value, field=field)


def iter_headers(headers: Optional[Mapping[object, Any]]) -> Iterable[Tuple[object, Any]]:
    if not headers:
        return []
    return list(headers.items())


def find_header_value(headers: Optional[Mapping[object, Any]], name: str) -> Optional[Any]:
    normalized = normalize_header_name(name)
    for key, value in iter_headers(headers):
        if isinstance(key, bytes):
            key = key.decode(DEFAULT_ENCODING)
        if isinstance(key, str) and key.lower() == normalized:
            return value
    return None


def header_mapping_from(headers: Any) -> Optional[Mapping[object, Any]]:
    if not headers:
        return None
    if isinstance(headers, Mapping):
        return headers
    try:
        return dict(headers)
    except Exception:
        return None
