"""Enforce shared artifact-path defaults for migrated autonomy/opportunity scripts."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.check_reporting import emit_check_failure_report
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

_AUTONOMY_IMPORT_TOKEN = 'di_effect_tooling.repo.autonomy_defaults'
_OPPORTUNITY_IMPORT_TOKEN = 'di_effect_tooling.repo.opportunity_defaults'

_AUTONOMY_TARGETS: Sequence[str] = (
    'scripts/maintenance/assess_temporal_migration.py',
    'scripts/maintenance/audit_process_lifecycle.py',
    'scripts/maintenance/autonomy_service_registry.py',
    'scripts/maintenance/capture_runtime_process_inventory.py',
    'scripts/maintenance/cleanup_host_runtime_residue.py',
    'scripts/maintenance/generate_temporal_capacity_report.py',
    'scripts/maintenance/maintain_autonomy_memory.py',
    'scripts/maintenance/manage_autonomy_runtime.py',
    'scripts/maintenance/manage_autonomy_service.py',
    'scripts/maintenance/manage_temporal_runtime.py',
    'scripts/maintenance/manage_temporal_schedules.py',
    'scripts/maintenance/run_autonomy_foundation_rollout.py',
    'scripts/maintenance/run_autonomy_full_rollout.py',
    'scripts/maintenance/run_cutover_stage_rollout.py',
    'scripts/maintenance/run_diff_validation.py',
    'scripts/maintenance/run_temporal_governance_cycle.py',
    'scripts/maintenance/run_temporal_worker.py',
    'scripts/run/run_problem_triggered_acceptance.py',
)
_OPPORTUNITY_TARGETS: Sequence[str] = (
    'scripts/maintenance/autonomous_evolve.py',
    'scripts/maintenance/autonomous_evolve_causality.py',
    'scripts/maintenance/autonomous_evolve_refactor_causality.py',
    'scripts/maintenance/build_repo_graph_index.py',
    'scripts/maintenance/discover_refactor_opportunities.py',
    'scripts/maintenance/discover_skill_opportunities.py',
    'scripts/maintenance/generate_abstraction_recommendations.py',
    'scripts/maintenance/skill_opportunity_runtime.py',
    'scripts/maintenance/sync_refactor_opportunity_tasks.py',
    'scripts/maintenance/sync_skill_evolution_tasks.py',
    'scripts/maintenance/tune_refactor_opportunity_weights.py',
    'scripts/maintenance/tune_refactor_sync_policy.py',
    'scripts/maintenance/tune_skill_opportunity_weights.py',
    'scripts/maintenance/tune_skill_sync_policy.py',
    'scripts/run/run_agentic_workflow.py',
)
_MIXED_TARGETS: Sequence[str] = ('scripts/maintenance/run_single_agent_orchestrator.py',)

_TARGET_POLICIES: Dict[str, Dict[str, Sequence[str]]] = {
    **{
        rel: {
            'required_imports': (_AUTONOMY_IMPORT_TOKEN,),
            'forbidden_literals': ('var/artifacts/autonomy/',),
        }
        for rel in _AUTONOMY_TARGETS
    },
    **{
        rel: {
            'required_imports': (_OPPORTUNITY_IMPORT_TOKEN,),
            'forbidden_literals': ('var/artifacts/refactor/', 'var/artifacts/skills/'),
        }
        for rel in _OPPORTUNITY_TARGETS
    },
    **{
        rel: {
            'required_imports': (_AUTONOMY_IMPORT_TOKEN, _OPPORTUNITY_IMPORT_TOKEN),
            'forbidden_literals': (
                'var/artifacts/autonomy/',
                'var/artifacts/refactor/',
                'var/artifacts/skills/',
            ),
        }
        for rel in _MIXED_TARGETS
    },
}

# ============================================================================
# Helpers
# ============================================================================


def _check_targets(root: Path) -> List[str]:
    """Validate migrated scripts use shared defaults instead of hard-coded artifact paths."""
    issues: List[str] = []
    for rel, policy in sorted(_TARGET_POLICIES.items()):
        path = root / rel
        if not path.exists():
            issues.append(f'missing_file:{rel}')
            continue
        text = read_text(path, encoding='utf-8', errors='replace')
        for token in policy.get('required_imports', ()):
            if token not in text:
                issues.append(f'missing_required_import:{token}:{rel}')
        for token in policy.get('forbidden_literals', ()):
            if token in text:
                issues.append(f'forbidden_artifact_literal:{token}:{rel}')
    return issues


# ============================================================================
# Main
# ============================================================================


def main(argv: Optional[Sequence[str]] = None) -> int:
    """CLI entrypoint."""
    _ = argv
    root = repo_root()
    issues = _check_targets(root)
    if issues:
        emit_check_failure_report('Artifact path defaults', issues=issues)
        return 1
    emit_check_success('Artifact path defaults')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
