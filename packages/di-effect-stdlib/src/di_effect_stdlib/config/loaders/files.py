"""File-based config document helpers.

Responsibility: Load and persist configuration documents so file boundaries stay consistent.
Usage: Use to parse or write JSON, JSONL, TOML, and .env files.
Boundary: No merge policy, schema enforcement, or precedence rules.
"""

# ============================================================================
# Imports
# ============================================================================

import builtins
import json
from pathlib import Path
from typing import Any
from typing import Callable
from typing import Dict
from typing import Iterable
from typing import Iterator
from typing import Mapping
from typing import Optional
from typing import Tuple
from typing import Union
from typing import cast

from di_effect_compat.toml import tomllib
from di_effect_core.constants import DEFAULT_ENCODING
from di_effect_core.exceptions.config import ConfigError
from di_effect_core.optional.core import optional
from di_effect_core.optional.core import optional_available
from di_effect_stdlib.io.text import read_lines
from di_effect_stdlib.io.text import read_text

# ============================================================================
# Dependency Guard
# ============================================================================

_DOTENV = optional('python-dotenv', import_path='dotenv')
_TOMLI_W = optional('tomli-w', import_path='tomli_w')

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'append_jsonl_document',
    'append_jsonl_mapping',
    'dump_json_document',
    'dump_json_mapping',
    'dump_toml_mapping',
    'jsonl_document_line',
    'jsonl_mapping_line',
    'load_env_file_fallback',
    'load_env_file',
    'load_json_document',
    'load_jsonl_documents',
    'load_jsonl_mappings',
    'load_json_mapping',
    'load_optional_jsonl_mappings',
    'load_optional_json_mapping',
    'load_optional_toml_mapping',
    'load_toml_file',
    'parse_json_document',
    'parse_jsonl_documents',
    'parse_jsonl_mappings',
    'parse_json_mapping',
    'load_toml_mapping',
    'parse_toml_mapping',
    'write_toml_text',
    'write_toml_mapping',
    'write_json_document',
    'write_json_mapping',
]

# ============================================================================
# Public API
# ============================================================================


def parse_json_document(content: str) -> Any:
    """Parse JSON text into one JSON document value.

    Args:
        content (str): JSON document text.

    Returns:
        Any: Parsed JSON value.

    Raises:
        ValueError: If JSON parsing fails.
    """
    return json.loads(content)


def parse_json_mapping(content: str) -> Dict[str, Any]:
    """Parse JSON text into one top-level mapping.

    Args:
        content (str): JSON document text.

    Returns:
        Dict[str, Any]: Parsed JSON mapping.

    Raises:
        ValueError: If JSON parsing fails.
        TypeError: If the JSON root is not a mapping.
    """
    data = parse_json_document(content)
    if not isinstance(data, Mapping):
        raise TypeError('JSON documents must parse to a top-level object.')
    return dict(data)


def load_json_document(
    path: Any,
    *,
    encoding: str = 'utf-8',
    errors: Optional[str] = None,
) -> Any:
    """Load one JSON file into one JSON document value.

    Args:
        path (Union[str, Path]): File path to read.
        encoding (str): Text encoding used to decode the file.
        errors (Optional[str]): Text decode error strategy.

    Returns:
        Any: Parsed JSON value.

    Raises:
        OSError: If the file cannot be read.
        UnicodeDecodeError: If decoding fails.
        ValueError: If JSON parsing fails.
    """
    return parse_json_document(read_text(path, encoding=encoding, errors=errors))


def load_json_mapping(
    path: Any,
    *,
    encoding: str = 'utf-8',
    errors: Optional[str] = None,
) -> Dict[str, Any]:
    """Load one JSON file into a top-level mapping.

    Args:
        path (Union[str, Path]): File path to read.
        encoding (str): Text encoding used to decode the file.
        errors (Optional[str]): Text decode error strategy.

    Returns:
        Dict[str, Any]: Parsed JSON mapping.

    Raises:
        OSError: If the file cannot be read.
        UnicodeDecodeError: If decoding fails.
        ValueError: If JSON parsing fails.
        TypeError: If the JSON root is not a mapping.
    """
    data = load_json_document(path, encoding=encoding, errors=errors)
    if not isinstance(data, Mapping):
        raise TypeError('JSON documents must parse to a top-level object.')
    return dict(data)


