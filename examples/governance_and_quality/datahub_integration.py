"""Emit DataHub catalog payloads (A-share sample)."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List

from di_effect_core.optional.core import optional_available
from di_effect_governance.assets import DataAssetRef
from di_effect_governance.catalog import CatalogEntry
from di_effect_governance.datahub import _DATAHUB
from di_effect_governance.datahub import build_datahub_catalog_payload
from di_effect_governance.datahub import emit_datahub_catalog
from examples.solutions.data_platform._shared._env_utils import cleanup_artifacts_dir
from examples.solutions.data_platform._shared._env_utils import env
from examples.solutions.data_platform._shared._env_utils import env_bool
from examples.solutions.data_platform._shared._env_utils import resolve_e2e_artifacts_dir
from examples.solutions.data_platform._shared._io_utils import write_json

# ============================================================================
# Helpers
# ============================================================================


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
    artifacts_dir, keep = resolve_e2e_artifacts_dir('datahub_emit', keep_default=True)
    entries = _build_catalog_entries()
    platform = env('DI_EFFECT_DATAHUB_PLATFORM', 'dolphindb')
    datahub_env = env('DI_EFFECT_DATAHUB_ENV', 'PROD')
    emit = env_bool('DI_EFFECT_DATAHUB_EMIT', default=False)
    url = env('DI_EFFECT_DATAHUB_URL', 'http://localhost:8086')

    payloads = [
        build_datahub_catalog_payload(entry, platform=platform, env=datahub_env)
        for entry in entries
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
                        env=datahub_env,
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
        cleanup_artifacts_dir(artifacts_dir)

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
