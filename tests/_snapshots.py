"""Snapshot helpers for tests."""

# ============================================================================
# Imports
# ============================================================================

import json
import os
from collections.abc import Mapping
from datetime import datetime
from pathlib import Path
from typing import Any
from typing import Callable
from typing import Optional

# ============================================================================
# Helpers
# ============================================================================

__all__ = ['Snapshot']

ROOT = Path(__file__).resolve().parents[1]
_SNAPSHOT_ENV = 'DI_EFFECT_SNAPSHOT_UPDATE'
_SNAPSHOT_DIR_ENV = 'DI_EFFECT_SNAPSHOT_DIR'


def _truthy_env(name: str) -> bool:
    """Internal helper for truthy env."""
    raw = os.getenv(name, '')
    return raw.strip().lower() in ('1', 'true', 'yes', 'on')


def _snapshot_root() -> Path:
    """Internal helper for snapshot root."""
    override = os.getenv(_SNAPSHOT_DIR_ENV)
    if override:
        root = Path(override)
        if not root.is_absolute():
            root = ROOT / root
        return root
    return ROOT / 'tests' / 'snapshots'


def _sanitize_name(value: str) -> str:
    """Internal helper for sanitize name."""
    cleaned = []
    for char in value:
        if char.isalnum() or char in ('-', '_', '.'):
            cleaned.append(char)
        else:
            cleaned.append('_')
    normalized = ''.join(cleaned).strip('_')
    return normalized or 'snapshot'


def _snapshot_path(request, name: Optional[str], ext: str) -> Path:
    """Internal helper for snapshot path."""
    rel_path = Path(str(request.fspath)).resolve()
    try:
        rel_path = rel_path.relative_to(ROOT)
    except ValueError:
        rel_path = Path(Path(str(request.fspath)).name)
    parts = rel_path.parts
    if parts and parts[0] == 'tests':
        rel_path = Path(*parts[1:])
    base_dir = _snapshot_root() / rel_path.with_suffix('')
    base_dir.mkdir(parents=True, exist_ok=True)
    filename = _sanitize_name(name or request.node.name)
    ext = ext.lstrip('.')
    return base_dir / f'{filename}.{ext}'


def _sort_key(value: Any) -> str:
    """Sort key."""
    try:
        return json.dumps(value, sort_keys=True, default=str)
    except TypeError:
        return str(value)


def _to_jsonable(value: Any) -> Any:
    """Convert to jsonable."""
    if hasattr(value, 'to_dict') and callable(value.to_dict):  # type: ignore[attr-defined]
        normalized = _to_jsonable(value.to_dict())  # type: ignore[attr-defined]
    elif hasattr(value, 'to_payload') and callable(value.to_payload):  # type: ignore[attr-defined]
        normalized = _to_jsonable(value.to_payload())  # type: ignore[attr-defined]
    elif isinstance(value, datetime):
        normalized = value.isoformat()
    elif isinstance(value, Path):
        normalized = str(value)
    elif isinstance(value, Mapping):
        normalized = {str(key): _to_jsonable(val) for key, val in value.items()}
    elif isinstance(value, (tuple, list)):
        normalized = [_to_jsonable(item) for item in value]
    elif isinstance(value, set):
        normalized_items = [_to_jsonable(item) for item in value]
        normalized = sorted(normalized_items, key=_sort_key)
    else:
        normalized = value
    return normalized


def _write_snapshot(
    path: Path, payload: Any, *, serializer: Optional[Callable[[Any], str]] = None
) -> None:
    """Internal helper for write snapshot."""
    path.parent.mkdir(parents=True, exist_ok=True)
    if serializer:
        path.write_text(serializer(payload), encoding='utf-8')
        return
    path.write_text(
        json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=True),
        encoding='utf-8',
    )


def _read_snapshot(path: Path, *, parser: Optional[Callable[[str], Any]] = None) -> Any:
    """Internal helper for read snapshot."""
    raw = path.read_text(encoding='utf-8')
    if parser:
        return parser(raw)
    return json.loads(raw)


class Snapshot:
    """Snapshot manager for pytest."""

    def __init__(self, request) -> None:
        self._request = request

    def assert_match(
        self,
        payload: Any,
        *,
        name: Optional[str] = None,
        ext: str = 'json',
        update: Optional[bool] = None,
    ) -> Path:
        path = _snapshot_path(self._request, name, ext)
        update_enabled = _truthy_env(_SNAPSHOT_ENV) if update is None else update
        if ext.lower().lstrip('.') in ('json',):
            normalized = _to_jsonable(payload)
            if update_enabled or not path.exists():
                _write_snapshot(path, normalized)
                return path
            expected = _read_snapshot(path)
            assert normalized == expected
            return path

        text_payload = payload if isinstance(payload, str) else str(payload)
        if update_enabled or not path.exists():
            _write_snapshot(path, text_payload, serializer=lambda value: value)
            return path
        expected_text = _read_snapshot(path, parser=lambda text: text)
        assert text_payload == expected_text
        return path
