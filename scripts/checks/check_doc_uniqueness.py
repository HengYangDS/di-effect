#!/usr/bin/env python
"""Detect duplicate or near-duplicate markdown documents."""

# ============================================================================
# Imports
# ============================================================================

import hashlib
from difflib import SequenceMatcher
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.check_reporting import emit_check_skip
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_report
from di_effect_tooling.cli.presentation import render_report
from di_effect_tooling.cli.presentation import render_section
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.docs.control_plane import resolve_repo_path
from di_effect_tooling.docs.paths import resolve_doc_paths
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.doc_uniqueness_policy import DOC_UNIQUENESS_CODE_FENCE_RE
from di_effect_tooling.repo.doc_uniqueness_policy import DOC_UNIQUENESS_DEFAULT_MAX_PAIRS
from di_effect_tooling.repo.doc_uniqueness_policy import DOC_UNIQUENESS_DEFAULT_ROOT
from di_effect_tooling.repo.doc_uniqueness_policy import DOC_UNIQUENESS_DEFAULT_THRESHOLD
from di_effect_tooling.repo.doc_uniqueness_policy import DOC_UNIQUENESS_LINK_RE
from di_effect_tooling.repo.doc_uniqueness_policy import DOC_UNIQUENESS_MIN_LENGTH_RATIO
from di_effect_tooling.repo.doc_uniqueness_policy import DOC_UNIQUENESS_SKIP_FILENAMES
from di_effect_tooling.repo.doc_uniqueness_policy import DOC_UNIQUENESS_SKIP_PATH_SUBSTRINGS
from di_effect_tooling.repo.doc_uniqueness_policy import DOC_UNIQUENESS_SPACE_RE
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
DEFAULT_ROOT = DOC_UNIQUENESS_DEFAULT_ROOT
CODE_FENCE_RE = DOC_UNIQUENESS_CODE_FENCE_RE
LINK_RE = DOC_UNIQUENESS_LINK_RE
SPACE_RE = DOC_UNIQUENESS_SPACE_RE
SKIP_FILENAMES_LOWER = {item.lower() for item in DOC_UNIQUENESS_SKIP_FILENAMES}

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Detect duplicate or near-duplicate markdown documents.', add_completion=False
)

PATHS_ARGUMENT = typer.Argument(None, help='Files or directories to scan.')


