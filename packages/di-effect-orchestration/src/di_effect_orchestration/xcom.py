"""XCom externalization helpers for orchestration adapters.

Responsibility: Adapt XCom externalization helpers for orchestration adapters.
Usage: Use to bridge external systems into di-effect.
Boundary: No orchestration or lifecycle management beyond the adapter surface.
"""

# ============================================================================
# Imports
# ============================================================================

import json
import pickle
import shutil
import time
from pathlib import Path
from typing import Optional

from di_effect_core.config.env import get_env_raw

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'cleanup_external_payloads',
    'externalize_payload',
    'materialize_payload',
    'safe_path_component',
    'xcom_external_dir_from_env',
    'xcom_max_bytes_from_env',
    'xcom_ttl_hours_from_env',
]

# ============================================================================
# Public API
# ============================================================================


def safe_path_component(value: str) -> str:
    cleaned = ''.join(ch if ch.isalnum() or ch in ('-', '_') else '_' for ch in value.strip())
    return cleaned[:120] if cleaned else 'unknown'


def xcom_max_bytes_from_env(default: int = 48_000) -> int:
    return _read_env_int('DI_EFFECT_AIRFLOW_XCOM_MAX_BYTES', default=default, minimum=1_024)


def xcom_ttl_hours_from_env(default: int = 0) -> int:
    return _read_env_int('DI_EFFECT_AIRFLOW_XCOM_TTL_HOURS', default=default, minimum=0)


def xcom_external_dir_from_env() -> Optional[Path]:
    override = get_env_raw('DI_EFFECT_AIRFLOW_XCOM_EXTERNAL_DIR')
    if not override:
        return None
    return Path(override)


def externalize_payload(
    payload: object,
    *,
    base_dir: Path,
    key: str,
    run_id: str,
    attempt: int,
    max_bytes: Optional[int] = None,
    external_dir: Optional[Path] = None,
) -> object:
    if isinstance(payload, dict) and payload.get('__di_effect_ref__') == 'file':
        return payload
    if isinstance(payload, (int, float, str, bool, type(None))):
        return payload
    if max_bytes is None:
        max_bytes = xcom_max_bytes_from_env()
    if external_dir is None:
        external_dir = xcom_external_dir_from_env()

    run_dir = _external_run_dir(base_dir, run_id, external_dir)
    run_dir.mkdir(parents=True, exist_ok=True)
    safe_key = safe_path_component(key)

    try:
        serialized = json.dumps(payload)
        if len(serialized.encode('utf-8')) <= max_bytes:
            return payload
        path = run_dir / f'{safe_key}_try{attempt}.json'
        path.write_text(serialized, encoding='utf-8')
        return {'__di_effect_ref__': 'file', 'format': 'json', 'path': str(path)}
    except (TypeError, ValueError):
        data = pickle.dumps(payload, protocol=pickle.HIGHEST_PROTOCOL)
        if len(data) <= max_bytes:
            return payload
        path = run_dir / f'{safe_key}_try{attempt}.pickle'
        path.write_bytes(data)
        return {'__di_effect_ref__': 'file', 'format': 'pickle', 'path': str(path)}


def materialize_payload(value: object) -> object:
    if not isinstance(value, dict):
        return value
    if value.get('__di_effect_ref__') != 'file':
        return value
    path = Path(str(value.get('path', '')))
    if not path.exists():
        raise FileNotFoundError(f'XCom external payload missing: {path}')
    fmt = str(value.get('format') or 'json').lower()
    if fmt == 'pickle':
        return pickle.loads(path.read_bytes())
    return json.loads(path.read_text(encoding='utf-8'))


def cleanup_external_payloads(  # noqa: C901 - explicit cleanup paths
    *,
    base_dir: Path,
    run_id: str,
    ttl_hours: Optional[int] = None,
    external_dir: Optional[Path] = None,
) -> int:
    if ttl_hours is None:
        ttl_hours = xcom_ttl_hours_from_env()
    if ttl_hours <= 0:
        return 0
    if external_dir is None:
        external_dir = xcom_external_dir_from_env()
    root = _external_root(base_dir, external_dir)
    if not root.exists():
        return 0
    cutoff = time.time() - ttl_hours * 3600
    removed = 0
    current = safe_path_component(run_id)
    for entry in root.iterdir():
        try:
            if not entry.is_dir():
                continue
        except OSError:
            continue
        if entry.name == current:
            continue
        try:
            if entry.stat().st_mtime >= cutoff:
                continue
        except OSError:
            continue
        shutil.rmtree(entry, ignore_errors=True)
        removed += 1
    return removed


# ============================================================================
# Private Helpers
# ============================================================================


def _external_root(base_dir: Path, external_dir: Optional[Path]) -> Path:
    """Return external root."""
    return Path(external_dir) if external_dir is not None else base_dir / 'xcom'


def _external_run_dir(base_dir: Path, run_id: str, external_dir: Optional[Path]) -> Path:
    """Return external run dir."""
    root = _external_root(base_dir, external_dir)
    return root / safe_path_component(run_id)


def _read_env_int(name: str, *, default: int, minimum: int) -> int:
    raw = get_env_raw(name)
    if not raw:
        return default
    try:
        value = int(raw)
    except ValueError:
        return default
    return max(minimum, value)
