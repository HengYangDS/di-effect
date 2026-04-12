"""Block legacy kernel terms in active canonical surfaces."""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from typing import List
from typing import Optional
from typing import Pattern
from typing import Sequence
from typing import Tuple

from di_effect_stdlib.io.text import read_lines
from di_effect_tooling.cli.check_reporting import emit_check_failure_report
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
TARGET_PATHS = (
    '.config/tooling/agents/team/README.md',
    '.config/tooling/repo/work_tracking.toml',
    'docs/planning/README.md',
    'docs/planning/cutover/README.md',
    'docs/operations/blueprint/README.md',
    'docs/operations/blueprint/bp-020-blueprint-authority-and-historical-entry-map.md',
    'docs/operations/blueprint/bp-023-claim-centric-living-system-blueprint.md',
    'docs/operations/blueprint/bp-024-full-mechanism-coverage-and-convergence-map.md',
    'docs/operations/blueprint/bp-008-execution-wave-status-and-next-batch.md',
    'docs/operations/agentic-workspace.md',
    'docs/guides/reference/documentation-system-adoption.md',
    'docs/guides/reference/ide-tooling.md',
    'docs/planning/ecosystem/ecosystem-plan/eco-018-multi-agent-coordination-roadmap.md',
    'openspec/specs/proof-lane-execution/spec.md',
    'packages/di-effect-tooling/src/di_effect_tooling/repo/governance_kernel/api.py',
    'packages/di-effect-tooling/src/di_effect_tooling/repo/governance_kernel/graph.py',
    'packages/di-effect-tooling/src/di_effect_tooling/repo/governance_kernel/support.py',
    'packages/di-effect-tooling/src/di_effect_tooling/repo/chronicle_runtime.py',
    'packages/di-effect-tooling/src/di_effect_tooling/workflow/coercion.py',
    'system/kernel.schema.json',
    'system/pivots.toml',
    'skills/di-effect-agentic-team-bootstrap/references/bootstrap_reference.md',
    'scripts/checks/check_work_tracking_provider_contract.py',
    'scripts/maintenance/generate_universal_gate_report.py',
    'scripts/maintenance/run_cutover_stage_rollout.py',
    'scripts/run/run_universal_gate.py',
)
FORBIDDEN_PATTERNS: Tuple[Tuple[Pattern[str], str], ...] = (
    (
        re.compile(r'\bclaim-centric(?:\s+living\s+system)?\b', re.IGNORECASE),
        'claim-centric kernel',
    ),
    (
        re.compile(r'YouTrack\s+single-master', re.IGNORECASE),
        'YouTrack single-master canonicalization',
    ),
    (
        re.compile(r'single-master work-tracking provider is `?YouTrack`?', re.IGNORECASE),
        'YouTrack default-provider canonicalization',
    ),
    (
        re.compile(r'Keep `?events\.log`? as SSOT', re.IGNORECASE),
        'legacy event-log SSOT canonicalization',
    ),
    (
        re.compile(
            r'1\s+human\s*\+\s*1\s+coordinator\s*\+\s*\(?6\s+core\s+worker\s+seats?\s*\+\s*2\s+optional\s+expansion\s+seats?\)?',
            re.IGNORECASE,
        ),
        'fixed seat numerology',
    ),
    (
        re.compile(r'\bstable worker-seat model\b', re.IGNORECASE),
        'stable worker-seat model',
    ),
    (re.compile(r'\btaskmaster(?:\s+ai)?\b', re.IGNORECASE), 'TaskMaster'),
    (re.compile(r'\bgsd\b', re.IGNORECASE), 'GSD'),
    (re.compile(r'\blegacy_type\b'), 'legacy_type chronicle shim'),
    (
        re.compile(r'\buniversal_gate\.(?:plan|run|proof)\b'),
        'legacy universal-gate event type',
    ),
    (re.compile(r'\bchronicle_events\b'), 'chronicle_events residue'),
    (re.compile(r'\btelemetry_jsonl\b'), 'telemetry_jsonl compiler key'),
    (re.compile(r'\btelemetry_path\b'), 'telemetry_path naming'),
    (re.compile(r'--telemetry-(?:path|jsonl)\b'), 'telemetry CLI alias'),
    (re.compile(r'\bworkflow\.telemetry\b'), 'workflow.telemetry residue'),
    (
        re.compile(r'\bopportunity[_\s-]?telemetry\b', re.IGNORECASE),
        'opportunity_telemetry residue',
    ),
    (re.compile(r'\bgeneratedAtUtc\b'), 'generatedAtUtc camelCase residue'),
    (re.compile(r'\btaskId\b'), 'taskId camelCase residue'),
)
ALLOWED_CONTEXT_PATTERNS: Tuple[Pattern[str], ...] = (
    re.compile(r'\bhistorical\b', re.IGNORECASE),
    re.compile(r'\btransitional\b', re.IGNORECASE),
    re.compile(r'\bdeprecation\b', re.IGNORECASE),
    re.compile(r'\bdeprecated\b', re.IGNORECASE),
    re.compile(r'\bmigration\b', re.IGNORECASE),
    re.compile(r'\bcompatibility\b', re.IGNORECASE),
    re.compile(
        r'\blegacy\b(?=\s+(?:residue|projection|provider|baseline|archive|history|cleanup|'
        r'erasure|term|terms|path|paths|link|links|entry|entries|surface|surfaces|'
        r'label|labels|token|tokens|alias|aliases))',
        re.IGNORECASE,
    ),
)
ALLOWED_CONTEXT_TOKENS_CJK = (
    '历史',
    '过渡',
    '兼容',
    '迁移',
    '废弃',
)
EXEMPT_LINE_TOKENS_BY_PATH = {
    'scripts/checks/check_work_tracking_provider_contract.py': (
        'taskmaster',
        'task-master-ai',
    )
}
EXEMPT_GLOBAL_LINE_TOKENS = ('bp-023-claim-centric-living-system-blueprint.md',)

