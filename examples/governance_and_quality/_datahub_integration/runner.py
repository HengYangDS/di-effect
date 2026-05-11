"""Runner for the DataHub integration example."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict

from di_effect_governance.catalog.datahub import build_datahub_catalog_payload
from di_effect_governance.catalog.datahub import datahub_available
from di_effect_governance.catalog.datahub import emit_datahub_catalog
from examples.governance_and_quality._datahub_integration.constants import ARTIFACTS_DIRNAME
from examples.governance_and_quality._datahub_integration.constants import DEFAULT_ENV
from examples.governance_and_quality._datahub_integration.constants import DEFAULT_PLATFORM
from examples.governance_and_quality._datahub_integration.constants import DEFAULT_URL
from examples.governance_and_quality._datahub_integration.constants import ENV_EMIT
from examples.governance_and_quality._datahub_integration.constants import ENV_ENV
from examples.governance_and_quality._datahub_integration.constants import ENV_PLATFORM
from examples.governance_and_quality._datahub_integration.constants import ENV_URL
from examples.governance_and_quality._datahub_integration.entries import build_catalog_entries
from examples.solutions.data_platform._shared._artifact_io import write_json
from examples.solutions.data_platform._shared._runtime_environment import cleanup_artifacts_dir
from examples.solutions.data_platform._shared._runtime_environment import env
from examples.solutions.data_platform._shared._runtime_environment import env_bool
from examples.solutions.data_platform._shared._runtime_environment import resolve_e2e_artifacts_dir

# ============================================================================
# Private Helpers
# ============================================================================


def _run_datahub_emit_poc() -> Dict[str, object]:
    """Run datahub emit poc."""
    artifacts_dir, keep = resolve_e2e_artifacts_dir(ARTIFACTS_DIRNAME, keep_default=True)
    entries = build_catalog_entries()
    platform = env(ENV_PLATFORM, DEFAULT_PLATFORM)
    datahub_env = env(ENV_ENV, DEFAULT_ENV)
    emit = env_bool(ENV_EMIT, default=False)
    url = env(ENV_URL, DEFAULT_URL)

    payloads = [
        build_datahub_catalog_payload(entry, platform=platform, env=datahub_env)
        for entry in entries
    ]

    emitted = []
    emit_error = None
    datahub_support = datahub_available()
    if emit:
        if not datahub_support:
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
            'datahub_available': datahub_support,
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
        'datahub_available': datahub_support,
        'emitted_count': len(emitted),
        'emit_error': emit_error,
        'artifacts_dir': str(artifacts_dir),
    }
