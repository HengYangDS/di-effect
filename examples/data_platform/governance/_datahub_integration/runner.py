"""Runner for the DataHub integration example."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_governance.catalog.datahub import build_datahub_catalog_payload
from di_effect_governance.catalog.datahub import datahub_available
from examples.data_platform._runtime._artifact_io import write_json
from examples.data_platform._runtime._runtime_environment import cleanup_artifacts_dir
from examples.data_platform._runtime._runtime_environment import env
from examples.data_platform._runtime._runtime_environment import resolve_e2e_artifacts_dir
from examples.data_platform.governance._datahub_integration.constants import ARTIFACTS_DIRNAME
from examples.data_platform.governance._datahub_integration.constants import DEFAULT_ENV
from examples.data_platform.governance._datahub_integration.constants import DEFAULT_PLATFORM
from examples.data_platform.governance._datahub_integration.constants import ENV_ENV
from examples.data_platform.governance._datahub_integration.constants import ENV_PLATFORM
from examples.data_platform.governance._datahub_integration.entries import build_catalog_entries

# ============================================================================
# Private Helpers
# ============================================================================


def _build_datahub_catalog_payload_reference() -> dict[str, object]:
    """Build DataHub-compatible catalog payloads without portal execution."""
    artifacts_dir, keep = resolve_e2e_artifacts_dir(ARTIFACTS_DIRNAME, keep_default=True)
    entries = build_catalog_entries()
    platform = env(ENV_PLATFORM, DEFAULT_PLATFORM)
    datahub_env = env(ENV_ENV, DEFAULT_ENV)

    payloads = [
        build_datahub_catalog_payload(entry, platform=platform, env=datahub_env)
        for entry in entries
    ]

    datahub_support = datahub_available()
    write_json(artifacts_dir / 'datahub_payloads.json', payloads)
    write_json(
        artifacts_dir / 'datahub_payload_result.json',
        {
            'platform': platform,
            'env': datahub_env,
            'datahub_available': datahub_support,
            'portal_emit_supported': False,
            'payloads_written': len(payloads),
        },
    )

    if not keep:
        cleanup_artifacts_dir(artifacts_dir)

    return {
        'entries': len(entries),
        'datahub_available': datahub_support,
        'payloads_written': len(payloads),
        'portal_emit_supported': False,
        'artifacts_dir': str(artifacts_dir),
    }