def load_optional_json_mapping(
    path: Union[str, Path],
    *,
    encoding: str = 'utf-8',
    errors: Optional[str] = None,
) -> Dict[str, Any]:
    """Load one JSON file when present, otherwise return an empty mapping.

    Args:
        path (Union[str, Path]): File path to read.
        encoding (str): Text encoding used to decode the file.
        errors (Optional[str]): Text decode error strategy.

    Returns:
        Dict[str, Any]: Parsed JSON mapping, or ``{}`` when the file is absent.
    """
    if not Path(path).is_file():
        return {}
    return load_json_mapping(path, encoding=encoding, errors=errors)


def parse_jsonl_documents(
    content: str,
    *,
    skip_invalid: bool = False,
) -> list[Any]:
    """Parse JSONL text into a list of JSON document values.

    Args:
        content (str): JSONL document text.
        skip_invalid (bool): Skip invalid JSON lines when ``True``.

    Returns:
        list[Any]: Parsed JSON document values.

    Raises:
        ValueError: If JSON parsing fails and ``skip_invalid`` is ``False``.
    """
    return [
        payload
        for _line_no, payload in _iter_jsonl_document_rows(
            content.splitlines(),
            skip_invalid=skip_invalid,
        )
    ]


def parse_jsonl_mappings(
    content: str,
    *,
    skip_invalid: bool = False,
) -> list[Dict[str, Any]]:
    """Parse JSONL text into a list of top-level mappings.

    Args:
        content (str): JSONL document text.
        skip_invalid (bool): Skip invalid/non-mapping lines when ``True``.

    Returns:
        list[Dict[str, Any]]: Parsed JSON mapping rows.

    Raises:
        ValueError: If JSON parsing fails and ``skip_invalid`` is ``False``.
        TypeError: If a parsed line is not a mapping and ``skip_invalid`` is ``False``.
    """
    return [
        payload
        for _line_no, payload in _iter_jsonl_mapping_rows(
            content.splitlines(),
            skip_invalid=skip_invalid,
        )
    ]


def load_jsonl_documents(
    path: Any,
    *,
    encoding: str = 'utf-8',
    errors: Optional[str] = None,
    skip_invalid: bool = False,
) -> list[Any]:
    """Load one JSONL file into a list of JSON document values.

    Args:
        path (Union[str, Path]): File path to read.
        encoding (str): Text encoding used to decode the file.
        errors (Optional[str]): Text decode error strategy.
        skip_invalid (bool): Skip invalid JSON lines when ``True``.

    Returns:
        list[Any]: Parsed JSON document values.

    Raises:
        OSError: If the file cannot be read.
        UnicodeDecodeError: If decoding fails.
        ValueError: If JSON parsing fails and ``skip_invalid`` is ``False``.
    """
    return [
        payload
        for _line_no, payload in _iter_jsonl_document_rows(
            read_lines(path, encoding=encoding, errors=errors),
            skip_invalid=skip_invalid,
        )
    ]


def load_jsonl_mappings(
    path: Any,
    *,
    encoding: str = 'utf-8',
    errors: Optional[str] = None,
    skip_invalid: bool = False,
) -> list[Dict[str, Any]]:
    """Load one JSONL file into a list of top-level mappings.

    Args:
        path (Union[str, Path]): File path to read.
        encoding (str): Text encoding used to decode the file.
        errors (Optional[str]): Text decode error strategy.
        skip_invalid (bool): Skip invalid/non-mapping lines when ``True``.

    Returns:
        list[Dict[str, Any]]: Parsed JSON mapping rows.

    Raises:
        OSError: If the file cannot be read.
        UnicodeDecodeError: If decoding fails.
        ValueError: If JSON parsing fails and ``skip_invalid`` is ``False``.
        TypeError: If a parsed line is not a mapping and ``skip_invalid`` is ``False``.
    """
    return [
        payload
        for _line_no, payload in _iter_jsonl_mapping_rows(
            read_lines(path, encoding=encoding, errors=errors),
            skip_invalid=skip_invalid,
        )
    ]


