"""Transition profile scenario presets.

Responsibility: provide conservative current-LTS profile defaults for common user scenarios.
Usage: import from profile template rendering before pack selection.
Boundary: preset metadata only; no filesystem scanning, proof execution, provider execution, or IO.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Mapping

# ============================================================================
# Types and Constants
# ============================================================================

TRANSITION_PROFILE_SCENARIO_GENERIC = 'generic'
TRANSITION_PROFILE_SCENARIO_EXTERNAL_PROJECT = 'external-project'
TRANSITION_PROFILE_SCENARIO_QUANT_DATA_PLATFORM = 'quant-data-platform'
TRANSITION_PROFILE_SCENARIOS = (
    TRANSITION_PROFILE_SCENARIO_GENERIC,
    TRANSITION_PROFILE_SCENARIO_EXTERNAL_PROJECT,
    TRANSITION_PROFILE_SCENARIO_QUANT_DATA_PLATFORM,
)

# ============================================================================
# Public API
# ============================================================================


def normalize_transition_profile_scenario(value: object) -> str:
    """Return one known profile scenario id."""
    scenario_id = str(value or '').strip().lower() or TRANSITION_PROFILE_SCENARIO_GENERIC
    if scenario_id not in TRANSITION_PROFILE_SCENARIOS:
        message = 'unsupported transition profile scenario: {}'.format(scenario_id)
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
        return {
            'scenario_id': scenario_id,
            'scenario_summary': 'quant data-platform capability profile over current pipeline pack',
            'current_support': (
                'profile-driven pipeline and orchestration planning with local proof/evidence '
                'apply closure; target data engines remain downstream'
            ),
            'pack_id': 'data-pipeline',
            'rail': 'capability',
            'profile_id': 'profile.quant-data-platform',
            'subject_refs': ('pipeline.quant.factor_model',),
            'proof_set_ids': (
                'pipeline-contract-smoke',
                'pipeline-runtime-plan-smoke',
            ),
            'command_refs': (
                './di-effect test run --fast '
                'tests/unit/di_effect_data/pipeline/plan/test_pipeline_runtime_plans.py '
                'tests/unit/di_effect_orchestration/test_compiled_runtime_plans.py',
            ),
            'evidence_sink_refs': ('var/evidence/quant-data-platform',),
            'allowed_interventions': ('observe', 'advise'),
            'runtime_closure': 'local-filesystem',
            'target_domain': 'quant-data-platform',
            'provider_boundary': 'local proof/evidence closure only; no target engine execution',
        }
    return {
        'scenario_id': scenario_id,
        'scenario_summary': 'generic transition profile',
        'current_support': 'pack-specific planning and controlled transaction projection',
    }
