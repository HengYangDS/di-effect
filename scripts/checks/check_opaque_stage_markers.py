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
from di_effect_tooling.cli.check_reporting import emit_check_failure_report
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
TARGET_PATHS = (
    '.config/tooling/repo/work_tracking.toml',
    'docs/guides/reference/repo-governance-operating-model.md',
    'docs/guides/reference/repo-governance-executive-brief.md',
    'docs/guides/reference/docker-first-runtime-governance-roadmap.md',
    'docs/guides/reference/runbook-registry.md',
    'docs/architecture/lifecycle-and-diagnostics.md',
    'docs/guides/data-platform/spec-plan-runner.md',
    'docs/planning/ecosystem/eco-004-architecture-map-and-progress-ledger.md',
    'docs/planning/ir/ir-001-execution-plan.md',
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
        emit_check_failure_report(
            'Opaque stage marker',
            issues=issues,
            hint='replace opaque P* stage markers with semantic identifiers or semantic stage names',
        )
        return 1
    emit_check_success('Opaque stage marker')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