def load_optional_jsonl_mappings(
    path: Union[str, Path],
    *,
    encoding: str = 'utf-8',
    errors: Optional[str] = None,
    skip_invalid: bool = False,
) -> list[Dict[str, Any]]:
    """Load one JSONL file when present, otherwise return an empty list.

    Args:
        path (Union[str, Path]): File path to read.
        encoding (str): Text encoding used to decode the file.
        errors (Optional[str]): Text decode error strategy.
        skip_invalid (bool): Skip invalid/non-mapping lines when ``True``.

    Returns:
        list[Dict[str, Any]]: Parsed JSON mapping rows, or ``[]`` when absent.
    """
    if not Path(path).is_file():
        return []
    return load_jsonl_mappings(path, encoding=encoding, errors=errors, skip_invalid=skip_invalid)


def dump_json_document(
    payload: Any,
    *,
    indent: Optional[int] = 2,
    ensure_ascii: bool = True,
    sort_keys: bool = False,
    default: Optional[Callable[[Any], Any]] = None,
) -> str:
    """Serialize one JSON document with canonical file-boundary defaults.

    Args:
        payload (Any): JSON-serializable value.
        indent (Optional[int]): Indentation level, or ``None`` for compact output.
        ensure_ascii (bool): Escape non-ASCII code points when ``True``.
        sort_keys (bool): Sort mapping keys when ``True``.
        default (Optional[Callable[[Any], Any]]): Fallback encoder for non-JSON-native values.

    Returns:
        str: Serialized JSON document text.
    """
    return json.dumps(
        payload,
        ensure_ascii=ensure_ascii,
        indent=indent,
        sort_keys=sort_keys,
        default=default,
        separators=(',', ':') if indent is None else None,
    )


def dump_json_mapping(
    payload: Mapping[str, Any],
    *,
    indent: Optional[int] = 2,
    ensure_ascii: bool = True,
    sort_keys: bool = True,
    default: Optional[Callable[[Any], Any]] = None,
) -> str:
    """Serialize one top-level JSON mapping with canonical defaults.

    Args:
        payload (Mapping[str, Any]): Mapping payload to serialize.
        indent (Optional[int]): Indentation level, or ``None`` for compact output.
        ensure_ascii (bool): Escape non-ASCII code points when ``True``.
        sort_keys (bool): Sort mapping keys when ``True``.
        default (Optional[Callable[[Any], Any]]): Fallback encoder for non-JSON-native values.

    Returns:
        str: Serialized JSON mapping text.
    """
    return dump_json_document(
        _require_mapping(payload, label='JSON payload'),
        indent=indent,
        ensure_ascii=ensure_ascii,
        sort_keys=sort_keys,
        default=default,
    )


def jsonl_document_line(
    payload: Any,
    *,
    ensure_ascii: bool = True,
    sort_keys: bool = False,
    default: Optional[Callable[[Any], Any]] = None,
) -> str:
    """Return one compact JSONL document line with a trailing newline."""
    return (
        dump_json_document(
            payload,
            indent=None,
            ensure_ascii=ensure_ascii,
            sort_keys=sort_keys,
            default=default,
        )
        + '\n'
    )


def jsonl_mapping_line(
    payload: Mapping[str, Any],
    *,
    ensure_ascii: bool = True,
    sort_keys: bool = True,
    default: Optional[Callable[[Any], Any]] = None,
) -> str:
    """Return one compact JSONL mapping line with a trailing newline."""
    return (
        dump_json_mapping(
            payload,
            indent=None,
            ensure_ascii=ensure_ascii,
            sort_keys=sort_keys,
            default=default,
        )
        + '\n'
    )


