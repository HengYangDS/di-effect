"""Terminal architecture implementation style audit rows.

Responsibility: expose BP-034 DI-Effect style audit records for terminal migration planning.
Usage: import from terminal architecture contract builders and tests.
Boundary: row selection only; no source scanning, migration, provider execution, or mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_contracts.repo.style.audits import STYLE_SURFACE_ADAPTER
from di_effect_contracts.repo.style.audits import STYLE_SURFACE_CLI
from di_effect_contracts.repo.style.audits import STYLE_SURFACE_DATA_PIPELINE
from di_effect_contracts.repo.style.audits import STYLE_SURFACE_POLICY
from di_effect_contracts.repo.style.audits import STYLE_SURFACE_RUNNER
from di_effect_contracts.repo.style.audits import STYLE_SURFACE_SERVICE
from di_effect_contracts.repo.style.audits import ImplementationStyleAudit

# ============================================================================
# Types and Constants
# ============================================================================

REQUIRED_TERMINAL_STYLE_AUDITS = (
    'style.cli.command-surfaces',
    'style.runners.transition-execution',
    'style.services.semantic-core',
    'style.policy.rule-evaluation',
    'style.adapters.provider-membranes',
    'style.data-pipelines.ir-lowering',
)
REQUIRED_TERMINAL_STYLE_SURFACES = (
    STYLE_SURFACE_CLI,
    STYLE_SURFACE_RUNNER,
    STYLE_SURFACE_SERVICE,
    STYLE_SURFACE_POLICY,
    STYLE_SURFACE_ADAPTER,
    STYLE_SURFACE_DATA_PIPELINE,
)

# ============================================================================
# Public API
# ============================================================================


def terminal_style_audits() -> tuple[ImplementationStyleAudit, ...]:
    """Return terminal DI-Effect implementation style audit records."""
    return (
        ImplementationStyleAudit(
            audit_id='style.cli.command-surfaces',
            rail='system',
            surface_kind=STYLE_SURFACE_CLI,
            owner_package='di-effect-cli',
            owner_ref='di_effect_cli.pkgdata.command_plane.registry.catalog',
            current_risk='parser callbacks and command semantics can couple at leaf surfaces',
            terminal_rewrite='CLI parses declarations; service or effect program owns behavior',
            pure_core_candidates=(
                'argument-normalization',
                'command-registry-selection',
            ),
            effect_program_candidates=(
                'command-behavior-execution',
                'proof-command-orchestration',
            ),
            provider_handler_candidates=(
                'terminal-io',
                'filesystem-output',
                'subprocess-runner',
            ),
            generated_projection_candidates=(
                'command-catalog',
                'help-contract',
                'agent-command-card',
            ),
            local_mechanism_deletion_candidates=(
                'parser-local-semantic-branching',
                'duplicated-help-metadata',
            ),
            proof_closure='registry, help-contract, smoke, and command behavior parity tests',
            forbidden_coupling=(
                'parser-shell-owns-domain-semantics',
                'cli-callback-direct-provider-mutation',
            ),
        ),
        ImplementationStyleAudit(
            audit_id='style.runners.transition-execution',
            rail='system',
            surface_kind=STYLE_SURFACE_RUNNER,
            owner_package='di-effect-tooling',
            owner_ref='di_effect_tooling.repo.transitions',
            current_risk='sequencing and failure classification can stay local to each runner',
            terminal_rewrite='runner invokes TransitionPlanIR or EffectProgram and returns Result',
            pure_core_candidates=(
                'transition-plan-normalization',
                'failure-classification',
            ),
            effect_program_candidates=(
                'transition-run',
                'proof-run',
                'evidence-publication',
            ),
            provider_handler_candidates=(
                'local-filesystem-runtime',
                'temporal-runtime',
                'dagger-runtime',
            ),
            generated_projection_candidates=(
                'workcell',
                'evidence-bundle',
                'chronicle-fact-projection',
            ),
            local_mechanism_deletion_candidates=(
                'runner-local-step-dag',
                'ad-hoc-error-envelope',
            ),
            proof_closure='transition contract tests, failure fixtures, and replay proof',
            forbidden_coupling=(
                'runner-owns-transition-semantics',
                'runtime-log-as-chronicle-fact',
            ),
        ),
        ImplementationStyleAudit(
            audit_id='style.services.semantic-core',
            rail='shared',
            surface_kind=STYLE_SURFACE_SERVICE,
            owner_package='di-effect-governance',
            owner_ref='di_effect_governance.kernel',
            current_risk='service classes can mix semantic decisions with provider clients',
            terminal_rewrite='service core stays pure or effectful; provider client is handler env',
            pure_core_candidates=(
                'subject-decision',
                'contract-normalization',
                'recommendation-ranking',
            ),
            effect_program_candidates=(
                'governance-transition',
                'capability-transition',
            ),
            provider_handler_candidates=(
                'tracker-client',
                'metadata-client',
                'chronicle-store',
            ),
            generated_projection_candidates=(
                'advice-artifact',
                'status-summary',
                'subject-card',
            ),
            local_mechanism_deletion_candidates=(
                'service-owned-sdk-state',
                'inline-provider-retry-policy',
            ),
            proof_closure='service core unit tests plus provider membrane negative tests',
            forbidden_coupling=(
                'sdk-payload-owns-subject-state',
                'service-method-mutates-provider-without-effect',
            ),
        ),
        ImplementationStyleAudit(
            audit_id='style.policy.rule-evaluation',
            rail='system',
            surface_kind=STYLE_SURFACE_POLICY,
            owner_package='di-effect-tooling',
            owner_ref='di_effect_tooling.repo.policy',
            current_risk='TOML or JSON configuration and Python predicates can split authority',
            terminal_rewrite='config declares, compiler normalizes, rule engine evaluates',
            pure_core_candidates=(
                'policy-config-normalization',
                'rule-artifact-compilation',
            ),
            effect_program_candidates=(
                'policy-check-execution',
                'violation-report-publication',
            ),
            provider_handler_candidates=(
                'repo-file-reader',
                'git-state-reader',
                'external-tool-runner',
            ),
            generated_projection_candidates=(
                'policy-catalog',
                'check-surface-report',
                'capability-profile',
            ),
            local_mechanism_deletion_candidates=(
                'parallel-config-parser',
                'stringly-typed-rule-switch',
            ),
            proof_closure='policy fixture tests and negative boundary checks',
            forbidden_coupling=(
                'config-file-owns-runtime-semantics',
                'provider-native-policy-core',
            ),
        ),
        ImplementationStyleAudit(
            audit_id='style.adapters.provider-membranes',
            rail='shared',
            surface_kind=STYLE_SURFACE_ADAPTER,
            owner_package='di-effect-adapters',
            owner_ref='di_effect_adapters',
            current_risk='SDK payloads can leak into domain decisions across adapter boundaries',
            terminal_rewrite='membrane maps artifact or IR to provider payload and neutral result',
            pure_core_candidates=(
                'neutral-payload-normalization',
                'provider-error-classification',
            ),
            effect_program_candidates=(
                'adapter-call',
                'provider-read',
                'provider-write-when-authorized',
            ),
            provider_handler_candidates=(
                'sdk-client',
                'credential-resolver',
                'network-session',
            ),
            generated_projection_candidates=(
                'provider-capability-summary',
                'adapter-evidence-ref',
            ),
            local_mechanism_deletion_candidates=(
                'domain-state-inside-sdk-wrapper',
                'forwarding-compatibility-shell',
            ),
            proof_closure='adapter protocol tests, import-boundary checks, and deletion drill',
            forbidden_coupling=(
                'provider-object-crosses-neutral-port',
                'adapter-owns-contract-truth',
            ),
        ),
        ImplementationStyleAudit(
            audit_id='style.data-pipelines.ir-lowering',
            rail='capability',
            surface_kind=STYLE_SURFACE_DATA_PIPELINE,
            owner_package='di-effect-data',
            owner_ref='di_effect_data.platform',
            current_risk='pipeline, query, workflow, and provider configs can drift',
            terminal_rewrite='PipelineGraphIR, QueryIR, and ExecutionIR split semantic roles',
            pure_core_candidates=(
                'dataset-contract-normalization',
                'pipeline-graph-validation',
                'query-intent-normalization',
            ),
            effect_program_candidates=(
                'pipeline-execution-binding',
                'quality-evidence-publication',
            ),
            provider_handler_candidates=(
                'seatunnel-runner',
                'dolphindb-session',
                'arrow-parquet-carrier-writer',
            ),
            generated_projection_candidates=(
                'execution-artifact',
                'lineage-event',
                'metadata-projection',
            ),
            local_mechanism_deletion_candidates=(
                'scheduler-dag-as-authority',
                'warehouse-table-as-only-truth',
            ),
            proof_closure='pipeline IR fixtures, PIT leakage tests, and cold-carrier replay',
            forbidden_coupling=(
                'provider-config-owns-dataset-meaning',
                'query-engine-plan-owns-all-ir',
            ),
        ),
    )
