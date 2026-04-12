"""Shared artifact IO for data platform examples."""

# ============================================================================
# Imports
# ============================================================================

import csv
from pathlib import Path
from typing import Iterable
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Tuple

<<<<<<< HEAD
from di_effect_stdlib.config.loaders.files import dump_json_document
from di_effect_stdlib.config.loaders.files import jsonl_document_line
||||||| cdf0a5b61
=======
from di_effect_stdlib.config.loaders.files import jsonl_document_line
from di_effect_stdlib.config.loaders.files import write_json_document
from di_effect_stdlib.config.loaders.files import write_json_mapping
>>>>>>> dev
from di_effect_stdlib.io.text import open_text
from di_effect_stdlib.io.text import write_text

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'require',
    'resolve_db_path',
    'write_csv',
    'write_json',
    'write_jsonl',
]

# ============================================================================
# Public API
# ============================================================================


def write_json(path: Path, payload: object) -> Path:
    """Write JSON to disk."""
    target = _coerce_path(path)
<<<<<<< HEAD
    write_text(
        target,
        dump_json_document(payload, indent=2, sort_keys=True),
        encoding='utf-8',
        ensure_parent=True,
    )
||||||| cdf0a5b61
    _ensure_parent(target)
    target.write_text(
        json.dumps(payload, indent=2, sort_keys=True),
        encoding='utf-8',
    )
=======
    if isinstance(payload, Mapping):
        write_json_mapping(target, payload, ensure_parent=True)
    else:
        write_json_document(target, payload, ensure_parent=True)
>>>>>>> dev
    return target


def write_jsonl(path: Path, rows: Iterable[object]) -> Path:
    """Write JSON lines to disk."""
    target = _coerce_path(path)
<<<<<<< HEAD
    write_text(
        target,
        ''.join(jsonl_document_line(row, sort_keys=True) for row in rows),
        encoding='utf-8',
        ensure_parent=True,
    )
||||||| cdf0a5b61
    _ensure_parent(target)
    with target.open('w', encoding='utf-8', newline='\n') as handle:
        for row in rows:
            handle.write(json.dumps(row, sort_keys=True))
            handle.write('\n')
=======
    content = '\n'.join(jsonl_document_line(row) for row in rows)
    if content:
        content += '\n'
    write_text(target, content, ensure_parent=True)
>>>>>>> dev
    return target


def write_csv(path: Path, rows: Sequence[object]) -> Path:
    """Write CSV rows to disk."""
    target = _coerce_path(path)
    row_list = list(rows)
    if not row_list:
<<<<<<< HEAD
        write_text(target, '', encoding='utf-8')
||||||| cdf0a5b61
        target.write_text('', encoding='utf-8')
=======
        write_text(target, '', ensure_parent=True)
>>>>>>> dev
        return target
    first = row_list[0]
    if isinstance(first, Mapping):
        fieldnames = _collect_fieldnames(row_list)
<<<<<<< HEAD
        with open_text(target, mode='w', encoding='utf-8', newline='') as handle:
||||||| cdf0a5b61
        with target.open('w', encoding='utf-8', newline='') as handle:
=======
        with open_text(target, mode='w', newline='') as handle:
>>>>>>> dev
            writer = csv.DictWriter(handle, fieldnames=fieldnames)
            writer.writeheader()
            for row in row_list:
                writer.writerow(dict(row))
        return target
<<<<<<< HEAD
    with open_text(target, mode='w', encoding='utf-8', newline='') as handle:
||||||| cdf0a5b61
    with target.open('w', encoding='utf-8', newline='') as handle:
=======
    with open_text(target, mode='w', newline='') as handle:
>>>>>>> dev
        writer = csv.writer(handle)
        writer.writerows(row_list)
    return target


def require(meta: Mapping[str, object], key: str) -> object:
    """Return required metadata value or raise."""
    if key not in meta or meta[key] in (None, ''):
        raise KeyError(f'Missing required metadata: {key}')
    return meta[key]


def resolve_db_path(meta: Mapping[str, object], prefix: str) -> str:
    """Resolve a database path from metadata."""
    value = _lookup_db_path(meta, prefix)
    if value is None or value == '':
        raise KeyError(f'Missing database path for {prefix}')
    return str(value)


# ============================================================================
# Helpers
# ============================================================================


def _coerce_path(path: Path) -> Path:
    """Coerce a value into a normalized Path."""
    if isinstance(path, Path):
        return path.expanduser()
    return Path(path).expanduser()


def _ensure_parent(path: Path) -> None:
    """Ensure the parent directory exists."""
    path.parent.mkdir(parents=True, exist_ok=True)


def _lookup_db_path(meta: Mapping[str, object], prefix: str) -> Optional[object]:
    """Resolve a database path key from metadata."""
    for key in (f'{prefix}.database', f'{prefix}.path'):
        value = meta.get(key)
        if value:
            return value
    params = meta.get(f'{prefix}.params')
    if isinstance(params, Mapping):
        for key in ('database', 'path'):
            value = params.get(key)
            if value:
                return value
    for key in ('database', 'path'):
        value = meta.get(key)
        if value:
            return value
    return None


def _collect_fieldnames(rows: Sequence[object]) -> Tuple[str, ...]:
    """Collect stable fieldnames from mapping rows."""
    fieldnames = []
    seen = set()
    for row in rows:
        if not isinstance(row, Mapping):
            continue
        for key in row:
            key_str = str(key)
            if key_str in seen:
                continue
            seen.add(key_str)
            fieldnames.append(key_str)
    return tuple(fieldnames)