def dump_toml_mapping(payload: Mapping[str, Any]) -> str:
    """Serialize one top-level TOML mapping with canonical defaults."""
    tomli_w = _TOMLI_W.require('dump_toml_mapping')
    return cast(str, tomli_w.dumps(_require_mapping(payload, label='TOML payload')))


def write_json_document(
    path: Union[str, Path],
    payload: Any,
    *,
    indent: Optional[int] = 2,
    ensure_ascii: bool = True,
    sort_keys: bool = False,
    default: Optional[Callable[[Any], Any]] = None,
    encoding: str = DEFAULT_ENCODING,
    newline: str = '\n',
    mode: str = 'w',
    ensure_parent: bool = False,
) -> None:
    """Write one JSON document with a trailing newline."""
    _write_text_file(
        path,
        dump_json_document(
            payload,
            indent=indent,
            ensure_ascii=ensure_ascii,
            sort_keys=sort_keys,
            default=default,
        )
        + '\n',
        encoding=encoding,
        newline=newline,
        mode=mode,
        ensure_parent=ensure_parent,
    )


def write_json_mapping(
    path: Union[str, Path],
    payload: Mapping[str, Any],
    *,
    indent: Optional[int] = 2,
    ensure_ascii: bool = True,
    sort_keys: bool = True,
    default: Optional[Callable[[Any], Any]] = None,
    encoding: str = DEFAULT_ENCODING,
    newline: str = '\n',
    mode: str = 'w',
    ensure_parent: bool = False,
) -> None:
    """Write one top-level JSON mapping with a trailing newline."""
    _write_text_file(
        path,
        dump_json_mapping(
            payload,
            indent=indent,
            ensure_ascii=ensure_ascii,
            sort_keys=sort_keys,
            default=default,
        )
        + '\n',
        encoding=encoding,
        newline=newline,
        mode=mode,
        ensure_parent=ensure_parent,
    )


def write_toml_mapping(
    path: Union[str, Path],
    payload: Mapping[str, Any],
    *,
    encoding: str = DEFAULT_ENCODING,
    newline: str = '\n',
    mode: str = 'w',
    ensure_parent: bool = False,
) -> None:
    """Write one top-level TOML mapping with canonical file defaults."""
    content = dump_toml_mapping(payload)
    if not content.endswith('\n'):
        content += '\n'
    _write_text_file(
        path,
        content,
        encoding=encoding,
        newline=newline,
        mode=mode,
        ensure_parent=ensure_parent,
    )


def write_toml_text(
    path: Union[str, Path],
    content: str,
    *,
    encoding: str = DEFAULT_ENCODING,
    newline: str = '\n',
    mode: str = 'w',
    ensure_parent: bool = False,
) -> None:
    """Write TOML text when callers must preserve comments or curated layout."""
    _write_text_file(
        path,
        content,
        encoding=encoding,
        newline=newline,
        mode=mode,
        ensure_parent=ensure_parent,
    )


def append_jsonl_document(
    path: Union[str, Path],
    payload: Any,
    *,
    ensure_ascii: bool = True,
    sort_keys: bool = False,
    default: Optional[Callable[[Any], Any]] = None,
    encoding: str = DEFAULT_ENCODING,
    ensure_parent: bool = False,
) -> None:
    """Append one JSON document row to a JSONL file."""
    _write_text_file(
        path,
        jsonl_document_line(
            payload,
            ensure_ascii=ensure_ascii,
            sort_keys=sort_keys,
            default=default,
        ),
        encoding=encoding,
        newline='\n',
        mode='a',
        ensure_parent=ensure_parent,
    )


