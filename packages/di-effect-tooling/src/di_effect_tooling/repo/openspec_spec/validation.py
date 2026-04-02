"""Shared OpenSpec spec content validation helpers.

Responsibility: Validate live capability specs and change delta specs with one SSOT parser.
Usage: Import from repo-local OpenSpec validation and CLI check wrappers.
Boundary: Pure string parsing only; no filesystem or subprocess access.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_tooling.repo.openspec_spec.findings import OPENSPEC_SPEC_FINDING_DELTA_SPEC
from di_effect_tooling.repo.openspec_spec.findings import OPENSPEC_SPEC_FINDING_ERROR
from di_effect_tooling.repo.openspec_spec.findings import OPENSPEC_SPEC_FINDING_LAYOUT
from di_effect_tooling.repo.openspec_spec.findings import OPENSPEC_SPEC_FINDING_LIVE_SPEC
from di_effect_tooling.repo.openspec_spec.findings import OPENSPEC_SPEC_FINDING_REQUIREMENT
from di_effect_tooling.repo.openspec_spec.findings import OpenSpecSpecFinding
from di_effect_tooling.repo.openspec_spec.findings import render_spec_findings

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'DELTA_REQUIREMENT_SECTIONS',
    'OPEN_SPEC_CONTROL_NAMES',
    'OPEN_SPEC_PREFIXES',
    'VALID_DELTA_SECTIONS',
    'extract_purpose_section_text',
    'is_archive_openspec_path',
    'is_change_delta_spec_path',
    'is_live_capability_spec_path',
    'layout_finding_for_openspec_markdown',
    'layout_issue_for_openspec_markdown',
    'validate_delta_spec',
    'validate_delta_spec_findings',
    'validate_live_capability_spec',
    'validate_live_capability_spec_findings',
]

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
OPEN_SPEC_PREFIXES = ('openspec/specs/', 'openspec/changes/')
OPEN_SPEC_CONTROL_NAMES = ('README.md', 'template.md')
_ROOT_CONTROL_PART_COUNT = 3
_CAPABILITY_DOC_PART_COUNT = 4
_MINIMUM_THEMATIC_BREAK = 3
_PURPOSE_SECTION_RE = re.compile(
    r'(?ms)^##\s+Purpose\s*$'
    r'(?P<body>.*?)(?=^##\s+|\Z)'
)
_H2_HEADING_RE = re.compile(r'^##\s+(.+?)\s*$', flags=re.MULTILINE)
_SECTION_BLOCK_RE = re.compile(
    r'(?ms)^##\s+(?P<title>.+?)\s*$'
    r'(?P<body>.*?)(?=^##\s+|\Z)'
)
_RENAMED_SECTION_RE = re.compile(
    r'^##\s+RENAMED Requirements\s*$'
    r'(?P<body>.*?)(?=^##\s+|\Z)',
    flags=re.MULTILINE | re.DOTALL,
)
_RENAMED_BLOCK_RE = re.compile(
    r'^###\s+Requirement:\s+.+?$'
    r'(?P<body>.*?)(?=^###\s+Requirement:|^##\s+|\Z)',
    flags=re.MULTILINE | re.DOTALL,
)
_REQUIREMENT_BLOCK_RE = re.compile(
    r'^###\s+Requirement:\s+.+?$'
    r'(?P<body>.*?)(?=^###\s+Requirement:|^##\s+|\Z)',
    flags=re.MULTILINE | re.DOTALL,
)

# ============================================================================
# Public API
# ============================================================================


def extract_purpose_section_text(text: str) -> str:
    """Return normalized purpose text from one live capability spec.

    Args:
        text (str): Full live capability spec markdown text.

    Returns:
        str: Purpose section text normalized onto one line.
    """
    match = _PURPOSE_SECTION_RE.search(text)
    if match is None:
        return ''
    lines = [line.rstrip() for line in match.group('body').splitlines()]
    stripped = [line for line in lines if line.strip() and not _is_markdown_thematic_break(line)]
    return ' '.join(line.strip() for line in stripped).strip()


def is_archive_openspec_path(path: str) -> bool:
    """Return whether one repo-relative OpenSpec path is inside archive.

    Args:
        path (str): Repo-relative OpenSpec path.

    Returns:
        bool: True when the path is under the archive subtree.
    """
    return '/archive/' in path


def is_live_capability_spec_path(path: str) -> bool:
    """Return whether one repo-relative path targets a live capability spec.

    Args:
        path (str): Repo-relative OpenSpec path.

    Returns:
        bool: True when the path targets `openspec/specs/*/spec.md`.
    """
    return str(path).startswith('openspec/specs/') and str(path).endswith('/spec.md')


def is_change_delta_spec_path(path: str) -> bool:
    """Return whether one repo-relative path targets a change delta spec.

    Args:
        path (str): Repo-relative OpenSpec path.

    Returns:
        bool: True when the path targets a change-local spec delta.
    """
    return str(path).startswith('openspec/changes/') and '/specs/' in str(path)


def layout_finding_for_openspec_markdown(path: str) -> Optional[OpenSpecSpecFinding]:
    """Return a layout finding when OpenSpec markdown is in an invalid location.

    Args:
        path (str): Repo-relative markdown path.

    Returns:
        Optional[OpenSpecSpecFinding]: Validation finding, or `None` when the path is valid.
    """
    if not path.endswith('.md') or not path.startswith(OPEN_SPEC_PREFIXES):
        return None
    parts = path.split('/')
    name = parts[-1]
    if len(parts) == _ROOT_CONTROL_PART_COUNT and name in OPEN_SPEC_CONTROL_NAMES:
        return None
    if path.startswith('openspec/specs/'):
        if (
            len(parts) == _CAPABILITY_DOC_PART_COUNT
            and name in {'spec.md', 'design.md'}
            and parts[2] != 'archive'
        ):
            return None
        return OpenSpecSpecFinding(
            relative_path=path,
            severity=OPENSPEC_SPEC_FINDING_ERROR,
            category=OPENSPEC_SPEC_FINDING_LAYOUT,
            code='invalid_spec_location',
            message=(
                'invalid spec location. Capability specs must be at '
                'openspec/specs/<capability>/spec.md and optional supporting docs at '
                'openspec/specs/<capability>/design.md.'
            ),
        )
    if path.startswith('openspec/changes/'):
        if is_archive_openspec_path(path):
            return None
        if len(parts) >= _CAPABILITY_DOC_PART_COUNT and parts[2] == 'active':
            return OpenSpecSpecFinding(
                relative_path=path,
                severity=OPENSPEC_SPEC_FINDING_ERROR,
                category=OPENSPEC_SPEC_FINDING_LAYOUT,
                code='invalid_active_change_location',
                message=(
                    'invalid change location. Active changes must be at '
                    'openspec/changes/<slug>/, not openspec/changes/active/<slug>/.'
                ),
            )
        return None
    return None


def layout_issue_for_openspec_markdown(path: str) -> str:
    """Return a layout issue when OpenSpec markdown is in an invalid location.

    Args:
        path (str): Repo-relative markdown path.

    Returns:
        str: Validation issue text, or empty string when the path is valid.
    """
    finding = layout_finding_for_openspec_markdown(path)
    return '' if finding is None else finding.text


def validate_live_capability_spec(path: str, text: str) -> Tuple[str, ...]:
    """Validate one live capability spec.

    Args:
        path (str): Repo-relative spec path.
        text (str): Spec text.

    Returns:
        Tuple[str, ...]: Validation issues.
    """
    return render_spec_findings(validate_live_capability_spec_findings(path, text))


def validate_live_capability_spec_findings(
    path: str,
    text: str,
) -> Tuple[OpenSpecSpecFinding, ...]:
    """Validate one live capability spec into typed findings.

    Args:
        path (str): Repo-relative spec path.
        text (str): Spec text.

    Returns:
        Tuple[OpenSpecSpecFinding, ...]: Validation findings.
    """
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


def validate_delta_spec(path: str, text: str) -> Tuple[str, ...]:
    """Validate one change delta spec.

    Args:
        path (str): Repo-relative delta spec path.
        text (str): Delta spec text.

    Returns:
        Tuple[str, ...]: Validation issues.
    """
    return render_spec_findings(validate_delta_spec_findings(path, text))


def validate_delta_spec_findings(path: str, text: str) -> Tuple[OpenSpecSpecFinding, ...]:
    """Validate one change delta spec into typed findings.

    Args:
        path (str): Repo-relative delta spec path.
        text (str): Delta spec text.

    Returns:
        Tuple[OpenSpecSpecFinding, ...]: Validation findings.
    """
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


# ============================================================================
# Private Helpers
# ============================================================================


def _h2_headings(text: str) -> Tuple[str, ...]:
    """Return ordered H2 headings from one spec text.

    Args:
        text (str): Spec markdown text.

    Returns:
        Tuple[str, ...]: Ordered H2 heading titles.
    """
    return tuple(match.strip() for match in _H2_HEADING_RE.findall(text))


def _renamed_requirement_findings(path: str, text: str) -> Tuple[OpenSpecSpecFinding, ...]:
    """Return rename-block findings for delta specs.

    Args:
        path (str): Repo-relative delta spec path.
        text (str): Delta spec markdown text.

    Returns:
        Tuple[OpenSpecSpecFinding, ...]: Validation findings for renamed requirement blocks.
    """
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


def _requirement_findings(path: str, text: str) -> Tuple[OpenSpecSpecFinding, ...]:
    """Return requirement-body findings for one live or delta spec text.

    Args:
        path (str): Repo-relative spec path.
        text (str): Requirement-bearing markdown text to inspect.

    Returns:
        Tuple[OpenSpecSpecFinding, ...]: Validation findings for requirement bodies.
    """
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
                        'requirement text must contain MUST or SHALL (found: {0!r}).'.format(
                            requirement_text
                        )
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
    """Return one normalized OpenSpec spec validation finding.

    Args:
        path (str): Repo-relative OpenSpec markdown path.
        category (str): Finding category.
        code (str): Stable finding code.
        message (str): Human-oriented finding detail without path prefix.

    Returns:
        OpenSpecSpecFinding: Computed result.
    """
    return OpenSpecSpecFinding(
        relative_path=path,
        severity=OPENSPEC_SPEC_FINDING_ERROR,
        category=category,
        code=code,
        message=message,
    )


def _select_section_text(text: str, *, section_titles: Tuple[str, ...]) -> str:
    """Return combined H2 sections for the requested titles.

    Args:
        text (str): Full delta spec markdown text.
        section_titles (Tuple[str, ...]): H2 section titles to keep.

    Returns:
        str: Concatenated section text for the requested titles.
    """
    selected = []
    allowed_titles = set(section_titles)
    for match in _SECTION_BLOCK_RE.finditer(text):
        title = match.group('title').strip()
        if title not in allowed_titles:
            continue
        selected.append(match.group(0))
    return '\n\n'.join(selected)


def _requirement_body_facts(body: str) -> Tuple[str, bool]:
    """Return the descriptive text and scenario presence for one requirement body.

    Args:
        body (str): Requirement block body text.

    Returns:
        Tuple[str, bool]: First descriptive requirement line and whether a scenario exists.
    """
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
    """Return whether one requirement-body line is structural metadata.

    Args:
        line (str): One stripped requirement-body line.

    Returns:
        bool: True when the line is a structural marker instead of requirement text.
    """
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
    """Return whether scenario examples are required for the current section set.

    Args:
        text (str): Requirement-bearing markdown text.

    Returns:
        bool: True when the section set still requires scenario examples.
    """
    return 'REMOVED Requirements' not in text and 'RENAMED Requirements' not in text


def _is_markdown_thematic_break(line: str) -> bool:
    """Return whether one stripped line is only a Markdown thematic break.

    Args:
        line (str): One markdown line.

    Returns:
        bool: True when the line is a thematic break marker.
    """
    stripped = str(line).strip()
    if len(stripped) < _MINIMUM_THEMATIC_BREAK:
        return False
    if set(stripped) == {'-'}:
        return True
    if set(stripped) == {'*'}:
        return True
    return set(stripped) == {'_'}
