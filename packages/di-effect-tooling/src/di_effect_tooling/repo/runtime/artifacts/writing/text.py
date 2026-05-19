"""Text artifact writers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_stdlib.io.text import write_text
from di_effect_tooling.repo.runtime.artifacts.writing._payloads import _write_artifact_payload
from di_effect_tooling.repo.runtime.artifacts.writing._payloads import _write_output_payload
from di_effect_tooling.repo.runtime.artifacts.writing._payloads import _write_path_payload

# ============================================================================
# Public API
# ============================================================================


def write_text_path(
    path: str | Path,
    payload: str,
    *,
    encoding: str = 'utf-8',
    newline: str = '\n',
    ensure_parent: bool = True,
) -> Path:
    """Write one text artifact to one concrete path."""
    return _write_path_payload(
        path,
        payload,
        writer=write_text,
        encoding=encoding,
        newline=newline,
        ensure_parent=ensure_parent,
    )


def write_text_output(
    root: Path,
    output_path: str | Path,
    payload: str,
    *,
    encoding: str = 'utf-8',
    newline: str = '\n',
    ensure_parent: bool = True,
) -> Path:
    """Write one text artifact to a repo-local output path."""
    return _write_output_payload(
        root,
        output_path,
        payload,
        writer=write_text,
        encoding=encoding,
        newline=newline,
        ensure_parent=ensure_parent,
    )


def write_text_artifact(
    artifact_dir: Path | None,
    filename: str | Path,
    payload: str,
    *,
    encoding: str = 'utf-8',
    newline: str = '\n',
    ensure_parent: bool = True,
) -> Path | None:
    """Write one text artifact and return its path."""
    return _write_artifact_payload(
        artifact_dir,
        filename,
        payload,
        writer=write_text,
        encoding=encoding,
        newline=newline,
        ensure_parent=ensure_parent,
    )