def append_jsonl_mapping(
    path: Union[str, Path],
    payload: Mapping[str, Any],
    *,
    ensure_ascii: bool = True,
    sort_keys: bool = True,
    default: Optional[Callable[[Any], Any]] = None,
    encoding: str = DEFAULT_ENCODING,
    ensure_parent: bool = False,
) -> None:
    """Append one top-level mapping row to a JSONL file."""
    _write_text_file(
        path,
        jsonl_mapping_line(
            payload,
            ensure_ascii=ensure_ascii,
            sort_keys=sort_keys,
            default=default,
        ),
        encoding=encoding,
        newline='\n',
        mode='a',
        ensure_parent=ensure_parent,
    )


def load_toml_file(path: str) -> Dict[str, Any]:
    """Load a TOML config file into a mapping.

    Args:
        path (str): File path to read.

    Returns:
        Dict[str, Any]: Dictionary of config values.
    """
    try:
        return load_toml_mapping(path, encoding='utf-8')
    except OSError as exc:
        raise ConfigError('Failed to read TOML config file', path=path) from exc
    except TypeError as exc:
        raise ConfigError('TOML config must be a mapping', path=path) from exc
    except (UnicodeDecodeError, ValueError) as exc:
        raise ConfigError('Failed to parse TOML config file', path=path) from exc


def parse_toml_mapping(content: str) -> Dict[str, Any]:
    """Parse TOML text into one top-level mapping.

    Args:
        content (str): TOML document text.

    Returns:
        Dict[str, Any]: Parsed TOML mapping.

    Raises:
        ValueError: If TOML parsing fails.
        TypeError: If the TOML root is not a mapping.
    """
    data = tomllib.loads(content)
    if not isinstance(data, Mapping):
        raise TypeError('TOML documents must parse to a top-level table.')
    return dict(data)


def load_toml_mapping(
    path: Any,
    *,
    encoding: str = 'utf-8',
    errors: Optional[str] = None,
) -> Dict[str, Any]:
    """Load one TOML file into a top-level mapping.

    Args:
        path (Union[str, Path]): File path to read.
        encoding (str): Text encoding used to decode the file.
        errors (Optional[str]): Text decode error strategy.

    Returns:
        Dict[str, Any]: Parsed TOML mapping.

    Raises:
        OSError: If the file cannot be read.
        UnicodeDecodeError: If decoding fails.
        ValueError: If TOML parsing fails.
        TypeError: If the TOML root is not a mapping.
    """
    return parse_toml_mapping(read_text(path, encoding=encoding, errors=errors))


def load_optional_toml_mapping(
    path: Union[str, Path],
    *,
    encoding: str = 'utf-8',
    errors: Optional[str] = None,
) -> Dict[str, Any]:
    """Load one TOML file when present, otherwise return an empty mapping.

    Args:
        path (Union[str, Path]): File path to read.
        encoding (str): Text encoding used to decode the file.
        errors (Optional[str]): Text decode error strategy.

    Returns:
        Dict[str, Any]: Parsed TOML mapping, or ``{}`` when the file is absent.
    """
    if not Path(path).is_file():
        return {}
    return load_toml_mapping(path, encoding=encoding, errors=errors)


def load_env_file(path: str) -> Dict[str, str]:
    """Load a .env file into a mapping (requires python-dotenv).

    Args:
        path (str): File path to read.

    Returns:
        Dict[str, str]: Dictionary of environment values.

    Raises:
        _ConfigError: Raised when the operation fails.
    """
    if not optional_available(_DOTENV):
        raise ConfigError(
            'python-dotenv is required to load .env files',
            path=path,
            dependency='python-dotenv',
        )
    try:
        dotenv = _DOTENV.require('load_env_file')
        values = dotenv.dotenv_values(path)
    except OSError as exc:
        raise ConfigError('Failed to read .env file', path=path) from exc
    except (AttributeError, RuntimeError, TypeError, ValueError) as exc:
        raise ConfigError('Failed to parse .env file', path=path) from exc
    return {k: v for k, v in values.items() if k}


def load_env_file_fallback(path: str) -> Dict[str, str]:
    """Load a .env file with a minimal fallback parser.

    Args:
        path (str): File path to read.

    Returns:
        Dict[str, str]: Dictionary of environment values.

    Raises:
        _ConfigError: Raised when the operation fails.
    """
    try:
        return load_env_file(path)
    except ConfigError as exc:
        if exc.context.get('dependency') == 'python-dotenv':
            return _parse_env_fallback(path)
        raise


