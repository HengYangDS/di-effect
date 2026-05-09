"""JSON mapping artifact writers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Mapping
from typing import Optional
from typing import Tuple
from typing import Union

from di_effect_stdlib.config.loaders.formats.json.write import write_json_mapping
from di_effect_tooling.repo.runtime.artifacts.writing._payloads import _write_artifact_payload
from di_effect_tooling.repo.runtime.artifacts.writing._payloads import _write_output_payload
from di_effect_tooling.repo.runtime.artifacts.writing._payloads import _write_path_payload
from di_effect_tooling.repo.runtime.artifacts.writing.model import JsonWriteOptions
from di_effect_tooling.repo.runtime.artifacts.writing.options import json_write_kwargs
from di_effect_tooling.repo.runtime.artifacts.writing.options import resolve_json_write_options

# ============================================================================
# Public API
# ============================================================================


def write_json_mapping_artifact(
    artifact_dir: Optional[Path],
    filename: Union[str, Path],
    payload: Mapping[str, object],
    *,
    options: Optional[JsonWriteOptions] = None,
    **kwargs: object,
) -> Optional[Path]:
    """Write one JSON mapping artifact and return its path."""
    resolved_options = resolve_json_write_options(options=options, kwargs=kwargs)
    return _write_artifact_payload(
        artifact_dir,
        filename,
        payload,
        writer=write_json_mapping,
        **json_write_kwargs(resolved_options),
    )


def write_json_mapping_path(
    path: Union[str, Path],
    payload: Mapping[str, object],
    *,
    options: Optional[JsonWriteOptions] = None,
    **kwargs: object,
) -> Path:
    """Write one JSON mapping to one concrete path."""
    resolved_options = resolve_json_write_options(options=options, kwargs=kwargs)
    return _write_path_payload(
        path,
        payload,
        writer=write_json_mapping,
        **json_write_kwargs(resolved_options),
    )


def write_json_mapping_output(
    root: Path,
    output_path: Union[str, Path],
    payload: Mapping[str, object],
    *,
    options: Optional[JsonWriteOptions] = None,
    **kwargs: object,
) -> Path:
    """Write one JSON mapping artifact to a repo-local output path."""
    resolved_options = resolve_json_write_options(options=options, kwargs=kwargs)
    return _write_output_payload(
        root,
        output_path,
        payload,
        writer=write_json_mapping,
        **json_write_kwargs(resolved_options),
    )


def write_json_mapping_pair(
    latest_path: Path,
    archive_path: Path,
    payload: Mapping[str, object],
    *,
    options: Optional[JsonWriteOptions] = None,
    **kwargs: object,
) -> Tuple[Path, Path]:
    """Write one JSON mapping payload to latest and archive paths."""
    resolved_options = resolve_json_write_options(options=options, kwargs=kwargs)
    write_json_mapping_artifact(
        latest_path.parent, latest_path.name, payload, options=resolved_options
    )
    write_json_mapping_artifact(
        archive_path.parent,
        archive_path.name,
        payload,
        options=resolved_options,
    )
    return latest_path, archive_path
