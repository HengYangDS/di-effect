#!/usr/bin/env python
"""Validate markdown documents against DocOS contract rules."""

# ============================================================================
# Imports
# ============================================================================

import fnmatch
import re
from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional
from typing import Sequence

from di_effect_compat.toml import tomllib
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.check_reporting import emit_check_error
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_report
from di_effect_tooling.cli.presentation import render_report_payload
from di_effect_tooling.cli.presentation import section_payload
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.docs.control_plane import resolve_repo_path
from di_effect_tooling.docs.paths import resolve_doc_paths
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
DEFAULT_ROOT = '.'
DEFAULT_CONTRACTS = 'docs/_meta/contracts.toml'
FIELD_RE = re.compile(r'^\s*-\s*\*\*([^*]+)\*\*\s*:', re.IGNORECASE)
HEADING_RE = re.compile(r'^(#{1,6})\s+')
FENCE_RE = re.compile(r'^\s*(`{3,}|~{3,})')

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Validate markdown documents against DocOS contract rules.', add_completion=False
)

PATHS_ARGUMENT = typer.Argument(None, help='Files or directories to scan.')


@app.command()
def run(
    ctx: typer.Context,
    root: str = typer.Option(DEFAULT_ROOT, '--root', help='Scan root.'),
    contracts: str = typer.Option(DEFAULT_CONTRACTS, '--contracts', help='Contracts TOML path.'),
    warn_only: bool = typer.Option(False, '--warn-only', help='Report findings without failing.'),
    paths: List[Path] = PATHS_ARGUMENT,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run contract checks."""
    args = SimpleNamespace(root=root, contracts=contracts, warn_only=warn_only, paths=paths)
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
    """Execute contract checks for resolved documents."""
    root = repo_root()
    scan_root = resolve_repo_path(root, args.root)
    contracts_path = resolve_repo_path(root, args.contracts)
    if not contracts_path.exists():
        emit_check_error(
            'Doc contracts',
            reason='contracts file not found: {0}'.format(contracts_path),
        )
        return 2

    payload = tomllib.loads(read_text(contracts_path, encoding='utf-8'))
    contracts = [item for item in payload.get('contracts', []) if isinstance(item, dict)]
    docs = resolve_doc_paths(scan_root, paths=args.paths or None, repo_root=root)
    findings = _collect_findings(root, docs, contracts)
    contracts_label = _render_repo_relative_path(root, contracts_path)
    if findings:
        report_sections = _findings_report_sections(
            findings=findings,
            contracts_label=contracts_label,
            warn_only=args.warn_only,
        )
        emit_report(
            render_report_payload('Doc contracts', report_sections),
            level='warning' if args.warn_only else 'error',
            report_type='doc_contracts',
            report_title='Doc contracts',
            report_sections=report_sections,
        )
        if args.warn_only:
            return 0
        return 1

    emit_check_success('Doc contracts')
    return 0


def _render_findings_report(
    *,
    findings: Sequence[str],
    contracts_label: str,
    warn_only: bool,
) -> str:
    """Render a structured findings report."""
    return render_report_payload(
        'Doc contracts',
        _findings_report_sections(
            findings=findings,
            contracts_label=contracts_label,
            warn_only=warn_only,
        ),
    )


def _findings_report_sections(
    *,
    findings: Sequence[str],
    contracts_label: str,
    warn_only: bool,
) -> List[dict]:
    """Return structured DocOS contract findings-report sections."""
    status = 'warning' if warn_only else 'failed'
    sections = [
        section_payload(
            'Summary',
            rows=[
                ('Status', status),
                ('Contracts', contracts_label),
                ('Findings', len(findings)),
            ],
        ),
        section_payload('Findings', bullets=findings),
    ]
    if warn_only:
        sections.append(
            section_payload('Notice', bullets=['warn-only enabled; not failing this run'])
        )
    else:
        sections.append(
            section_payload(
                'Hint',
                bullets=[
                    'update metadata fields, heading depth, or H1 layout to satisfy matching DocOS contracts'
                ],
            )
        )
    return sections


def _render_repo_relative_path(root: Path, path: Path) -> str:
    """Render one path relative to the repo root when possible."""
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return path.as_posix()


def _collect_findings(root: Path, docs: Sequence[Path], contracts: Sequence[dict]) -> List[str]:
    """Collect document findings for all matched contracts."""
    findings: List[str] = []
    for path in docs:
        rel = path.relative_to(root).as_posix()
        text = read_text(path, encoding='utf-8-sig')
        best = _select_contract(rel, contracts)
        if best is None:
            continue
        findings.extend(_check_document(rel, text, best))
    return findings


def _matches(rel_path: str, patterns: Sequence[str]) -> bool:
    """Return whether a path matches any fnmatch pattern."""
    return any(fnmatch.fnmatch(rel_path, str(pattern)) for pattern in patterns)


def _select_contract(rel_path: str, contracts: Sequence[dict]) -> Optional[dict]:
    """Select the most specific matching contract for a path."""
    best: Optional[dict] = None
    best_score = -1
    for contract in contracts:
        patterns = contract.get('patterns', [])
        if not _matches(rel_path, patterns):
            continue
        score = _contract_specificity(patterns)
        if score > best_score:
            best = contract
            best_score = score
    return best


def _contract_specificity(patterns: Sequence[str]) -> int:
    """Return specificity score for a contract pattern set."""
    if not patterns:
        return 0
    return max(len(str(pattern).replace('*', '')) for pattern in patterns)


def _check_document(rel: str, text: str, contract: dict) -> List[str]:
    """Validate one document against a selected contract."""
    findings: List[str] = []
    required = [str(item) for item in contract.get('required_fields', [])]
    max_heading = int(contract.get('max_heading_level', 6) or 6)
    require_h1 = bool(contract.get('h1_required', False))
    name = str(contract.get('name', 'contract'))

    fields = _extract_fields(text)
    for field in required:
        if field not in fields:
            findings.append('{0}: missing metadata field "{1}" ({2})'.format(rel, field, name))

    h1_count, max_level = _heading_stats(text)
    if require_h1 and h1_count != 1:
        findings.append('{0}: expected exactly one H1, found {1} ({2})'.format(rel, h1_count, name))
    if max_level > max_heading:
        findings.append(
            '{0}: heading depth H{1} exceeds max H{2} ({3})'.format(
                rel,
                max_level,
                max_heading,
                name,
            )
        )
    return findings


def _extract_fields(text: str) -> List[str]:
    """Extract metadata field names from markdown bullet metadata."""
    fields: List[str] = []
    for line in _iter_non_fenced_lines(text):
        match = FIELD_RE.match(line)
        if match:
            fields.append(match.group(1).strip())
    return fields


def _heading_stats(text: str) -> tuple:
    """Return H1 count and maximum heading level."""
    h1_count = 0
    max_level = 0
    for line in _iter_non_fenced_lines(text):
        match = HEADING_RE.match(line)
        if not match:
            continue
        level = len(match.group(1))
        if level == 1:
            h1_count += 1
        if level > max_level:
            max_level = level
    return h1_count, max_level


def _iter_non_fenced_lines(text: str) -> Sequence[str]:
    """Yield markdown lines that are outside fenced code blocks."""
    in_fence = False
    fence_char = ''
    fence_len = 0
    visible: List[str] = []
    for line in text.splitlines():
        fence_match = FENCE_RE.match(line)
        if fence_match:
            marker = fence_match.group(1)
            marker_char = marker[0]
            marker_len = len(marker)
            if not in_fence:
                in_fence = True
                fence_char = marker_char
                fence_len = marker_len
                continue
            if marker_char == fence_char and marker_len >= fence_len:
                in_fence = False
                fence_char = ''
                fence_len = 0
                continue
        if not in_fence:
            visible.append(line)
    return visible


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Run CLI."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