# ============================================================================
# Private Helpers
# ============================================================================


def _open_file(*args: Any, **kwargs: Any) -> Any:
    """Delegate file opening to builtins for monkeypatch compatibility.

    Args:
        *args (Any): Positional arguments forwarded to ``builtins.open``.
        **kwargs (Any): Keyword arguments forwarded to ``builtins.open``.

    Returns:
        Any: File handle returned by ``builtins.open``.
    """
    opener = cast(Callable[..., Any], builtins.open)
    return opener(*args, **kwargs)


def _require_mapping(payload: object, *, label: str) -> Dict[str, Any]:
    """Return one mapping payload as a concrete dictionary."""
    if not isinstance(payload, Mapping):
        message = '{0} must be a top-level object.'.format(label)
        raise TypeError(message)
    return dict(payload)


def _write_text_file(
    path: Union[str, Path],
    content: str,
    *,
    encoding: str,
    newline: str,
    mode: str,
    ensure_parent: bool,
) -> None:
    """Write one text payload using consistent file defaults."""
    file_path = Path(path)
    if ensure_parent:
        file_path.parent.mkdir(parents=True, exist_ok=True)
    with _open_file(file_path, mode, encoding=encoding, newline=newline) as handle:
        handle.write(content)


def _iter_jsonl_non_empty_lines(lines: Iterable[str]) -> Iterator[Tuple[int, str]]:
    """Yield stripped non-empty JSONL lines with line numbers."""
    for line_no, raw_line in enumerate(lines, start=1):
        line = str(raw_line or '').strip()
        if not line:
            continue
        yield line_no, line


def _iter_jsonl_document_rows(
    lines: Iterable[str],
    *,
    skip_invalid: bool,
) -> Iterator[Tuple[int, Any]]:
    """Yield parsed JSONL documents with stable line numbers."""
    for line_no, line in _iter_jsonl_non_empty_lines(lines):
        try:
            payload = parse_json_document(line)
        except ValueError as exc:
            if skip_invalid:
                continue
            message = 'Invalid JSONL document at line {0}.'.format(line_no)
            raise ValueError(message) from exc
        yield line_no, payload


def _iter_jsonl_mapping_rows(
    lines: Iterable[str],
    *,
    skip_invalid: bool,
) -> Iterator[Tuple[int, Dict[str, Any]]]:
    """Yield parsed JSONL mapping rows with stable line numbers."""
    for line_no, payload in _iter_jsonl_document_rows(lines, skip_invalid=skip_invalid):
        if not isinstance(payload, Mapping):
            if skip_invalid:
                continue
            message = 'JSONL documents must parse to a top-level object at line {0}.'.format(
                line_no
            )
            raise TypeError(message)
        yield line_no, dict(payload)


def _parse_env_fallback(path: str) -> Dict[str, str]:
    """Parse a .env file using a minimal parser.

    Args:
        path (str): Filesystem path.

    Returns:
        Dict[str, str]: Computed result.

    Raises:
        _ConfigError: Raised when the operation fails.
    """
    values: Dict[str, str] = {}
    try:
        with _open_file(path, 'r', encoding=DEFAULT_ENCODING) as handle:
            lines = handle.read().splitlines()
    except FileNotFoundError:
        return values
    except OSError as exc:
        raise ConfigError('Failed to read .env file', path=path) from exc

    for raw in lines:
        line = raw.strip()
        if not line or line.startswith('#') or '=' not in line:
            continue
        key, value = line.split('=', 1)
        key = key.strip()
        if not key:
            continue
        value = value.strip()
        if value and value[0] == value[-1] and value[0] in ('"', "'"):
            value = value[1:-1]
        values[key] = value
    return values


# ============================================================================
# Module State
# ============================================================================

globals()['open'] = _open_file
