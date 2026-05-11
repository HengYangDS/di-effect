"""JSONL artifact appenders."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Any
from typing import Callable
from typing import Mapping
from typing import Optional
from typing import Union

from di_effect_stdlib.config.loaders.formats.jsonl.append import append_jsonl_mapping
from di_effect_tooling.repo.runtime.artifacts.loading import resolve_artifact_output_path

# ============================================================================
# Public API
# ============================================================================


def append_jsonl_mapping_path(
    path: Union[str, Path],
    payload: Mapping[str, object],
    *,
    ensure_ascii: bool = True,
    sort_keys: bool = True,
    default: Optional[Callable[[Any], Any]] = None,
    encoding: str = 'utf-8',
    ensure_parent: bool = True,
) -> Path:
    """Append one JSONL mapping row to one concrete path."""
    target = Path(path).resolve()
    append_jsonl_mapping(
        target,
        payload,
        ensure_ascii=ensure_ascii,
        sort_keys=sort_keys,
        default=default,
        encoding=encoding,
        ensure_parent=ensure_parent,
    )
    return target


def append_jsonl_mapping_output(
    root: Path,
    output_path: Union[str, Path],
    payload: Mapping[str, object],
    *,
    ensure_ascii: bool = True,
    sort_keys: bool = True,
    default: Optional[Callable[[Any], Any]] = None,
    encoding: str = 'utf-8',
    ensure_parent: bool = True,
) -> Path:
    """Append one JSONL mapping row to one repo-local output path."""
    target = resolve_artifact_output_path(root, output_path)
    append_jsonl_mapping(
        target,
        payload,
        ensure_ascii=ensure_ascii,
        sort_keys=sort_keys,
        default=default,
        encoding=encoding,
        ensure_parent=ensure_parent,
    )
    return target
