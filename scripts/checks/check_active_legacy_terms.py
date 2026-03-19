"""Block legacy runtime brand terms in active-scope control-plane surfaces."""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
TARGET_PATHS = (
    '.config/tooling/repo/work_tracking.toml',
    'docs/ssot/planning/README.md',
    'docs/ssot/planning/02/README.md',
    'docs/local-first-decoupling-blueprint/README.md',
    'docs/local-first-decoupling-blueprint/07_EXECUTION_WAVE_STATUS_AND_NEXT_BATCH.md',
    'scripts/checks/check_work_tracking_provider_contract.py',
    'scripts/maintenance/run_cutover_stage_rollout.py',
)
FORBIDDEN_PATTERNS: Tuple[Tuple[re.Pattern[str], str], ...] = (
    (re.compile(r'\btaskmaster(?:\s+ai)?\b', re.IGNORECASE), 'TaskMaster'),
    (re.compile(r'\bspec[-\s]?kitty\b', re.IGNORECASE), 'SpecKitty'),
    (re.compile(r'\bgsd\b', re.IGNORECASE), 'GSD'),
)
ALLOWED_CONTEXT_TOKENS = (
    'historical',
    'legacy',
    'transitional',
    'deprecation',
    'deprecated',
    'compatibility',
    'migration',
)
ALLOWED_CONTEXT_TOKENS_CJK = (
    '历史',
    '旧',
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
        text = read_text(path, encoding='utf-8-sig')
        for line_no, line in enumerate(text.splitlines(), 1):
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
    if any(token in lower_line for token in ALLOWED_CONTEXT_TOKENS):
        return True
    return any(token in line for token in ALLOWED_CONTEXT_TOKENS_CJK)


def _is_exempt_line(rel: str, line: str) -> bool:
    """Return whether one line is exempt for sentinel-token declarations."""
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
        emit_line('Active-scope legacy term violations:')
        for issue in issues:
            emit_line('- {0}'.format(issue))
        return 1
    emit_line('Active-scope legacy term check passed.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
