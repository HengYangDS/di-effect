"""Terminal architecture implementation style policy gates.

Responsibility: expose BP-034 style-gate rows for parser, adapter, and capability boundaries.
Usage: import from terminal architecture contract builders and tests.
Boundary: row selection only; no source scanning, migration, provider execution, or mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_contracts.repo.style.audits import STYLE_SURFACE_ADAPTER
from di_effect_contracts.repo.style.audits import STYLE_SURFACE_CLI
from di_effect_contracts.repo.style.audits import STYLE_SURFACE_DATA_PIPELINE
from di_effect_contracts.repo.style.gates import STYLE_GATE_MODE_LINT
from di_effect_contracts.repo.style.gates import STYLE_GATE_MODE_POLICY
from di_effect_contracts.repo.style.gates import ImplementationStyleGate
from di_effect_contracts.repo.style.gates import build_implementation_style_gate

# ============================================================================
# Types and Constants
# ============================================================================

REQUIRED_TERMINAL_STYLE_GATES = (
    'style-gate.cli.parser-shell-semantics',
    'style-gate.adapter.provider-membrane-semantics',
    'style-gate.data-pipeline.runtime-binding-semantics',
)
REQUIRED_TERMINAL_STYLE_GATE_SURFACES = (
    STYLE_SURFACE_CLI,
    STYLE_SURFACE_ADAPTER,
    STYLE_SURFACE_DATA_PIPELINE,
)

# ============================================================================
# Public API
# ============================================================================


def terminal_style_gates() -> tuple[ImplementationStyleGate, ...]:
    """Return terminal DI-Effect implementation style policy gate records."""
    return (
        build_implementation_style_gate(
            gate_id='style-gate.cli.parser-shell-semantics',
            rail='system',
            surface_kind=STYLE_SURFACE_CLI,
            gate_mode=STYLE_GATE_MODE_POLICY,
            owner_package='di-effect-cli',
            owner_ref='di_effect_cli.command_plane',
            example_refs=('style-example.cli.declaration-shell',),
            allowed_edge_refs=(
                'argument parsing',
                'config and env default projection',
                'command registry lookup',
            ),
            forbidden_pattern_refs=(
                'parser-callback-owns-domain-semantics',
                'cli-callback-direct-provider-mutation',
            ),
            enforcement_refs=(
                'di-effect repo check cli framework',
                'di-effect repo check cli help-contract',
                'di-effect repo check boundaries execution',
            ),
            proof_tool_refs=(
                'command registry tests',
                'help-contract tests',
                'CLI smoke tests',
            ),
            negative_fixture_refs=(
                'tests/unit/di_effect_tooling/repo/policy/checks/cli/interface/test_config.py',
                'tests/unit/di_effect_tooling/repo/policy/checks/cli/boundaries/'
                'test_import_contracts.py',
            ),
            deletion_test=(
                'A parser framework change must preserve the same command declaration and '
                'effect-program refs while CLI boundary checks still reject semantic callback drift.'
            ),
        ),
        build_implementation_style_gate(
            gate_id='style-gate.adapter.provider-membrane-semantics',
            rail='shared',
            surface_kind=STYLE_SURFACE_ADAPTER,
            gate_mode=STYLE_GATE_MODE_POLICY,
            owner_package='di-effect-adapters',
            owner_ref='di_effect_adapters',
            example_refs=('style-example.adapter.provider-membrane',),
            allowed_edge_refs=(
                'SDK payload mapping',
                'credential and session resolution',
                'provider retry inside handler env',
            ),
            forbidden_pattern_refs=(
                'provider-object-crosses-neutral-port',
                'adapter-owns-contract-truth',
            ),
            enforcement_refs=(
                'di-effect repo check boundaries execution',
                'di-effect repo check governance convergence-shape --strict',
                'di-effect repo check layout module-layout',
            ),
            proof_tool_refs=(
                'provider boundary tests',
                'adapter protocol tests',
                'import-boundary checks',
            ),
            negative_fixture_refs=(
                'openspec/specs/provider-boundaries/spec.md',
                'tests/unit/di_effect_tooling/repo/policy/checks/cli/boundaries/'
                'test_import_contracts.py',
            ),
            deletion_test=(
                'A provider SDK adapter removal must leave neutral port contracts, effect programs, '
                'and provider-boundary negative tests intact.'
            ),
        ),
        build_implementation_style_gate(
            gate_id='style-gate.data-pipeline.runtime-binding-semantics',
            rail='capability',
            surface_kind=STYLE_SURFACE_DATA_PIPELINE,
            gate_mode=STYLE_GATE_MODE_LINT,
            owner_package='di-effect-data',
            owner_ref='di_effect_data.pipeline.spec.core.PipelineSpec',
            example_refs=('style-example.data-pipeline.runtime-plan',),
            allowed_edge_refs=(
                'provider runner binding',
                'carrier writer binding',
                'metadata and lineage projection',
            ),
            forbidden_pattern_refs=(
                'scheduler-dag-as-authority',
                'provider-config-owns-dataset-meaning',
            ),
            enforcement_refs=(
                'di-effect repo check boundaries execution',
                'di-effect repo check layout module-layout',
                'pipeline IR fixture tests',
            ),
            proof_tool_refs=(
                'pipeline IR fixtures',
                'PIT leakage negative tests',
                'carrier replay tests',
            ),
            negative_fixture_refs=(
                'tests/snapshots/unit/di_effect_data/test_pipeline_contract/'
                'pipeline_validation_contract.json',
                'tests/unit/di_effect_orchestration/test_export_boundaries.py',
            ),
            deletion_test=(
                'A scheduler or runtime handler replacement must keep PipelineSpec, typed IR, and '
                'publication contract semantics stable.'
            ),
        ),
    )
