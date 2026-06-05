"""Transition profile scenario presets.

Responsibility: provide conservative current-LTS profile defaults for common user scenarios.
Usage: import from profile template rendering before pack selection.
Boundary: preset metadata only; no filesystem scanning, proof execution, provider execution, or IO.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping

# ============================================================================
# Types and Constants
# ============================================================================

TRANSITION_PROFILE_SCENARIO_GENERIC = 'generic'
TRANSITION_PROFILE_SCENARIO_EXTERNAL_PROJECT = 'external-project'
TRANSITION_PROFILE_SCENARIO_QUANT_DATA_PLATFORM = 'quant-data-platform'
TRANSITION_PROFILE_SCENARIO_QUANT_RESEARCH_WORKCELL = 'quant-research-workcell'
TRANSITION_PROFILE_SCENARIO_QUANT_DAILY_FACTOR = 'quant-daily-factor'
TRANSITION_PROFILE_SCENARIO_QUANT_FUNDAMENTAL_PIT = 'quant-fundamental-pit'
TRANSITION_PROFILE_SCENARIO_QUANT_MINUTE_BARS = 'quant-minute-bars'
TRANSITION_PROFILE_SCENARIO_QUANT_TICK_SNAPSHOT = 'quant-tick-snapshot'
TRANSITION_PROFILE_SCENARIOS = (
    TRANSITION_PROFILE_SCENARIO_GENERIC,
    TRANSITION_PROFILE_SCENARIO_EXTERNAL_PROJECT,
    TRANSITION_PROFILE_SCENARIO_QUANT_DATA_PLATFORM,
    TRANSITION_PROFILE_SCENARIO_QUANT_RESEARCH_WORKCELL,
    TRANSITION_PROFILE_SCENARIO_QUANT_DAILY_FACTOR,
    TRANSITION_PROFILE_SCENARIO_QUANT_FUNDAMENTAL_PIT,
    TRANSITION_PROFILE_SCENARIO_QUANT_MINUTE_BARS,
    TRANSITION_PROFILE_SCENARIO_QUANT_TICK_SNAPSHOT,
)

# ============================================================================
# Public API
# ============================================================================


def normalize_transition_profile_scenario(value: object) -> str:
    """Return one known profile scenario id."""
    scenario_id = str(value or '').strip().lower() or TRANSITION_PROFILE_SCENARIO_GENERIC
    if scenario_id not in TRANSITION_PROFILE_SCENARIOS:
        message = f'unsupported transition profile scenario: {scenario_id}'
        raise ValueError(message)
    return scenario_id


def transition_profile_scenario_defaults(value: object) -> Mapping[str, object]:
    """Return conservative current-LTS defaults for one profile scenario."""
    scenario_id = normalize_transition_profile_scenario(value)
    if scenario_id == TRANSITION_PROFILE_SCENARIO_EXTERNAL_PROJECT:
        return {
            'scenario_id': scenario_id,
            'scenario_summary': 'external project governance observe/advise boundary',
            'current_support': 'governance profile planning and controlled transaction projection',
            'pack_id': 'governance',
            'rail': 'governance',
            'profile_id': 'profile.external-project',
            'subject_refs': ('project.external',),
            'proof_set_ids': ('external-runtime-smoke',),
            'command_refs': (
                'di-effect repo governance external-run --profile governance-profile.json '
                '--filesystem-runtime',
            ),
            'evidence_sink_refs': ('var/evidence/external-runtime-profile',),
            'allowed_interventions': ('observe', 'advise'),
        }
    if scenario_id == TRANSITION_PROFILE_SCENARIO_QUANT_DATA_PLATFORM:
        return _quant_scenario(
            scenario_id=scenario_id,
            summary='quant data-platform capability profile over current pipeline pack',
            data_temporality='mixed-planning',
            profile_id='profile.quant-data-platform',
            subject_refs=('pipeline.quant.factor_model',),
            proof_set_ids=('pipeline-contract-smoke', 'pipeline-runtime-plan-smoke'),
            command_refs=(
                './di-effect test run --fast '
                'tests/unit/di_effect_data/pipeline/plan/test_pipeline_runtime_plans.py '
                'tests/unit/di_effect_orchestration/test_compiled_runtime_plans.py',
            ),
            evidence_sink='var/evidence/quant-data-platform',
        )
    if scenario_id == TRANSITION_PROFILE_SCENARIO_QUANT_RESEARCH_WORKCELL:
        return _quant_scenario(
            scenario_id=scenario_id,
            summary='dataset feature backtest research workcell over the current pipeline pack',
            data_temporality='research-workcell',
            profile_id='profile.quant-research-workcell',
            subject_refs=(
                'pipeline.quant.dataset',
                'pipeline.quant.feature_set',
                'pipeline.quant.backtest',
            ),
            proof_set_ids=('quant-research-workcell-smoke',),
            command_refs=(
                './di-effect repo transition profile-template '
                '--scenario quant-research-workcell --output json',
            ),
            evidence_sink='var/evidence/quant-research-workcell',
        )
    if scenario_id == TRANSITION_PROFILE_SCENARIO_QUANT_DAILY_FACTOR:
        return _quant_scenario(
            scenario_id=scenario_id,
            summary='daily factor pipeline capability profile over the current example',
            data_temporality='daily',
            profile_id='profile.quant-daily-factor',
            subject_refs=('pipeline.a_share_daily_factor',),
            proof_set_ids=('quant-daily-factor-example',),
            command_refs=(
                'di-effect repo workflow examples '
                '--example examples/data_platform/quant/daily_factor_pipeline.py',
            ),
            evidence_sink='var/evidence/quant-daily-factor',
        )
    if scenario_id == TRANSITION_PROFILE_SCENARIO_QUANT_FUNDAMENTAL_PIT:
        return _quant_scenario(
            scenario_id=scenario_id,
            summary='fundamental PIT capability profile over the current example',
            data_temporality='point-in-time',
            profile_id='profile.quant-fundamental-pit',
            subject_refs=('pipeline.a_share_fundamental_pit',),
            proof_set_ids=('quant-fundamental-pit-example',),
            command_refs=(
                'di-effect repo workflow examples '
                '--example examples/data_platform/quant/fundamental_pit.py',
            ),
            evidence_sink='var/evidence/quant-fundamental-pit',
        )
    if scenario_id == TRANSITION_PROFILE_SCENARIO_QUANT_MINUTE_BARS:
        return _quant_scenario(
            scenario_id=scenario_id,
            summary='minute bars capability profile over the current example',
            data_temporality='minute',
            profile_id='profile.quant-minute-bars',
            subject_refs=('pipeline.a_share_minute_bars',),
            proof_set_ids=('quant-minute-bars-example',),
            command_refs=(
                'di-effect repo workflow examples '
                '--example examples/data_platform/quant/minute_bars.py',
            ),
            evidence_sink='var/evidence/quant-minute-bars',
        )
    if scenario_id == TRANSITION_PROFILE_SCENARIO_QUANT_TICK_SNAPSHOT:
        return _quant_scenario(
            scenario_id=scenario_id,
            summary='tick snapshot capability profile over the current example',
            data_temporality='tick-snapshot',
            profile_id='profile.quant-tick-snapshot',
            subject_refs=('pipeline.a_share_tick_snapshot',),
            proof_set_ids=('quant-tick-snapshot-example',),
            command_refs=(
                'di-effect repo workflow examples '
                '--example examples/data_platform/quant/tick_snapshot.py',
            ),
            evidence_sink='var/evidence/quant-tick-snapshot',
        )
    return {
        'scenario_id': scenario_id,
        'scenario_summary': 'generic transition profile',
        'current_support': 'pack-specific planning and controlled transaction projection',
    }


# ============================================================================
# Private Helpers
# ============================================================================


def _quant_scenario(
    *,
    scenario_id: str,
    summary: str,
    data_temporality: str,
    profile_id: str,
    subject_refs: object,
    proof_set_ids: object,
    command_refs: object,
    evidence_sink: str,
) -> Mapping[str, object]:
    return {
        'scenario_id': scenario_id,
        'scenario_summary': summary,
        'current_support': (
            'profile-driven pipeline planning with local proof/evidence apply closure; '
            'target data engines remain downstream'
        ),
        'pack_id': 'data-pipeline',
        'rail': 'capability',
        'profile_id': profile_id,
        'subject_refs': subject_refs,
        'proof_set_ids': proof_set_ids,
        'command_refs': command_refs,
        'evidence_sink_refs': (evidence_sink,),
        'allowed_interventions': ('observe', 'advise'),
        'runtime_closure': 'local-filesystem',
        'target_domain': 'quant-data-platform',
        'capability_domain': 'quant-data-platform',
        'data_temporality': data_temporality,
        'adapter_gate': 'future-provider-adapter-required',
        'agentic_context_surface': 'transition-workcell-capsule',
        'current_lts_execution': 'local proof/evidence closure only',
        'target_engine_execution': 'unsupported-current-lts',
        'provider_boundary': 'local proof/evidence closure only; no target engine execution',
    }