# ============================================================================
# Helpers
# ============================================================================


def _collect_issues(root: Path, *, targets: Optional[Sequence[str]] = None) -> List[str]:
    """Collect forbidden legacy term issues from active-scope files."""
    selected_targets = tuple(targets or TARGET_PATHS)
    resolved, missing = _resolve_targets(root, selected_targets)
    issues: List[str] = list(missing)
    for rel in resolved:
        path = root / rel
        for line_no, line in enumerate(read_lines(path, encoding='utf-8'), 1):
            if _allows_legacy_context(line):
                continue
            if _is_exempt_line(rel, line):
                continue
            for pattern, label in FORBIDDEN_PATTERNS:
                if not pattern.search(line):
                    continue
                issues.append(
                    '{0}:{1}: forbidden legacy term "{2}" in active scope'.format(
                        rel,
                        line_no,
                        label,
                    )
                )
                break
    return issues


def _resolve_targets(root: Path, targets: Sequence[str]) -> Tuple[List[str], List[str]]:
    """Resolve and validate active-scope target files."""
    resolved: List[str] = []
    missing: List[str] = []
    for rel in targets:
        path = root / rel
        if not path.is_file():
            missing.append('missing target file: {0}'.format(rel))
            continue
        resolved.append(path.relative_to(root).as_posix())
    return sorted(set(resolved)), missing


def _allows_legacy_context(line: str) -> bool:
    """Return whether one line is explicitly scoped as legacy context."""
    lower_line = line.lower()
    if any(pattern.search(lower_line) for pattern in ALLOWED_CONTEXT_PATTERNS):
        return True
    return any(token in line for token in ALLOWED_CONTEXT_TOKENS_CJK)


def _is_exempt_line(rel: str, line: str) -> bool:
    """Return whether one line is exempt for sentinel-token declarations."""
    if any(token in line for token in EXEMPT_GLOBAL_LINE_TOKENS):
        return True
    token_set = EXEMPT_LINE_TOKENS_BY_PATH.get(rel)
    if not token_set:
        return False
    lower_line = line.lower()
    return any(token in lower_line for token in token_set)


# ============================================================================
# Main
# ============================================================================


def main(argv: Optional[Sequence[str]] = None) -> int:
    """CLI entrypoint."""
    _ = argv
    root = repo_root()
    issues = _collect_issues(root)
    if issues:
        emit_check_failure_report('Active-scope legacy term', issues=issues)
        return 1
    emit_check_success('Active-scope legacy term')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
