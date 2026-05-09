"""TOML mapping helpers.

Responsibility: parse, load, and write top-level TOML mappings.
Usage: import directly from this module for TOML behavior.
Boundary: TOML mapping semantics only.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping as MappingABC
from pathlib import Path
from typing import Callable
from typing import Dict
from typing import Mapping
from typing import Optional
from typing import Union

from di_effect_compat.typing.dynamic import DynamicValue
from di_effect_compat.typing.dynamic import as_dynamic
from di_effect_core.constants import DEFAULT_ENCODING
from di_effect_core.optional.core import OptionalDependency
from di_effect_stdlib.dependencies import stdlib_optional_dependency
from di_effect_stdlib.io.text import read_text as read_text_path
from di_effect_stdlib.registry import DEPENDENCY_TOMLI_W

# ============================================================================
# Public API
# ============================================================================


def dump_toml_mapping(
    payload: Mapping[str, object],
    *,
    tomli_w_dependency: Optional[OptionalDependency] = None,
) -> str:
    """Serialize one top-level TOML mapping with canonical defaults."""
    active_tomli_w = _TOMLI_W if tomli_w_dependency is None else tomli_w_dependency
    tomli_w = active_tomli_w.require('dump_toml_mapping')
    return str(tomli_w.dumps(_require_mapping(payload, label='TOML payload')))


def write_toml_mapping(
    path: Union[str, Path],
    payload: Mapping[str, object],
    *,
    encoding: str = DEFAULT_ENCODING,
    newline: str = '\n',
    mode: str = 'w',
    ensure_parent: bool = False,
    dump_toml_mapping_fn: Optional[Callable[..., str]] = None,
) -> None:
    """Write one top-level TOML mapping with canonical file defaults."""
    render_mapping = dump_toml_mapping if dump_toml_mapping_fn is None else dump_toml_mapping_fn
    content = render_mapping(payload)
    if not content.endswith('\n'):
        content += '\n'
    _write_toml_text_file(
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
    _write_toml_text_file(
        path,
        content,
        encoding=encoding,
        newline=newline,
        mode=mode,
        ensure_parent=ensure_parent,
    )


def parse_toml_mapping(content: str, *, tomllib_module: DynamicValue = None) -> Dict[str, object]:
    """Parse TOML text into one top-level mapping."""
    active_tomllib = _TOMLLIB if tomllib_module is None else tomllib_module
    data = active_tomllib.loads(content)
    return _require_mapping(data, label='TOML document')


def load_toml_mapping(
    path: object,
    *,
    encoding: str = 'utf-8',
    errors: Optional[str] = None,
    parse_toml_mapping_fn: Optional[Callable[..., Dict[str, object]]] = None,
    read_text_fn: Optional[Callable[..., str]] = None,
) -> Dict[str, object]:
    """Load one TOML file into a top-level mapping."""
    parse_mapping = parse_toml_mapping if parse_toml_mapping_fn is None else parse_toml_mapping_fn
    read_text = read_text_path if read_text_fn is None else read_text_fn
    data = parse_mapping(read_text(path, encoding=encoding, errors=errors))
    return _require_mapping(data, label='TOML document')


def load_optional_toml_mapping(
    path: Union[str, Path],
    *,
    encoding: str = 'utf-8',
    errors: Optional[str] = None,
    load_toml_mapping_fn: Callable[..., Dict[str, object]] = load_toml_mapping,
) -> Dict[str, object]:
    """Load one TOML mapping file when present, otherwise return an empty mapping."""
    if not Path(path).is_file():
        return {}
    return load_toml_mapping_fn(path, encoding=encoding, errors=errors)


# ============================================================================
# Private Helpers
# ============================================================================


def _load_tomllib() -> DynamicValue:
    """Load the TOML parser through the python portability module at runtime."""
    compat_module = as_dynamic(__import__('di_effect_compat.packaging.toml', fromlist=['tomllib']))
    return compat_module.tomllib


def _require_mapping(payload: object, *, label: str) -> Dict[str, object]:
    """Return one mapping payload as a concrete dictionary."""
    if not isinstance(payload, MappingABC):
        raise TypeError(f'{label} must be a top-level table.')
    return {str(key): value for key, value in payload.items()}


def _write_toml_text_file(
    path: Union[str, Path],
    content: str,
    *,
    encoding: str,
    newline: str,
    mode: str,
    ensure_parent: bool,
) -> None:
    """Write TOML text without rejecting synthetic BOM fixtures on output."""
    file_path = Path(path)
    if ensure_parent:
        file_path.parent.mkdir(parents=True, exist_ok=True)
    normalized_mode = str(mode or '').strip() or 'w'
    append_mode = 'a' in normalized_mode and 'w' not in normalized_mode
    rendered_content = content if newline == '\n' else content.replace('\n', newline)
    payload = rendered_content.encode(encoding)
    if not append_mode:
        file_path.write_bytes(payload)
        return
    with file_path.open('ab') as handle:
        handle.write(payload)


# ============================================================================
# Module State
# ============================================================================

_TOMLI_W = stdlib_optional_dependency(DEPENDENCY_TOMLI_W)
_TOMLLIB = _load_tomllib()
