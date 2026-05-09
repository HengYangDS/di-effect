"""Documentation contracts governance runtime.

Responsibility: validate governed documents against canonical DocOS contracts.
Usage: imported by ``di_effect_tooling.docs.checks.commands.governance`` and focused package tests.
Boundary: contract validation plus report emission only; CLI parsing stays in the family command surface.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from typing import List
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_compat.typing.dynamic import DynamicValue
from di_effect_stdlib.config.loaders.formats.toml import load_toml_mapping
from di_effect_stdlib.io.paths import format_path
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.reporting.checks.report import emit_check_error
from di_effect_tooling.cli.reporting.checks.report import emit_check_success
from di_effect_tooling.cli.reporting.output import emit_report
from di_effect_tooling.cli.reporting.presentation import render_report_payload
from di_effect_tooling.cli.reporting.presentation import section_payload
from di_effect_tooling.docs.runtime.paths import resolve_doc_paths
from di_effect_tooling.repo.paths.resolution import resolve_repo_path
from di_effect_tooling.repo.runtime.paths.globs import matches_any_path_glob
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.runtime.shape import int_value
from di_effect_tooling.runtime.shape import mapping_sequence
from di_effect_tooling.runtime.shape import path_sequence
from di_effect_tooling.runtime.shape import string_sequence

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_ROOT = '.'
DEFAULT_CONTRACTS = 'docs/_meta/contracts.toml'
FIELD_RE = re.compile(r'^\s*-\s*\*\*([^*]+)\*\*\s*:', re.IGNORECASE)
HEADING_RE = re.compile(r'^(#{1,6})\s+')
FENCE_RE = re.compile(r'^\s*(`{3,}|~{3,})')

# ============================================================================
# Public API
# ============================================================================


def run(args: DynamicValue) -> int:
    """Execute contract checks for resolved documents."""
    root = repo_root()
    scan_root = resolve_repo_path(root, args.root)
    contracts_path = resolve_repo_path(root, args.contracts)
    if not contracts_path.exists():
        emit_check_error(
            'Doc contracts',
            reason=f'contracts file not found: {contracts_path}',
        )
        return 2

    payload = load_toml_mapping(contracts_path)
    contracts = mapping_sequence(payload.get('contracts'))
    docs = resolve_doc_paths(scan_root, paths=path_sequence(args.paths) or None, repo_root=root)
    findings = _collect_findings(root, docs, contracts)
    contracts_label = format_path(contracts_path, root)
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


# ============================================================================
# Private Helpers
# ============================================================================


def _render_findings_report(
    *,
    findings: Sequence[str],
    contracts_label: str,
    warn_only: bool,
) -> str:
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
                    'update metadata fields, required headings, heading order, or heading depth to satisfy matching DocOS contracts'
                ],
            )
        )
    return sections


def _collect_findings(
    root: Path,
    docs: Sequence[Path],
    contracts: Sequence[Mapping[str, object]],
) -> List[str]:
    findings: List[str] = []
    for path in docs:
        rel = path.relative_to(root).as_posix()
        text = read_text(path, encoding='utf-8')
        best = _select_contract(rel, contracts)
        if best is None:
            continue
        findings.extend(_check_document(rel, text, best))
    return findings


def _matches(rel_path: str, patterns: Sequence[str]) -> bool:
    return matches_any_path_glob(rel_path, tuple(str(pattern) for pattern in patterns))


def _select_contract(
    rel_path: str,
    contracts: Sequence[Mapping[str, object]],
) -> Optional[Mapping[str, object]]:
    best: Optional[Mapping[str, object]] = None
    best_score: Optional[Tuple[int, int, int]] = None
    for contract in contracts:
        patterns = string_sequence(contract.get('patterns'))
        if not _matches(rel_path, patterns):
            continue
        score = _contract_specificity(patterns)
        if best_score is None or score > best_score:
            best = contract
            best_score = score
    return best


def _contract_specificity(patterns: Sequence[str]) -> Tuple[int, int, int]:
    if not patterns:
        return (-1, 0, 0)
    return max(_pattern_specificity(str(pattern)) for pattern in patterns)


def _pattern_specificity(pattern: str) -> Tuple[int, int, int]:
    wildcard_count = pattern.count('*') + pattern.count('?')
    literal_chars = len(pattern.replace('*', '').replace('?', ''))
    return (-wildcard_count, literal_chars, pattern.count('/'))


def _check_document(rel: str, text: str, contract: Mapping[str, object]) -> List[str]:
    findings: List[str] = []
    required = string_sequence(contract.get('required_fields'))
    required_headings = string_sequence(contract.get('required_headings'))
    heading_order = string_sequence(contract.get('heading_order'))
    max_heading = int_value(contract.get('max_heading_level'), default=6)
    require_h1 = bool(contract.get('h1_required', False))
    name = str(contract.get('name', 'contract'))

    fields = _extract_fields(text)
    for field in required:
        if field not in fields:
            findings.append(f'{rel}: missing metadata field "{field}" ({name})')

    h1_count, max_level = _heading_stats(text)
    headings = _extract_headings(text)
    for heading in required_headings:
        if heading not in headings:
            findings.append(f'{rel}: missing required heading "{heading}" ({name})')
    if heading_order and _heading_sequence_drifted(headings, heading_order):
        findings.append(
            '{}: heading order must preserve sequence {} ({})'.format(
                rel,
                ' -> '.join(heading_order),
                name,
            )
        )
    if require_h1 and h1_count != 1:
        findings.append(f'{rel}: expected exactly one H1, found {h1_count} ({name})')
    if max_level > max_heading:
        findings.append(f'{rel}: heading depth H{max_level} exceeds max H{max_heading} ({name})')
    return findings


def _extract_fields(text: str) -> List[str]:
    fields: List[str] = []
    for line in _iter_non_fenced_lines(text):
        match = FIELD_RE.match(line)
        if match:
            fields.append(match.group(1).strip())
    return fields


def _heading_stats(text: str) -> tuple:
    h1_count = 0
    max_level = 0
    for line in _iter_non_fenced_lines(text):
        match = HEADING_RE.match(line)
        if not match:
            continue
        level = len(match.group(1))
        if level == 1:
            h1_count += 1
        max_level = max(max_level, level)
    return h1_count, max_level


def _extract_headings(text: str) -> List[str]:
    headings: List[str] = []
    for line in _iter_non_fenced_lines(text):
        match = HEADING_RE.match(line)
        if not match:
            continue
        heading = line[match.end() :].strip().rstrip('#').strip()
        if heading:
            headings.append(heading)
    return headings


def _heading_sequence_drifted(headings: Sequence[str], ordered_headings: Sequence[str]) -> bool:
    positions = []
    for heading in ordered_headings:
        if heading not in headings:
            return False
        positions.append(headings.index(heading))
    return positions != sorted(positions)


def _iter_non_fenced_lines(text: str) -> Sequence[str]:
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