@app.command()
def run(
    ctx: typer.Context,
    root: str = typer.Option(DEFAULT_ROOT, '--root', help='Root directory to scan.'),
    threshold: float = typer.Option(
        DOC_UNIQUENESS_DEFAULT_THRESHOLD,
        '--threshold',
        help='Near-duplicate ratio threshold (0-1).',
    ),
    warn_only: bool = typer.Option(False, '--warn-only', help='Report without failing.'),
    max_pairs: int = typer.Option(
        DOC_UNIQUENESS_DEFAULT_MAX_PAIRS,
        '--max-pairs',
        help='Maximum pair findings to report.',
    ),
    paths: List[Path] = PATHS_ARGUMENT,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run uniqueness checks."""
    args = SimpleNamespace(
        root=root,
        threshold=threshold,
        warn_only=warn_only,
        max_pairs=max_pairs,
        paths=paths,
    )
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return _run(args)


# ============================================================================
# Helpers
# ============================================================================


def _run(args: SimpleNamespace) -> int:
    """Execute duplicate and near-duplicate scanning."""
    root = repo_root()
    scan_root = resolve_repo_path(root, args.root)
    docs = resolve_doc_paths(scan_root, paths=args.paths or None, repo_root=root)
    if not docs:
        emit_check_skip('Doc uniqueness', reason='no markdown files to check')
        return 0
    candidates = [_build_candidate(root, path) for path in docs if _is_candidate(path)]
    exact, near = _scan(candidates, threshold=args.threshold, max_pairs=args.max_pairs)
    findings = _format_findings(exact, near)
    if findings:
        emit_report(
            _render_findings_report(
                findings=findings,
                threshold=args.threshold,
                warn_only=args.warn_only,
                exact_count=len(exact),
                near_count=len(near),
            ),
            level='warning' if args.warn_only else 'error',
        )
        if args.warn_only:
            return 0
        return 1
    emit_check_success('Doc uniqueness')
    return 0


def _is_candidate(path: Path) -> bool:
    """Return whether a markdown file should be scanned."""
    name = path.name.lower()
    if name in SKIP_FILENAMES_LOWER:
        return False
    normalized = path.as_posix()
    return not any(token in normalized for token in DOC_UNIQUENESS_SKIP_PATH_SUBSTRINGS)


def _build_candidate(root: Path, path: Path) -> dict:
    """Build normalized duplicate-detection payload for a file."""
    raw = read_text(path, encoding='utf-8-sig')
    normalized = _normalize(raw)
    return {
        'path': path.relative_to(root).as_posix(),
        'signature': hashlib.sha1(normalized.encode('utf-8')).hexdigest(),
        'normalized': normalized,
        'length': len(normalized),
    }


def _normalize(text: str) -> str:
    """Normalize markdown text for content similarity comparison."""
    cleaned = CODE_FENCE_RE.sub(' ', text)
    cleaned = LINK_RE.sub(r'\1', cleaned)
    cleaned = cleaned.lower()
    cleaned = SPACE_RE.sub(' ', cleaned)
    return cleaned.strip()


def _scan(candidates: Sequence[dict], *, threshold: float, max_pairs: int) -> tuple:
    """Return exact-duplicate groups and near-duplicate pairs."""
    groups: Dict[str, List[str]] = {}
    for item in candidates:
        groups.setdefault(item['signature'], []).append(item['path'])
    exact = [value for value in groups.values() if len(value) > 1]

    near: List[tuple] = []
    total = len(candidates)
    for idx in range(total):
        left = candidates[idx]
        for jdx in range(idx + 1, total):
            right = candidates[jdx]
            if left['signature'] == right['signature']:
                continue
            if _length_ratio(left['length'], right['length']) < DOC_UNIQUENESS_MIN_LENGTH_RATIO:
                continue
            ratio = SequenceMatcher(None, left['normalized'], right['normalized']).ratio()
            if ratio >= threshold:
                near.append((left['path'], right['path'], ratio))
                if len(near) >= max_pairs:
                    return exact, near
    return exact, near


def _length_ratio(a: int, b: int) -> float:
    """Return min/max ratio for candidate length pre-filtering."""
    if a == 0 or b == 0:
        return 0.0
    return float(min(a, b)) / float(max(a, b))


def _format_findings(exact: Sequence[Sequence[str]], near: Sequence[tuple]) -> List[str]:
    """Render duplicate scan findings as human-readable lines."""
    findings: List[str] = []
    for group in exact:
        findings.append('exact duplicate group: {0}'.format(', '.join(sorted(group))))
    for left, right, ratio in near:
        findings.append('near duplicate ({0:.3f}): {1} <-> {2}'.format(ratio, left, right))
    return findings


def _render_findings_report(
    *,
    findings: Sequence[str],
    threshold: float,
    warn_only: bool,
    exact_count: int,
    near_count: int,
) -> str:
    """Render a structured uniqueness findings report."""
    sections = [
        render_section(
            'Summary',
            rows=[
                ('Status', 'warning' if warn_only else 'failed'),
                ('Threshold', threshold),
                ('Exact duplicate groups', exact_count),
                ('Near-duplicate pairs', near_count),
                ('Findings', len(findings)),
            ],
        ),
        render_section('Findings', bullets=findings),
    ]
    if warn_only:
        sections.append(
            render_section('Notice', bullets=['warn-only enabled; not failing this run'])
        )
    else:
        sections.append(
            render_section(
                'Hint',
                bullets=[
                    'merge duplicate docs, split overlapping content, or tighten document scope'
                ],
            )
        )
    return render_report('Doc uniqueness', sections)


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Run CLI."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
