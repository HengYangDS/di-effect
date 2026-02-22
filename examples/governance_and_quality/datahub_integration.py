"""Emit DataHub catalog payloads (A-share sample)."""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path
from typing import Dict
from typing import List
from typing import Tuple

from di_effect_core.optional.core import optional_available
from di_effect_governance.assets import DataAssetRef
from di_effect_governance.catalog import CatalogEntry
from di_effect_governance.datahub import _DATAHUB
from di_effect_governance.datahub import build_datahub_catalog_payload
from di_effect_governance.datahub import emit_datahub_catalog
from examples.solutions.data_platform._shared._io_utils import write_json

# ============================================================================
# Config
# ============================================================================

REPO_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_E2E_ARTIFACTS_DIR = REPO_ROOT / 'var' / 'artifacts' / 'e2e'

# ============================================================================
# Helpers
# ============================================================================


def _env(name: str, default: str = '') -> str:
    """Read env."""
    value = os.getenv(name)
    if value:
        return value
    return default


def _env_bool(name: str, default: bool = False) -> bool:
    """Read env bool."""
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in ('1', 'true', 'yes', 'on')


def _resolve_artifacts_dir() -> Tuple[Path, bool]:
    """Resolve artifacts dir."""
    base = _env('DI_EFFECT_E2E_ARTIFACTS_DIR')
    if not base:
        base = str(DEFAULT_E2E_ARTIFACTS_DIR)
    path = Path(base) / 'datahub_emit'
    path.mkdir(parents=True, exist_ok=True)
    keep = _env_bool('DI_EFFECT_E2E_KEEP_ARTIFACTS', default=True)
    return path, keep


def _build_catalog_entries() -> List[CatalogEntry]:
    """Build catalog entries."""
    return [
        CatalogEntry(
            asset=DataAssetRef(
                name='ds://raw/a_share/daily_bars',
                owner='data-platform',
                tags=('raw', 'a_share'),
                metadata={'tier': 'bronze'},
            ),
            description='A-share daily bars (raw, PIT)',
            schema={'name': 'a_share_daily_bars', 'version': '1'},
            metadata={
                'governance.classification': 'internal',
                'governance.region': 'cn-hk',
            },
        ),
        CatalogEntry(
            asset=DataAssetRef(
                name='ds://mart/a_share/factors',
                owner='quant-research',
                tags=('mart', 'a_share'),
                metadata={'tier': 'gold'},
            ),
            description='A-share factor mart (daily)',
            schema={'name': 'a_share_factor_mart', 'version': '1'},
            metadata={
                'governance.classification': 'internal',
                'governance.region': 'cn-hk',
            },
        ),
    ]


def _run_datahub_emit_poc() -> Dict[str, object]:
    artifacts_dir, keep = _resolve_artifacts_dir()
    entries = _build_catalog_entries()
    platform = _env('DI_EFFECT_DATAHUB_PLATFORM', 'dolphindb')
    env = _env('DI_EFFECT_DATAHUB_ENV', 'PROD')
    emit = _env_bool('DI_EFFECT_DATAHUB_EMIT', default=False)
    url = _env('DI_EFFECT_DATAHUB_URL', 'http://localhost:8086')

    payloads = [
        build_datahub_catalog_payload(entry, platform=platform, env=env) for entry in entries
    ]

    emitted = []
    emit_error = None
    datahub_available = optional_available(_DATAHUB)
    if emit:
        if not datahub_available:
            raise RuntimeError('acryl-datahub is required to emit DataHub payloads')
        try:
            for entry in entries:
                emitted.append(
                    emit_datahub_catalog(
                        entry,
                        platform=platform,
                        env=env,
                        server=url,
                    )
                )
        except (AttributeError, OSError, RuntimeError, TypeError, ValueError) as exc:
            emit_error = str(exc)

    write_json(artifacts_dir / 'datahub_payloads.json', payloads)
    write_json(
        artifacts_dir / 'datahub_emit_result.json',
        {
            'emit_requested': emit,
            'datahub_available': datahub_available,
            'datahub_url': url,
            'emit_error': emit_error,
            'emitted_count': len(emitted),
        },
    )

    if not keep:
        for path in artifacts_dir.iterdir():
            if path.is_file():
                path.unlink()
        artifacts_dir.rmdir()

    return {
        'entries': len(entries),
        'emit_requested': emit,
        'datahub_available': datahub_available,
        'emitted_count': len(emitted),
        'emit_error': emit_error,
        'artifacts_dir': str(artifacts_dir),
    }


# ============================================================================
# Main
# ============================================================================


def main() -> None:
    payload = _run_datahub_emit_poc()
    print('entries:', payload['entries'])
    print('emit_requested:', payload['emit_requested'])
    print('datahub_available:', payload['datahub_available'])
    print('emitted_count:', payload['emitted_count'])
    print('emit_error:', payload['emit_error'])
    print('artifacts_dir:', payload['artifacts_dir'])


if __name__ == '__main__':
    main()
