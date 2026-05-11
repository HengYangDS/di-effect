"""JSON document artifact writers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Optional
from typing import Tuple
from typing import Union

from di_effect_stdlib.config.loaders.formats.json.write import write_json_document
from di_effect_tooling.repo.runtime.artifacts.writing._payloads import _write_artifact_payload
from di_effect_tooling.repo.runtime.artifacts.writing._payloads import _write_output_payload
from di_effect_tooling.repo.runtime.artifacts.writing._payloads import _write_path_payload
from di_effect_tooling.repo.runtime.artifacts.writing.model import JsonWriteOptions
from di_effect_tooling.repo.runtime.artifacts.writing.options import json_write_kwargs
from di_effect_tooling.repo.runtime.artifacts.writing.options import resolve_document_pair_options
from di_effect_tooling.repo.runtime.artifacts.writing.options import resolve_json_write_options
from di_effect_tooling.repo.runtime.artifacts.writing.text import write_text_output
from di_effect_tooling.repo.runtime.artifacts.writing.text import write_text_path

# ============================================================================
# Public API
# ============================================================================


def write_json_document_artifact(
    artifact_dir: Optional[Path],
    filename: Union[str, Path],
    payload: object,
    *,
    options: Optional[JsonWriteOptions] = None,
    **kwargs: object,
) -> Optional[Path]:
    """Write one JSON document artifact and return its path."""
    resolved_options = resolve_json_write_options(
        options=options,
        kwargs=kwargs,
        sort_keys_default=False,
    )
    return _write_artifact_payload(
        artifact_dir,
        filename,
        payload,
        writer=write_json_document,
        **json_write_kwargs(resolved_options),
    )


def write_json_document_output(
    root: Path,
    output_path: Union[str, Path],
    payload: object,
    *,
    options: Optional[JsonWriteOptions] = None,
    **kwargs: object,
) -> Path:
    """Write one JSON document artifact to a repo-local output path."""
    resolved_options = resolve_json_write_options(
        options=options,
        kwargs=kwargs,
        sort_keys_default=False,
    )
    return _write_output_payload(
        root,
        output_path,
        payload,
        writer=write_json_document,
        **json_write_kwargs(resolved_options),
    )


def write_json_document_path(
    path: Union[str, Path],
    payload: object,
    *,
    options: Optional[JsonWriteOptions] = None,
    **kwargs: object,
) -> Path:
    """Write one JSON document to one concrete path."""
    resolved_options = resolve_json_write_options(
        options=options,
        kwargs=kwargs,
        sort_keys_default=False,
    )
    return _write_path_payload(
        path,
        payload,
        writer=write_json_document,
        **json_write_kwargs(resolved_options),
    )


def write_json_document_output_pair(
    root: Path,
    json_output_path: Union[str, Path],
    json_payload: object,
    text_output_path: Union[str, Path],
    text_payload: str,
    *,
    options: Optional[JsonWriteOptions] = None,
    text_encoding: str = 'utf-8',
    text_newline: str = '\n',
    **kwargs: object,
) -> Tuple[Path, Path]:
    """Write one JSON document output and one companion text output."""
    resolved_options = resolve_document_pair_options(options=options, kwargs=kwargs)
    json_path = write_json_document_output(
        root,
        json_output_path,
        json_payload,
        options=resolved_options,
    )
    text_path = write_text_output(
        root,
        text_output_path,
        text_payload,
        encoding=text_encoding,
        newline=text_newline,
        ensure_parent=resolved_options.ensure_parent,
    )
    return json_path, text_path


def write_json_document_path_pair(
    json_path: Union[str, Path],
    json_payload: object,
    text_path: Union[str, Path],
    text_payload: str,
    *,
    options: Optional[JsonWriteOptions] = None,
    text_encoding: str = 'utf-8',
    text_newline: str = '\n',
    **kwargs: object,
) -> Tuple[Path, Path]:
    """Write one JSON document path and one companion text path."""
    resolved_options = resolve_document_pair_options(options=options, kwargs=kwargs)
    written_json_path = write_json_document_path(json_path, json_payload, options=resolved_options)
    written_text_path = write_text_path(
        text_path,
        text_payload,
        encoding=text_encoding,
        newline=text_newline,
        ensure_parent=resolved_options.ensure_parent,
    )
    return written_json_path, written_text_path
