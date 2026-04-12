"""TOML helpers for tests."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Any
from typing import Dict
from typing import Union

from di_effect_stdlib.config.loaders.files import load_toml_mapping
from di_effect_stdlib.config.loaders.files import parse_toml_mapping
from di_effect_stdlib.config.loaders.files import write_toml_mapping
from di_effect_stdlib.config.loaders.files import write_toml_text

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'load_toml_mapping_file',
    'parse_toml_mapping_text',
    'write_toml_mapping_file',
    'write_toml_mapping_text_file',
    'write_toml_text_file',
]

# ============================================================================
# Public API
# ============================================================================


def parse_toml_mapping_text(text: str) -> Dict[str, Any]:
    """Parse one TOML top-level mapping string for tests."""
    return parse_toml_mapping(text)


def write_toml_mapping_file(
    path: Union[str, Path],
    payload: Dict[str, Any],
    *,
    encoding: str = 'utf-8',
    ensure_parent: bool = False,
) -> None:
    """Write one TOML mapping file for tests."""
    write_toml_mapping(
        path,
        payload,
        encoding=encoding,
        ensure_parent=ensure_parent,
    )


def write_toml_mapping_text_file(
    path: Union[str, Path],
    text: str,
    *,
    encoding: str = 'utf-8',
    ensure_parent: bool = False,
) -> None:
    """Parse and write one TOML mapping fixture file for tests."""
    write_toml_mapping_file(
        path,
        parse_toml_mapping_text(text),
        encoding=encoding,
        ensure_parent=ensure_parent,
    )


def write_toml_text_file(
    path: Union[str, Path],
    text: str,
    *,
    encoding: str = 'utf-8',
    ensure_parent: bool = False,
) -> None:
    """Write one raw TOML text fixture file for tests."""
    write_toml_text(
        path,
        text,
        encoding=encoding,
        ensure_parent=ensure_parent,
    )


def load_toml_mapping_file(path: Union[str, Path], *, encoding: str = 'utf-8') -> Dict[str, Any]:
    """Load one TOML mapping file for tests."""
    return load_toml_mapping(path, encoding=encoding)
