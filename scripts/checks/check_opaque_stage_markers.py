"""Block opaque P* stage markers in active governance control-plane documents."""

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
    'openspec/decisions/README.md',
    'docs/ssot/guides/reference/17_REPO_GOVERNANCE_OPERATING_MODEL.md',
    'docs/ssot/guides/reference/18_REPO_GOVERNANCE_EXECUTIVE_BRIEF.md',
    'docs/ssot/guides/reference/19_DOCKER_FIRST_RUNTIME_GOVERNANCE_ROADMAP.md',
    'docs/ssot/guides/reference/runbooks/10_GOVERNANCE_ROLLOUT_AND_CLOSURE.md',
    'docs/ssot/core/04/02_LIFECYCLE_DIAGNOSTICS.md',
    'docs/ssot/core/04/02_LIFECYCLE_DIAGNOSTICS/09_8_HEALTH_CHECKS_RUNTIME_TIERS.md',
    'docs/ssot/guides/data-platform/13_SPEC_PLAN_RUNNER.md',
    'docs/ssot/planning/00/04_FULL_PICTURE_PROGRESS.md',
    'docs/ssot/planning/01/01_IR_EXECUTION_PLAN.md',
    'docs/ssot/planning/01/01_IR_EXECUTION_PLAN',
    'docs/ssot/planning/02',
)
FORBIDDEN_PATTERNS: Tuple[Tuple[str, str], ...] = (
    (
        r'\bP(?:[0-9]|1[0-9]|20)-[0-9]{2}\b',
        'replace step ids with semantic prefixes (for example BI-01, BH-02, RG-03)',
    ),
    (
        r'\bP(?:[0-9]|1[0-9]|20)\b',
        'replace opaque stage tokens with semantic stage names',
    ),
)

# ============================================================================
# Helpers
# ============================================================================


def _collect_issues(root: Path, *, targets: Optional[Sequence[str]] = None) -> List[str]:
    """Collect opaque stage marker violations in active governance files."""
    selected_targets = tuple(targets or TARGET_PATHS)
    resolved_targets, missing_targets = _resolve_target_files(root, selected_targets)
    issues: List[str] = list(missing_targets)
    compiled = [(re.compile(pattern), guidance) for pattern, guidance in FORBIDDEN_PATTERNS]
    for rel in resolved_targets:
        path = root / rel
        text = read_text(path, encoding='utf-8-sig')
        for line_no, line in enumerate(text.splitlines(), 1):
            captured_spans: List[Tuple[int, int]] = []
            for regex, guidance in compiled:
                for match in regex.finditer(line):
                    span = match.span()
                    if _overlaps_any(span, captured_spans):
                        continue
                    captured_spans.append(span)
                    issues.append(
                        '{0}:{1}: forbidden marker "{2}" ({3})'.format(
                            rel,
                            line_no,
                            match.group(0),
                            guidance,
                        )
                    )
    return issues


def _resolve_target_files(root: Path, targets: Sequence[str]) -> Tuple[List[str], List[str]]:
    """Expand mixed file/directory targets into markdown file paths."""
    resolved: List[str] = []
    missing: List[str] = []
    for rel in targets:
        path = root / rel
        if path.is_file():
            resolved.append(path.relative_to(root).as_posix())
            continue
        if path.is_dir():
            md_files = sorted(path.rglob('*.md'))
            if not md_files:
                missing.append('missing markdown files under target directory: {0}'.format(rel))
                continue
            resolved.extend(file_path.relative_to(root).as_posix() for file_path in md_files)
            continue
        missing.append('missing target path: {0}'.format(rel))
    unique_resolved = sorted(set(resolved))
    return unique_resolved, missing


def _overlaps_any(span: Tuple[int, int], captured: Sequence[Tuple[int, int]]) -> bool:
    """Return whether one match span overlaps any previously captured span."""
    left, right = span
    return any(left < old_right and right > old_left for old_left, old_right in captured)


# ============================================================================
# Main
# ============================================================================


def main(argv: Optional[Sequence[str]] = None) -> int:
    """CLI entrypoint."""
    _ = argv
    root = repo_root()
    issues = _collect_issues(root)
    if issues:
        emit_line('Opaque stage marker violations:')
        for issue in issues:
            emit_line('- {0}'.format(issue))
        return 1
    emit_line('Opaque stage marker check passed.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
