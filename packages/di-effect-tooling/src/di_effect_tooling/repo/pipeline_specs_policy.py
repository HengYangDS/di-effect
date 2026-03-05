"""Pipeline specs policy helpers.

Responsibility: Load pipeline spec validation defaults from policy TOML.
Usage: Import constants in pipeline spec checks.
Boundary: Parse policy file with safe fallbacks.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Sequence
from typing import Tuple

from di_effect_tooling.repo.policy_loader import load_toml_policy

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'PIPELINE_SPECS_BUILDERS',
    'PIPELINE_SPECS_IGNORED_ISSUE_KEYS',
    'PIPELINE_SPECS_POLICY_DEFAULT_PATH',
    'PIPELINE_SPECS_POLICY_ENV',
    'PIPELINE_SPECS_POLICY_PATH',
    'PIPELINE_SPECS_VALIDATION_PROFILE',
    'PIPELINE_SPECS_VALIDATION_STRICT',
]

# ============================================================================
# Types and Constants
# ============================================================================

PIPELINE_SPECS_POLICY_ENV = 'DI_EFFECT_PIPELINE_SPECS_POLICY_PATH'
PIPELINE_SPECS_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/pipeline_specs.toml')
PIPELINE_SPECS_POLICY_PATH = PIPELINE_SPECS_POLICY_DEFAULT_PATH.as_posix()

_DEFAULT_VALIDATION_STRICT = True
_DEFAULT_VALIDATION_PROFILE = 'base'
_DEFAULT_IGNORED_ISSUE_KEYS = ('edges.redundant',)
_ALLOWED_BUILDER_MODES = ('base_dir', 'base_dir_db_csv', 'no_args')
_DEFAULT_BUILDERS = (
    (
        'multi_sink_poc',
        'examples.data_fusion.multi_sink',
        'build_multi_sink_poc',
        'base_dir',
    ),
    (
        'object_store_to_db_poc',
        'examples.data_ingestion.hybrid_storage',
        'build_object_store_to_db_poc',
        'base_dir',
    ),
    (
        'db_to_object_store_poc',
        'examples.data_ingestion.hybrid_storage',
        'build_db_to_object_store_poc',
        'base_dir',
    ),
    (
        'rdbms_poc',
        'examples.data_ingestion.rdbms_connector',
        'build_rdbms_poc',
        'base_dir',
    ),
    (
        'multi_source_fusion_poc',
        'examples.data_fusion.multi_source_fusion',
        'build_multi_source_poc',
        'base_dir_db_csv',
    ),
    (
        'multi_source_pit_poc',
        'examples.data_fusion.multi_source_pit',
        'build_multi_source_pit_poc',
        'base_dir',
    ),
    (
        'cdc_pit_poc',
        'examples.cdc_and_pit.cdc_to_pit',
        'build_cdc_pit_poc',
        'base_dir',
    ),
    (
        'binlog_cdc_pit_poc',
        'examples.cdc_and_pit.binlog_realtime',
        'build_binlog_cdc_poc',
        'base_dir',
    ),
    (
        'quant_daily_airflow_pipeline',
        'examples.quant_scenarios._daily_factor_pipeline.airflow',
        '_build_quant_daily_airflow_pipeline',
        'no_args',
    ),
    (
        'stage1_monitoring_spec',
        'examples.advanced_production.monitoring',
        'build_stage1_monitoring_spec',
        'no_args',
    ),
    (
        'stage2_governance_spec',
        'examples.advanced_production.governance',
        'build_stage2_governance_spec',
        'no_args',
    ),
    (
        'stage3_streaming_spec',
        'examples.advanced_production.streaming',
        'build_stage3_streaming_spec',
        'no_args',
    ),
    (
        'stage5_feature_store_spec',
        'examples.advanced_production.feature_store',
        'build_stage5_feature_store_spec',
        'no_args',
    ),
    (
        'orchestration_minimal',
        'examples.dsl_and_pipelines.pipeline',
        'build_spec',
        'no_args',
    ),
)

# ============================================================================
# Private Helpers
# ============================================================================


def _as_string_tuple(raw: object, *, fallback: Sequence[str]) -> Tuple[str, ...]:
    """Convert a raw list into normalized tuple of strings.

    Args:
        raw (object): Candidate list payload.
        fallback (Sequence[str]): Fallback tuple source.

    Returns:
        Tuple[str, ...]: Normalized string tuple.
    """
    if not isinstance(raw, list):
        return tuple(fallback)
    values = []
    for item in raw:
        if not isinstance(item, str):
            continue
        token = item.strip()
        if token:
            values.append(token)
    return tuple(values) if values else tuple(fallback)


def _as_bool(raw: object, *, fallback: bool) -> bool:
    """Convert boolean-like input to bool.

    Args:
        raw (object): Candidate boolean value.
        fallback (bool): Fallback boolean value.

    Returns:
        bool: Parsed boolean value.
    """
    if isinstance(raw, bool):
        return raw
    if isinstance(raw, str):
        token = raw.strip().lower()
        if token in {'1', 'true', 'yes', 'y', 'on'}:
            return True
        if token in {'0', 'false', 'no', 'n', 'off'}:
            return False
    return fallback


def _parse_builders(raw: object) -> Tuple[Tuple[str, str, str, str], ...]:
    """Parse spec builder rows.

    Args:
        raw (object): Raw ``[[spec_builders]]`` payload.

    Returns:
        Tuple[Tuple[str, str, str, str], ...]: Parsed builder rows.
    """
    if not isinstance(raw, list):
        return tuple(_DEFAULT_BUILDERS)
    rows = []
    for item in raw:
        if not isinstance(item, dict):
            continue
        label = item.get('label')
        module = item.get('module')
        callable_name = item.get('callable')
        mode = item.get('mode')
        if (
            not isinstance(label, str)
            or not isinstance(module, str)
            or not isinstance(callable_name, str)
            or not isinstance(mode, str)
        ):
            continue
        label_token = label.strip()
        module_token = module.strip()
        callable_token = callable_name.strip()
        mode_token = mode.strip()
        if not label_token or not module_token or not callable_token:
            continue
        if mode_token not in _ALLOWED_BUILDER_MODES:
            continue
        rows.append((label_token, module_token, callable_token, mode_token))
    return tuple(rows) if rows else tuple(_DEFAULT_BUILDERS)


def _apply_payload(payload: dict) -> None:
    """Apply loaded policy payload to module globals.

    Args:
        payload (dict): Parsed policy payload.
    """
    global PIPELINE_SPECS_VALIDATION_STRICT  # noqa: PLW0603
    global PIPELINE_SPECS_VALIDATION_PROFILE  # noqa: PLW0603
    global PIPELINE_SPECS_IGNORED_ISSUE_KEYS  # noqa: PLW0603
    global PIPELINE_SPECS_BUILDERS  # noqa: PLW0603

    validation = payload.get('validation')
    if isinstance(validation, dict):
        PIPELINE_SPECS_VALIDATION_STRICT = _as_bool(
            validation.get('strict'),
            fallback=_DEFAULT_VALIDATION_STRICT,
        )
        raw_profile = validation.get('profile')
        if isinstance(raw_profile, str) and raw_profile.strip():
            PIPELINE_SPECS_VALIDATION_PROFILE = raw_profile.strip()
        PIPELINE_SPECS_IGNORED_ISSUE_KEYS = _as_string_tuple(
            validation.get('ignored_issue_keys'),
            fallback=_DEFAULT_IGNORED_ISSUE_KEYS,
        )

    PIPELINE_SPECS_BUILDERS = _parse_builders(payload.get('spec_builders'))


# ============================================================================
# Module State
# ============================================================================

PIPELINE_SPECS_VALIDATION_STRICT = _DEFAULT_VALIDATION_STRICT
PIPELINE_SPECS_VALIDATION_PROFILE = _DEFAULT_VALIDATION_PROFILE
PIPELINE_SPECS_IGNORED_ISSUE_KEYS = tuple(_DEFAULT_IGNORED_ISSUE_KEYS)
PIPELINE_SPECS_BUILDERS = tuple(_DEFAULT_BUILDERS)

_POLICY_PAYLOAD = load_toml_policy(
    env_key=PIPELINE_SPECS_POLICY_ENV,
    default_rel=PIPELINE_SPECS_POLICY_DEFAULT_PATH,
)
if _POLICY_PAYLOAD is not None:
    _apply_payload(_POLICY_PAYLOAD)
