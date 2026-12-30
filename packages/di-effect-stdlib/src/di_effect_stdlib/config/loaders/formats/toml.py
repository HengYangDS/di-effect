"""TOML mapping helpers.

Responsibility: write top-level TOML mappings; read TOML with the standard `tomllib`.
Usage: import directly from this module for TOML behavior.
Boundary: TOML mapping semantics only.
"""

# ============================================================================
# Imports
# ============================================================================

import os
import tempfile
from collections.abc import Callable
from collections.abc import Mapping
from collections.abc import Mapping as MappingABC
from pathlib import Path

from di_effect_core.constants import DEFAULT_ENCODING
from di_effect_core.optional.core import OptionalDependency
from di_effect_stdlib.dependencies import stdlib_optional_dependency
from di_effect_stdlib.registry import DEPENDENCY_TOMLI_W

# ============================================================================
# Public API
# ============================================================================


def dump_toml_mapping(
    payload: Mapping[str, object],
    *,
    tomli_w_dependency: OptionalDependency | None = None,
) -> str:
    """Serialize one top-level TOML mapping with canonical defaults."""
    active_tomli_w = _TOMLI_W if tomli_w_dependency is None else tomli_w_dependency
    tomli_w = active_tomli_w.require("dump_toml_mapping")
    return str(tomli_w.dumps(_require_mapping(payload, label="TOML payload")))


def write_toml_mapping(
    path: str | Path,
    payload: Mapping[str, object],
    *,
    encoding: str = DEFAULT_ENCODING,
    newline: str = "\n",
    mode: str = "w",
    ensure_parent: bool = False,
    dump_toml_mapping_fn: Callable[..., str] | None = None,
) -> None:
    """Write one top-level TOML mapping with canonical file defaults."""
    render_mapping = dump_toml_mapping if dump_toml_mapping_fn is None else dump_toml_mapping_fn
    content = render_mapping(payload)
    if not content.endswith("\n"):
        content += "\n"
    _write_toml_text_file(
        path,
        content,
        encoding=encoding,
        newline=newline,
        mode=mode,
        ensure_parent=ensure_parent,
    )


def write_toml_text(
    path: str | Path,
    content: str,
    *,
    encoding: str = DEFAULT_ENCODING,
    newline: str = "\n",
    mode: str = "w",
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


# ============================================================================
# Private Helpers
# ============================================================================


def _require_mapping(payload: object, *, label: str) -> dict[str, object]:
    """Return one mapping payload as a concrete dictionary."""
    if not isinstance(payload, MappingABC):
        raise TypeError(f"{label} must be a top-level table.")
    return {str(key): value for key, value in payload.items()}


def _write_toml_text_file(
    path: str | Path,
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
    normalized_mode = str(mode or "").strip() or "w"
    append_mode = "a" in normalized_mode and "w" not in normalized_mode
    rendered_content = content if newline == "\n" else content.replace("\n", newline)
    payload = rendered_content.encode(encoding)
    if not append_mode:
        descriptor, temporary_name = tempfile.mkstemp(
            dir=str(file_path.parent), prefix=f".{file_path.name}.", suffix=".tmp"
        )
        temporary_path = Path(temporary_name)
        try:
            with os.fdopen(descriptor, "wb") as handle:
                handle.write(payload)
                handle.flush()
                os.fsync(handle.fileno())
            temporary_path.replace(file_path)
        except BaseException:
            temporary_path.unlink(missing_ok=True)
            raise
        return
    with file_path.open("ab") as handle:
        handle.write(payload)


# ============================================================================
# Module State
# ============================================================================

_TOMLI_W = stdlib_optional_dependency(DEPENDENCY_TOMLI_W)
