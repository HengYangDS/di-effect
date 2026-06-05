"""Terminal architecture implementation style pilot rows.

Responsibility: expose first Rail A and Rail B BP-034 DI-Effect style pilot subjects.
Usage: import from terminal architecture contract builders and tests.
Boundary: row selection only; no migration, provider execution, backend execution, or mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_contracts.repo.style.pilots import ImplementationStylePilot
from di_effect_contracts.repo.style.pilots import build_implementation_style_pilot

# ============================================================================
# Types and Constants
# ============================================================================

REQUIRED_TERMINAL_STYLE_PILOTS = (
    'style-pilot.system.changed-scope-proof',
    'style-pilot.capability.pipeline-runtime-plan',
)
REQUIRED_TERMINAL_STYLE_PILOT_RAILS = ('system', 'capability')

# ============================================================================
# Public API
# ============================================================================


def terminal_style_pilots() -> tuple[ImplementationStylePilot, ...]:
    """Return terminal DI-Effect implementation style pilot subject records."""
    return (
        build_implementation_style_pilot(
            pilot_id='style-pilot.system.changed-scope-proof',
            rail='system',
            subject_ref='terminal.rail-a.changed-scope-proof',
            owner_package='di-effect-tooling',
            owner_ref='di_effect_tooling.repo.runtime.changed_scope',
            declaration_refs=(
                'docs/_meta/agent_directives/command_plane_convergence.json',
                'di_effect_tooling.repo.changed_scope.cli.materialize_governance_facts',
            ),
            artifact_envelope_refs=(
                'di_effect_tooling.repo.runtime.changed_scope.governance_facts.payload',
                'di_effect_tooling.repo.runtime.changed_scope.proof_graph.packet',
            ),
            typed_ir_refs=(
                'SubjectGraphIR',
                'ProofGraphIR',
                'OpenSpecChangeIR',
            ),
            effect_program_refs=(
                'changed-scope-governance-facts-materialization',
                'changed-scope-proof-selection',
            ),
            injected_handler_env_refs=(
                'governance-facts-authority-binding',
                'governance-facts-manifest-binding',
                'repo-git-state-reader',
            ),
            result_refs=(
                'di_effect_tooling.process.changed_scope.load_changed_scope_paths',
                'di_effect_tooling.repo.runtime.changed_scope.proof_graph.packet',
            ),
            evidence_bundle_refs=(
                'changed-scope-governance-facts-manifest',
                'proof-graph-packet',
            ),
            chronicle_fact_refs=(
                'ChronicleFactIR.changed-scope-proof-accepted',
                'TransitionRunOutcome.changed-scope-proof',
            ),
            pure_core_refs=(
                'di_effect_tooling.process.changed_scope.is_volatile_changed_scope_artifact_path',
                'di_effect_tooling.repo.runtime.changed_scope.resolution',
            ),
            provider_handler_refs=(
                'git-state-reader',
                'repo-file-reader',
                'pants-target-graph-target',
            ),
            generated_projection_refs=(
                'changed-scope-governance-facts-manifest',
                'agent-proof-selection-card',
            ),
            forbidden_coupling=(
                'git-diff-output-as-proof-authority',
                'pants-target-graph-owns-subject-semantics',
            ),
            deletion_test=(
                'Changed-scope pilot keeps the same ProofGraphIR subject refs when Pants replaces '
                'target selection behind the handler membrane.'
            ),
        ),
        build_implementation_style_pilot(
            pilot_id='style-pilot.capability.pipeline-runtime-plan',
            rail='capability',
            subject_ref='terminal.rail-b.pipeline-runtime-plan',
            owner_package='di-effect-data',
            owner_ref='di_effect_data.pipeline.spec.core.PipelineSpec',
            declaration_refs=(
                'di_effect_data.pipeline.spec.core.PipelineSpec',
                'di_effect_data.pipeline.dsl.builder',
            ),
            artifact_envelope_refs=(
                'di_effect_data.ir.translation.envelope',
                'di_effect_orchestration.runtime.compiled.source',
            ),
            typed_ir_refs=(
                'PipelineGraphIR',
                'QueryIR',
                'ExecutionIR',
                'CarrierPublicationIR',
            ),
            effect_program_refs=(
                'di_effect_data.pipeline.plan.compiler',
                'di_effect_orchestration.runtime.compiled.runtime_plans.'
                'build_orchestration_runtime_plan',
            ),
            injected_handler_env_refs=(
                'di_effect_data.io.runtime.execution.pipeline',
                'di_effect_orchestration.runtime.compilation',
            ),
            result_refs=(
                'di_effect_data.pipeline.plan.runtime_plans',
                'di_effect_orchestration.runtime.compiled.runtime_plans',
            ),
            evidence_bundle_refs=(
                'di_effect_contracts.repo.transitions.runtime.evidence.EvidenceBundle',
                'pipeline-quality-evidence-publication',
            ),
            chronicle_fact_refs=(
                'ChronicleFactIR.pipeline-runtime-plan-accepted',
                'TransitionRunOutcome.pipeline-runtime-plan',
            ),
            pure_core_refs=(
                'di_effect_data.pipeline.spec.normalization',
                'di_effect_data.ir.translation.pipeline.build_pipeline_ir',
            ),
            provider_handler_refs=(
                'seatunnel-runner-target',
                'dolphindb-session-target',
                'arrow-parquet-carrier-writer-target',
            ),
            generated_projection_refs=(
                'di_effect_orchestration.runtime.projections.runtime_plans',
                'openlineage-event-target',
                'openmetadata-dataset-projection-target',
            ),
            forbidden_coupling=(
                'scheduler-dag-as-authority',
                'provider-config-owns-dataset-meaning',
            ),
            deletion_test=(
                'Pipeline pilot keeps PipelineSpec and ExecutionIR semantics stable when Temporal, '
                'Dagger, SeaTunnel, or DolphinDB handlers change behind provider membranes.'
            ),
        ),
    )
