"""Block legacy selector residue in active autonomy execution surfaces."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Optional
from typing import Sequence

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.check_reporting import emit_check_failure_report
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.env import TOOLS_ENV_EXAMPLE_REL
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.repo.tool_stack_defaults import AUTONOMY_COMPOSE_REL

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
TARGET_FILES = (
    'scripts/maintenance/run_single_agent_orchestrator.py',
    'scripts/maintenance/run_autonomy_full_rollout.py',
    'scripts/maintenance/run_autonomy_foundation_rollout.py',
    'scripts/maintenance/run_temporal_governance_cycle.py',
    'scripts/maintenance/manage_temporal_schedules.py',
    'scripts/maintenance/manage_autonomy_service.py',
    'scripts/maintenance/manage_autonomy_runtime.py',
    AUTONOMY_COMPOSE_REL,
    'tools/autonomy/scripts/run_scheduler.sh',
    TOOLS_ENV_EXAMPLE_REL,
    '.config/env/tools/README.md',
    'justfile',
)
FORBIDDEN_TOKENS = (
    ('--phase', 'replace with --stage'),
    ('--cycle-phase', 'replace with --cycle-stage'),
    ('AUTONOMY_CYCLE_PHASE', 'replace with AUTONOMY_CYCLE_STAGE'),
    ('cycle_phase', 'replace with cycle_stage'),
)

# ============================================================================
# Helpers
# ============================================================================


def _collect_issues(root: Path, *, targets: Optional[Sequence[str]] = None) -> List[str]:
    """Collect legacy selector violations in active execution surfaces."""
    selected_targets = tuple(targets or TARGET_FILES)
    issues: List[str] = []
    for rel in selected_targets:
        path = root / rel
        if not path.is_file():
            issues.append('missing target file: {0}'.format(rel))
            continue
        text = read_text(path, encoding='utf-8-sig')
        for line_no, line in enumerate(text.splitlines(), 1):
            for token, guidance in FORBIDDEN_TOKENS:
                if token not in line:
                    continue
                issues.append(
                    '{0}:{1}: forbidden token "{2}" ({3})'.format(rel, line_no, token, guidance)
                )
    return issues


# ============================================================================
# Main
# ============================================================================


def main(argv: Optional[Sequence[str]] = None) -> int:
    """CLI entrypoint."""
    _ = argv
    root = repo_root()
    issues = _collect_issues(root)
    if issues:
        emit_check_failure_report(
            'Legacy selector residue',
            issues=issues,
            hint='replace legacy phase selectors with stage terminology in active autonomy execution surfaces',
        )
        return 1
    emit_check_success('Legacy selector residue')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
