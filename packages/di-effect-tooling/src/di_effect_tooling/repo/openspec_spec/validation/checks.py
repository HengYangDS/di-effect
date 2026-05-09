"""OpenSpec validation checks owner.

Responsibility: validate live and delta spec structure, section sets, requirement bodies, and purpose extraction.
Usage: import from taxonomy reading, path-audit, and owner-focused tests.
Boundary: one semantic owner for OpenSpec spec validation checks.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from typing import List
from typing import Tuple

from di_effect_tooling.repo.openspec_spec.validation.findings import (
    OPENSPEC_SPEC_FINDING_DELTA_SPEC,
)
from di_effect_tooling.repo.openspec_spec.validation.findings import OPENSPEC_SPEC_FINDING_ERROR
from di_effect_tooling.repo.openspec_spec.validation.findings import OPENSPEC_SPEC_FINDING_LIVE_SPEC
from di_effect_tooling.repo.openspec_spec.validation.findings import (
    OPENSPEC_SPEC_FINDING_REQUIREMENT,
)
from di_effect_tooling.repo.openspec_spec.validation.findings import OpenSpecSpecFinding
from di_effect_tooling.repo.openspec_spec.validation.findings import render_spec_findings

# ============================================================================
# Types and Constants
# ============================================================================

VALID_DELTA_SECTIONS = (
    'ADDED Requirements',
    'MODIFIED Requirements',
    'REMOVED Requirements',
    'RENAMED Requirements',
)
DELTA_REQUIREMENT_SECTIONS = (
    'ADDED Requirements',
    'MODIFIED Requirements',
)
_MINIMUM_THEMATIC_BREAK = 3
_PURPOSE_SECTION_RE = re.compile(r'(?ms)^##\s+Purpose\s*$(?P<body>.*?)(?=^##\s+|\Z)')
_H2_HEADING_RE = re.compile(r'^##\s+(.+?)\s*$', flags=re.MULTILINE)
_SECTION_BLOCK_RE = re.compile(r'(?ms)^##\s+(?P<title>.+?)\s*$(?P<body>.*?)(?=^##\s+|\Z)')
_RENAMED_SECTION_RE = re.compile(
    r'^##\s+RENAMED Requirements\s*$(?P<body>.*?)(?=^##\s+|\Z)',
    flags=re.MULTILINE | re.DOTALL,
)
_RENAMED_BLOCK_RE = re.compile(
    r'^###\s+Requirement:\s+.+?$(?P<body>.*?)(?=^###\s+Requirement:|^##\s+|\Z)',
    flags=re.MULTILINE | re.DOTALL,
)
_REQUIREMENT_BLOCK_RE = re.compile(
    r'^###\s+Requirement:\s+.+?$(?P<body>.*?)(?=^###\s+Requirement:|^##\s+|\Z)',
    flags=re.MULTILINE | re.DOTALL,
)

# ============================================================================
# Public API
# ============================================================================


def validate_delta_spec(path: str, text: str) -> Tuple[str, ...]:
    """Validate one change delta spec and render normalized issue strings."""
    return render_spec_findings(validate_delta_spec_findings(path, text))


def validate_delta_spec_findings(path: str, text: str) -> Tuple[OpenSpecSpecFinding, ...]:
    """Validate one change delta spec into typed findings."""
    h2_headings = _h2_headings(text)
    found_delta = any(heading in VALID_DELTA_SECTIONS for heading in h2_headings)
    if not found_delta:
        return (
            _spec_finding(
                path,
                category=OPENSPEC_SPEC_FINDING_DELTA_SPEC,
                code='missing_delta_sections',
                message=(
                    'delta spec should contain '
                    '## ADDED/MODIFIED/REMOVED/RENAMED Requirements sections.'
                ),
            ),
        )

    findings = list(_renamed_requirement_findings(path, text))
    delta_requirement_text = _select_section_text(text, section_titles=DELTA_REQUIREMENT_SECTIONS)
    findings.extend(_requirement_findings(path, delta_requirement_text))
    return tuple(findings)


def extract_purpose_section_text(text: str) -> str:
    """Return normalized purpose text from one live capability spec."""
    match = _PURPOSE_SECTION_RE.search(text)
    if match is None:
        return ''
    lines = [line.rstrip() for line in match.group('body').splitlines()]
    stripped = [line for line in lines if line.strip() and not _is_markdown_thematic_break(line)]
    return ' '.join(line.strip() for line in stripped).strip()


def validate_live_capability_spec(path: str, text: str) -> Tuple[str, ...]:
    """Validate one live capability spec and render normalized issue strings."""
    return render_spec_findings(validate_live_capability_spec_findings(path, text))


def validate_live_capability_spec_findings(
    path: str,
    text: str,
) -> Tuple[OpenSpecSpecFinding, ...]:
    """Validate one live capability spec into typed findings."""
    findings: List[OpenSpecSpecFinding] = []
    h2_headings = _h2_headings(text)
    if 'Purpose' not in h2_headings:
        findings.append(
            _spec_finding(
                path,
                category=OPENSPEC_SPEC_FINDING_LIVE_SPEC,
                code='missing_purpose_section',
                message='missing required ## Purpose section.',
            )
        )
    if 'Requirements' not in h2_headings:
        findings.append(
            _spec_finding(
                path,
                category=OPENSPEC_SPEC_FINDING_LIVE_SPEC,
                code='missing_requirements_section',
                message='missing required ## Requirements section.',
            )
        )
    has_requirement = bool(re.search(r'^###\s+Requirement:', text, flags=re.MULTILINE))
    has_scenario = bool(re.search(r'^####\s+Scenario:', text, flags=re.MULTILINE))
    if not has_requirement:
        findings.append(
            _spec_finding(
                path,
                category=OPENSPEC_SPEC_FINDING_LIVE_SPEC,
                code='missing_requirement_entries',
                message='no ### Requirement: entries found.',
            )
        )
    findings.extend(_requirement_findings(path, text))
    if not has_scenario:
        findings.append(
            _spec_finding(
                path,
                category=OPENSPEC_SPEC_FINDING_LIVE_SPEC,
                code='missing_scenario_entries',
                message='no #### Scenario: entries found.',
            )
        )
    return tuple(findings)


# ============================================================================
# Private Helpers
# ============================================================================


def _requirement_findings(path: str, text: str) -> Tuple[OpenSpecSpecFinding, ...]:
    findings: List[OpenSpecSpecFinding] = []
    for match in _REQUIREMENT_BLOCK_RE.finditer(text):
        body = match.group('body')
        requirement_text, scenario_found = _requirement_body_facts(body)
        if not requirement_text and 'RENAMED Requirements' not in text:
            findings.append(
                _spec_finding(
                    path,
                    category=OPENSPEC_SPEC_FINDING_REQUIREMENT,
                    code='missing_requirement_text',
                    message='requirement is missing descriptive text after the heading.',
                )
            )
            continue
        if requirement_text and 'MUST' not in requirement_text and 'SHALL' not in requirement_text:
            findings.append(
                _spec_finding(
                    path,
                    category=OPENSPEC_SPEC_FINDING_REQUIREMENT,
                    code='missing_modal_verb',
                    message=(
                        f'requirement text must contain MUST or SHALL (found: {requirement_text!r}).'
                    ),
                )
            )
        if _scenario_required(text) and not scenario_found and '#### Scenario:' not in body:
            findings.append(
                _spec_finding(
                    path,
                    category=OPENSPEC_SPEC_FINDING_REQUIREMENT,
                    code='missing_requirement_scenario',
                    message='requirement block is missing a #### Scenario: entry.',
                )
            )
    return tuple(findings)


def _spec_finding(
    path: str,
    *,
    category: str,
    code: str,
    message: str,
) -> OpenSpecSpecFinding:
    return OpenSpecSpecFinding(
        relative_path=path,
        severity=OPENSPEC_SPEC_FINDING_ERROR,
        category=category,
        code=code,
        message=message,
    )


def _renamed_requirement_findings(path: str, text: str) -> Tuple[OpenSpecSpecFinding, ...]:
    findings: List[OpenSpecSpecFinding] = []
    for match in _RENAMED_SECTION_RE.finditer(text):
        body = match.group('body')
        blocks = list(_RENAMED_BLOCK_RE.finditer(body))
        if not blocks:
            findings.append(
                _spec_finding(
                    path,
                    category=OPENSPEC_SPEC_FINDING_DELTA_SPEC,
                    code='missing_renamed_requirement_block',
                    message='renamed requirements section must include a requirement block.',
                )
            )
            continue
        for block in blocks:
            block_body = block.group('body')
            from_match = re.search(r'(?m)^-\s+FROM:\s+(.+?)\s*$', block_body)
            to_match = re.search(r'(?m)^-\s+TO:\s+(.+?)\s*$', block_body)
            if from_match is None or to_match is None:
                findings.append(
                    _spec_finding(
                        path,
                        category=OPENSPEC_SPEC_FINDING_DELTA_SPEC,
                        code='missing_rename_markers',
                        message='renamed requirements must provide both - FROM: and - TO: lines.',
                    )
                )
                continue
            if not from_match.group(1).strip() or not to_match.group(1).strip():
                findings.append(
                    _spec_finding(
                        path,
                        category=OPENSPEC_SPEC_FINDING_DELTA_SPEC,
                        code='blank_rename_marker',
                        message='renamed requirement names must not be blank.',
                    )
                )
    return tuple(findings)


def _h2_headings(text: str) -> Tuple[str, ...]:
    return tuple(match.strip() for match in _H2_HEADING_RE.findall(text))


def _select_section_text(text: str, *, section_titles: Tuple[str, ...]) -> str:
    selected = []
    allowed_titles = set(section_titles)
    for match in _SECTION_BLOCK_RE.finditer(text):
        title = match.group('title').strip()
        if title not in allowed_titles:
            continue
        selected.append(match.group(0))
    return '\n\n'.join(selected)


def _requirement_body_facts(body: str) -> Tuple[str, bool]:
    requirement_text = ''
    scenario_found = False
    for raw_line in body.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if line.startswith('#### Scenario:'):
            scenario_found = True
            continue
        if _is_ignored_requirement_line(line):
            continue
        requirement_text = line
        break
    return requirement_text, scenario_found


def _is_ignored_requirement_line(line: str) -> bool:
    return line.startswith(
        (
            '- GIVEN',
            '- WHEN',
            '- THEN',
            '- Reason:',
            '- Migration:',
            '- FROM:',
            '- TO:',
        )
    )


def _scenario_required(text: str) -> bool:
    return 'REMOVED Requirements' not in text and 'RENAMED Requirements' not in text


def _is_markdown_thematic_break(line: str) -> bool:
    stripped = str(line).strip()
    if len(stripped) < _MINIMUM_THEMATIC_BREAK:
        return False
    if set(stripped) == {'-'}:
        return True
    if set(stripped) == {'*'}:
        return True
    return set(stripped) == {'_'}
