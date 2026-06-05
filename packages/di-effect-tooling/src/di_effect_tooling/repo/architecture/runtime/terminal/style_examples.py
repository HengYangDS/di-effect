"""Terminal architecture implementation style guide examples.

Responsibility: expose BP-034 DI-Effect style examples for parser, adapter, and capability surfaces.
Usage: import from terminal architecture contract builders and tests.
Boundary: row selection only; no source scanning, migration, provider execution, or mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_contracts.repo.style.audits import STYLE_SURFACE_ADAPTER
from di_effect_contracts.repo.style.audits import STYLE_SURFACE_CLI
from di_effect_contracts.repo.style.audits import STYLE_SURFACE_DATA_PIPELINE
from di_effect_contracts.repo.style.examples import ImplementationStyleExample
from di_effect_contracts.repo.style.examples import build_implementation_style_example

# ============================================================================
# Types and Constants
# ============================================================================

REQUIRED_TERMINAL_STYLE_EXAMPLES = (
    'style-example.cli.declaration-shell',
    'style-example.adapter.provider-membrane',
    'style-example.data-pipeline.runtime-plan',
)
REQUIRED_TERMINAL_STYLE_EXAMPLE_SURFACES = (
    STYLE_SURFACE_CLI,
    STYLE_SURFACE_ADAPTER,
    STYLE_SURFACE_DATA_PIPELINE,
)
REQUIRED_TERMINAL_STYLE_EXAMPLE_RAILS = ('system', 'shared', 'capability')

# ============================================================================
# Public API
# ============================================================================


def terminal_style_examples() -> tuple[ImplementationStyleExample, ...]:
    """Return terminal DI-Effect implementation style guide example records."""
    return (
        build_implementation_style_example(
            example_id='style-example.cli.declaration-shell',
            rail='system',
            surface_kind=STYLE_SURFACE_CLI,
            owner_package='di-effect-cli',
            owner_ref='di_effect_cli.command_plane',
            declaration_ref='command-plane invocation tokens and typed command declaration',
            artifact_envelope_ref='command catalog entry with source refs and normalized metadata',
            typed_ir_ref='OpenSpecChangeIR or ProofGraphIR command intent',
            effect_program_ref='command behavior selected by registry, not parser callback',
            injected_handler_env_ref='terminal IO, repo root, filesystem, and subprocess handlers',
            result_ref='Result payload or typed command outcome',
            evidence_bundle_ref='help-contract, smoke, or proof-command evidence bundle',
            chronicle_fact_ref='ChronicleFactIR.command-proof-accepted',
            allowed_edge_refs=(
                'argument parsing',
                'config and env default projection',
                'command registry lookup',
            ),
            forbidden_patterns=(
                'parser-callback-owns-domain-semantics',
                'cli-callback-direct-provider-mutation',
            ),
            proof_refs=(
                'command registry tests',
                'help-contract tests',
                'CLI smoke tests',
            ),
            deletion_test=(
                'Parser shell can change from Typer to Cyclopts or another CLI framework while '
                'the command declaration and effect program refs stay stable.'
            ),
        ),
        build_implementation_style_example(
            example_id='style-example.adapter.provider-membrane',
            rail='shared',
            surface_kind=STYLE_SURFACE_ADAPTER,
            owner_package='di-effect-adapters',
            owner_ref='di_effect_adapters',
            declaration_ref='neutral port contract and provider capability declaration',
            artifact_envelope_ref='provider payload envelope with source refs and digest',
            typed_ir_ref='ProviderMembraneIR or ServiceBoundaryIR',
            effect_program_ref='adapter read/write effect with explicit failure channel',
            injected_handler_env_ref='SDK client, credential resolver, and network session handlers',
            result_ref='neutral adapter result or classified provider error',
            evidence_bundle_ref='adapter protocol proof and provider membrane negative evidence',
            chronicle_fact_ref='ChronicleFactIR.provider-membrane-proof-accepted',
            allowed_edge_refs=(
                'SDK payload mapping',
                'credential and session resolution',
                'provider retry inside handler env',
            ),
            forbidden_patterns=(
                'provider-object-crosses-neutral-port',
                'adapter-owns-contract-truth',
            ),
            proof_refs=(
                'provider boundary tests',
                'adapter protocol tests',
                'import-boundary checks',
            ),
            deletion_test=(
                'Provider SDK adapter can be removed or replaced while the neutral port contract '
                'and effect program remain authoritative.'
            ),
        ),
        build_implementation_style_example(
            example_id='style-example.data-pipeline.runtime-plan',
            rail='capability',
            surface_kind=STYLE_SURFACE_DATA_PIPELINE,
            owner_package='di-effect-data',
            owner_ref='di_effect_data.pipeline.spec.core.PipelineSpec',
            declaration_ref='PipelineSpec, DatasetContract, and source contract declarations',
            artifact_envelope_ref='pipeline artifact envelope and compiled orchestration source',
            typed_ir_ref='PipelineGraphIR, QueryIR, ExecutionIR, and CarrierPublicationIR',
            effect_program_ref='pipeline runtime-plan compiler and execution binding',
            injected_handler_env_ref='local, Temporal, Dagger, SeaTunnel, or DolphinDB handler env',
            result_ref='provider-neutral runtime plan or execution result',
            evidence_bundle_ref='quality, lineage, metadata, and carrier publication evidence',
            chronicle_fact_ref='ChronicleFactIR.pipeline-runtime-plan-accepted',
            allowed_edge_refs=(
                'provider runner binding',
                'carrier writer binding',
                'metadata and lineage projection',
            ),
            forbidden_patterns=(
                'scheduler-dag-as-authority',
                'provider-config-owns-dataset-meaning',
            ),
            proof_refs=(
                'pipeline IR fixtures',
                'PIT leakage negative tests',
                'carrier replay tests',
            ),
            deletion_test=(
                'Execution handlers can change without changing PipelineSpec, typed IR, or '
                'publication contract semantics.'
            ),
        ),
    )
