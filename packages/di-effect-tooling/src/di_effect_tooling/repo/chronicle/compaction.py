"""Physical Chronicle compaction helpers.

Responsibility: rewrite oversized Chronicle JSONL carriers into bounded rows while preserving the
pre-compaction file in an archive location.
Usage: call compact_chronicle_file() from repair commands that own filesystem mutation.
Boundary: Chronicle file mutation only; CLI output and control-plane view sync live in callers.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional

from di_effect_stdlib.config.loaders.formats.jsonl.lines import jsonl_mapping_line
from di_effect_stdlib.config.loaders.formats.jsonl.load import load_jsonl_mappings
from di_effect_stdlib.io.text import open_text
from di_effect_stdlib.runtime.time import utc_now_token
from di_effect_tooling.repo.chronicle.loading import compact_chronicle_row

# ============================================================================
# Public API
# ============================================================================


def compact_chronicle_file(
    path: Path,
    *,
    archive_dir: Optional[Path] = None,
    dry_run: bool = False,
) -> Dict[str, object]:
    """Physically compact one Chronicle JSONL file and archive the original when changed."""
    chronicle_path = Path(path)
    if not chronicle_path.is_file():
        return _result(
            status='missing',
            path=chronicle_path,
            rows=[],
            compacted_rows=[],
            original_bytes=0,
            compacted_bytes=0,
            archive_path=None,
            dry_run=dry_run,
        )
    rows = load_jsonl_mappings(chronicle_path, skip_invalid=False)
    compacted_rows = [compact_chronicle_row(row) for row in rows]
    original_bytes = chronicle_path.stat().st_size
    content = _jsonl_content(compacted_rows)
    compacted_bytes = len(content.encode('utf-8'))
    changed_rows = _changed_row_count(rows, compacted_rows)
    if changed_rows <= 0:
        return _result(
            status='unchanged',
            path=chronicle_path,
            rows=rows,
            compacted_rows=compacted_rows,
            original_bytes=original_bytes,
            compacted_bytes=compacted_bytes,
            archive_path=None,
            dry_run=dry_run,
        )
    resolved_archive_dir = (
        archive_dir if archive_dir is not None else chronicle_path.parent / 'archive'
    )
    archive_path = _archive_path(resolved_archive_dir, chronicle_path)
    if not dry_run:
        _write_compacted_chronicle(
            chronicle_path,
            archive_path=archive_path,
            content=content,
        )
    return _result(
        status='dry-run' if dry_run else 'compacted',
        path=chronicle_path,
        rows=rows,
        compacted_rows=compacted_rows,
        original_bytes=original_bytes,
        compacted_bytes=compacted_bytes,
        archive_path=archive_path,
        dry_run=dry_run,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _result(
    *,
    status: str,
    path: Path,
    rows: List[Dict[str, object]],
    compacted_rows: List[Dict[str, object]],
    original_bytes: int,
    compacted_bytes: int,
    archive_path: Optional[Path],
    dry_run: bool,
) -> Dict[str, object]:
    changed_rows = _changed_row_count(rows, compacted_rows)
    return {
        'status': status,
        'path': path.as_posix(),
        'archive_path': archive_path.as_posix() if archive_path is not None else '',
        'dry_run': bool(dry_run),
        'row_count': len(rows),
        'changed_row_count': changed_rows,
        'truncated_field_count': _truncated_field_count(compacted_rows),
        'original_bytes': original_bytes,
        'compacted_bytes': compacted_bytes,
        'bytes_saved': max(0, original_bytes - compacted_bytes),
    }


def _jsonl_content(rows: List[Dict[str, object]]) -> str:
    return ''.join(jsonl_mapping_line(row, ensure_ascii=True, sort_keys=True) for row in rows)


def _changed_row_count(
    rows: List[Dict[str, object]],
    compacted_rows: List[Dict[str, object]],
) -> int:
    return sum(1 for original, compacted in zip(rows, compacted_rows) if original != compacted)


def _truncated_field_count(rows: List[Dict[str, object]]) -> int:
    count = 0
    for row in rows:
        if bool(row.get('inscription_refs_truncated')):
            count += 1
        if bool(row.get('paths_truncated')):
            count += 1
    return count


def _archive_path(archive_dir: Path, chronicle_path: Path) -> Path:
    token = utc_now_token(separator='T', suffix='Z')
    candidate = archive_dir / f'{chronicle_path.stem}.{token}{chronicle_path.suffix}'
    index = 1
    while candidate.exists():
        candidate = archive_dir / f'{chronicle_path.stem}.{token}.{index}{chronicle_path.suffix}'
        index += 1
    return candidate


def _write_compacted_chronicle(
    path: Path,
    *,
    archive_path: Path,
    content: str,
) -> None:
    temp_path = path.with_name(f'{path.name}.compact.tmp')
    with open_text(
        temp_path, mode='w', encoding='utf-8', newline='\n', ensure_parent=True
    ) as handle:
        handle.write(content)
    archive_path.parent.mkdir(parents=True, exist_ok=True)
    path.replace(archive_path)
    temp_path.replace(path)
