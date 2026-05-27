"""Artifact publication writers."""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Callable
from collections.abc import Mapping
from pathlib import Path

from di_effect_stdlib.config.loaders.formats.json.parse import parse_json_mapping
from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.runtime.time import utc_now_token
from di_effect_tooling.repo.runtime.artifacts.writing.json_document import (
    write_json_document_artifact,
)
from di_effect_tooling.repo.runtime.artifacts.writing.json_mapping import write_json_mapping_pair
from di_effect_tooling.repo.runtime.artifacts.writing.json_mapping import write_json_mapping_path
from di_effect_tooling.repo.runtime.artifacts.writing.jsonl import append_jsonl_mapping_path
from di_effect_tooling.repo.runtime.artifacts.writing.model import JsonWriteOptions
from di_effect_tooling.repo.runtime.artifacts.writing.options import resolve_json_write_options
from di_effect_tooling.repo.runtime.artifacts.writing.text import write_text_path

# ============================================================================
# Public API
# ============================================================================


def write_json_mapping_publication(
    latest_path: Path,
    archive_path: Path,
    index_path: Path,
    payload: Mapping[str, object],
    index_entry: Mapping[str, object],
    *,
    options: JsonWriteOptions | None = None,
    **kwargs: object,
) -> tuple[Path, Path, Path]:
    """Write one latest/archive JSON mapping pair and append one index entry."""
    resolved_options = resolve_json_write_options(options=options, kwargs=dict(kwargs))
    write_json_mapping_pair(latest_path, archive_path, payload, options=resolved_options)
    append_jsonl_mapping_path(
        index_path,
        dict(index_entry),
        ensure_parent=resolved_options.ensure_parent,
    )
    return latest_path, archive_path, index_path


def write_archived_json_mapping_publication(
    latest_path: Path,
    archive_path: Path,
    index_path: Path,
    *,
    index_entry_builder: Callable[[Mapping[str, object]], Mapping[str, object]],
    encoding: str = 'utf-8',
    errors: str | None = None,
    newline: str = '\n',
    ensure_parent: bool = True,
) -> tuple[dict[str, object], dict[str, object]]:
    """Mirror one archived JSON mapping to latest output and append one index entry."""
    report_text = read_text(archive_path, encoding=encoding, errors=errors)
    write_text_path(
        latest_path,
        report_text,
        encoding=encoding,
        newline=newline,
        ensure_parent=ensure_parent,
    )
    payload = parse_json_mapping(report_text)
    index_entry = dict(index_entry_builder(payload))
    append_jsonl_mapping_path(index_path, index_entry, ensure_parent=ensure_parent)
    return payload, index_entry


def write_history_snapshot(
    report_path: Path,
    payload: dict[str, object],
    *,
    stem: str,
    max_snapshots: int | None = None,
    newline: str | None = None,
) -> Path:
    """Write one timestamped JSON history snapshot beside the latest report."""
    history_dir = report_path.parent / 'history'
    stamp = utc_now_token(separator='_', suffix='')
    history_name = f'{str(stem).strip() or "snapshot"}_{stamp}.json'
    write_json_document_artifact(
        history_dir, history_name, payload, sort_keys=True, newline=newline
    )
    history_path = history_dir / history_name
    _prune_history_snapshots(history_dir, stem=stem, max_snapshots=max_snapshots)
    return history_path


def write_markdown_mapping_report(
    payload: Mapping[str, object],
    *,
    output_json_path: Path,
    output_markdown_path: Path,
    markdown: str,
    history_stem: str = 'opportunities',
    encoding: str = 'utf-8',
    newline: str = '\n',
) -> tuple[Path, Path, Path]:
    """Write one JSON+Markdown report pair plus a timestamped history snapshot."""
    _, history_path = write_json_mapping_report(
        payload,
        output_json_path=output_json_path,
        history_stem=history_stem,
        encoding=encoding,
        newline=newline,
    )
    write_text_path(output_markdown_path, markdown, encoding=encoding, newline=newline)
    return output_json_path, output_markdown_path, history_path


def write_json_mapping_report(
    payload: Mapping[str, object],
    *,
    output_json_path: Path,
    history_stem: str = 'report',
    encoding: str = 'utf-8',
    newline: str = '\n',
) -> tuple[Path, Path]:
    """Write one latest JSON mapping plus a timestamped history snapshot."""
    write_json_mapping_path(output_json_path, payload, encoding=encoding, newline=newline)
    history_path = write_history_snapshot(
        output_json_path,
        dict(payload),
        stem=history_stem,
        newline=newline,
    )
    return output_json_path, history_path


# ============================================================================
# Private Helpers
# ============================================================================


def _prune_history_snapshots(
    history_dir: Path,
    *,
    stem: str,
    max_snapshots: int | None,
) -> None:
    if max_snapshots is None or max_snapshots < 1:
        return
    safe_stem = str(stem).strip() or 'snapshot'
    snapshots = sorted(history_dir.glob(f'{safe_stem}_*.json'), key=lambda path: path.name)
    for snapshot in snapshots[:-max_snapshots]:
        try:
            snapshot.unlink()
        except FileNotFoundError:
            continue
