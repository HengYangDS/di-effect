"""OpenSpec validation checks owner.

Responsibility: validate live and delta spec structure, section sets, requirement bodies, and purpose extraction.
Usage: import from taxonomy reading, path-audit, and owner-focused tests.
Boundary: one semantic owner for OpenSpec spec validation checks.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from collections import defaultdict
from collections.abc import Iterable
from collections.abc import Sequence

from di_effect_tooling.repo.openspec_spec.validation.findings import (
    OPENSPEC_SPEC_FINDING_DELTA_SPEC,
)
from di_effect_tooling.repo.openspec_spec.validation.findings import OPENSPEC_SPEC_FINDING_ERROR
from di_effect_tooling.repo.openspec_spec.validation.findings import OPENSPEC_SPEC_FINDING_LIVE_SPEC
from di_effect_tooling.repo.openspec_spec.validation.findings import (
    OPENSPEC_SPEC_FINDING_REQUIREMENT,
)
from di_effect_tooling.repo.openspec_spec.validation.findings import OPENSPEC_SPEC_FINDING_TOPOLOGY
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
_REQUIREMENT_HEADING_RE = re.compile(
    r'^###\s+Requirement:[ \t]*(?P<title>.*?)[ \t]*$',
    flags=re.MULTILINE,
)
_SCENARIO_HEADING_RE = re.compile(
    r'^####\s+Scenario:[ \t]*(?P<title>.*?)[ \t]*$',
    flags=re.MULTILINE,
)
_ANCHOR_NON_ALNUM_RE = re.compile(r'[^a-z0-9]+')

# ============================================================================
# Public API
# ============================================================================


def validate_delta_spec(path: str, text: str) -> tuple[str, ...]:
    """Validate one change delta spec and render normalized issue strings."""
    return render_spec_findings(validate_delta_spec_findings(path, text))


def validate_delta_spec_findings(path: str, text: str) -> tuple[OpenSpecSpecFinding, ...]:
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


def validate_live_capability_spec(path: str, text: str) -> tuple[str, ...]:
    """Validate one live capability spec and render normalized issue strings."""
    return render_spec_findings(validate_live_capability_spec_findings(path, text))


def validate_live_capability_spec_findings(
    path: str,
    text: str,
) -> tuple[OpenSpecSpecFinding, ...]:
    """Validate one live capability spec into typed findings."""
    findings: list[OpenSpecSpecFinding] = []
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


def validate_live_spec_topology(
    specs: Iterable[tuple[str, str]],
) -> tuple[str, ...]:
    """Validate live spec heading topology and render normalized issue strings."""
    return render_spec_findings(validate_live_spec_topology_findings(specs))


def validate_live_spec_topology_findings(
    specs: Iterable[tuple[str, str]],
) -> tuple[OpenSpecSpecFinding, ...]:
    """Validate duplicate or blank live spec topology anchors across live specs."""
    spec_rows = tuple((str(path), str(text)) for path, text in specs)
    findings: list[OpenSpecSpecFinding] = []
    scenario_paths_by_title: dict[str, list[str]] = defaultdict(list)
    scenario_titles_by_anchor: dict[str, list[tuple[str, str]]] = defaultdict(list)

    for path, text in spec_rows:
        requirement_titles = _heading_titles(text, pattern=_REQUIREMENT_HEADING_RE)
        scenario_titles = _heading_titles(text, pattern=_SCENARIO_HEADING_RE)
        findings.extend(
            _blank_heading_findings(
                path,
                titles=requirement_titles,
                kind='requirement',
                code='blank_requirement_heading',
            )
        )
        findings.extend(
            _blank_heading_findings(
                path,
                titles=scenario_titles,
                kind='scenario',
                code='blank_scenario_heading',
            )
        )
        findings.extend(
            _duplicate_heading_findings(
                path,
                titles=requirement_titles,
                kind='requirement',
                code='duplicate_requirement_heading',
            )
        )
        findings.extend(
            _anchor_collision_findings(
                path,
                titles=requirement_titles,
                kind='requirement',
                code='requirement_anchor_collision',
            )
        )
        findings.extend(
            _duplicate_heading_findings(
                path,
                titles=scenario_titles,
                kind='scenario',
                code='duplicate_scenario_heading',
            )
        )
        for title in scenario_titles:
            if not title:
                continue
            scenario_paths_by_title[title].append(path)
            scenario_titles_by_anchor[_heading_anchor_key(title)].append((path, title))

    findings.extend(_cross_spec_scenario_findings(scenario_paths_by_title))
    findings.extend(_cross_spec_scenario_anchor_findings(scenario_titles_by_anchor))
    return tuple(findings)


# ============================================================================
# Private Helpers
# ============================================================================


def _requirement_findings(path: str, text: str) -> tuple[OpenSpecSpecFinding, ...]:
    findings: list[OpenSpecSpecFinding] = []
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


def _heading_titles(text: str, *, pattern: re.Pattern[str]) -> tuple[str, ...]:
    return tuple(match.group('title').strip() for match in pattern.finditer(text))


def _blank_heading_findings(
    path: str,
    *,
    titles: Sequence[str],
    kind: str,
    code: str,
) -> tuple[OpenSpecSpecFinding, ...]:
    return tuple(
        _spec_finding(
            path,
            category=OPENSPEC_SPEC_FINDING_TOPOLOGY,
            code=code,
            message=f'blank {kind} heading is not a traceable topology anchor.',
        )
        for title in titles
        if not title
    )


def _duplicate_heading_findings(
    path: str,
    *,
    titles: Sequence[str],
    kind: str,
    code: str,
) -> tuple[OpenSpecSpecFinding, ...]:
    findings: list[OpenSpecSpecFinding] = []
    for title in sorted(set(titles)):
        if not title:
            continue
        count = titles.count(title)
        if count <= 1:
            continue
        findings.append(
            _spec_finding(
                path,
                category=OPENSPEC_SPEC_FINDING_TOPOLOGY,
                code=code,
                message=f'duplicate {kind} heading `{title}` appears {count} times.',
            )
        )
    return tuple(findings)


def _anchor_collision_findings(
    path: str,
    *,
    titles: Sequence[str],
    kind: str,
    code: str,
) -> tuple[OpenSpecSpecFinding, ...]:
    titles_by_anchor: dict[str, list[str]] = defaultdict(list)
    for title in titles:
        if not title:
            continue
        titles_by_anchor[_heading_anchor_key(title)].append(title)
    findings: list[OpenSpecSpecFinding] = []
    for anchor_key, anchor_titles in sorted(titles_by_anchor.items()):
        distinct_titles = tuple(sorted(set(anchor_titles)))
        if len(distinct_titles) <= 1:
            continue
        rendered_titles = ', '.join(f'`{title}`' for title in distinct_titles)
        findings.append(
            _spec_finding(
                path,
                category=OPENSPEC_SPEC_FINDING_TOPOLOGY,
                code=code,
                message=(
                    f'{kind} headings normalize to the same anchor `{anchor_key}`: '
                    f'{rendered_titles}.'
                ),
            )
        )
    return tuple(findings)


def _cross_spec_scenario_findings(
    scenario_paths_by_title: dict[str, list[str]],
) -> tuple[OpenSpecSpecFinding, ...]:
    findings: list[OpenSpecSpecFinding] = []
    for title, paths in sorted(scenario_paths_by_title.items()):
        unique_paths = tuple(sorted(set(paths)))
        if len(unique_paths) <= 1:
            continue
        path_list = ', '.join(f'`{path}`' for path in unique_paths)
        findings.extend(
            _spec_finding(
                path,
                category=OPENSPEC_SPEC_FINDING_TOPOLOGY,
                code='cross_capability_duplicate_scenario_heading',
                message=(
                    f'scenario heading `{title}` appears in multiple live specs: {path_list}.'
                ),
            )
            for path in unique_paths
        )
    return tuple(findings)


def _cross_spec_scenario_anchor_findings(
    scenario_titles_by_anchor: dict[str, list[tuple[str, str]]],
) -> tuple[OpenSpecSpecFinding, ...]:
    findings: list[OpenSpecSpecFinding] = []
    for anchor_key, rows in sorted(scenario_titles_by_anchor.items()):
        distinct_titles = tuple(sorted({title for _path, title in rows}))
        if len(distinct_titles) <= 1:
            continue
        unique_paths = tuple(sorted({path for path, _title in rows}))
        title_list = ', '.join(f'`{title}`' for title in distinct_titles)
        path_list = ', '.join(f'`{path}`' for path in unique_paths)
        findings.extend(
            _spec_finding(
                path,
                category=OPENSPEC_SPEC_FINDING_TOPOLOGY,
                code='scenario_anchor_collision',
                message=(
                    f'scenario headings normalize to the same anchor `{anchor_key}`: '
                    f'{title_list}; paths: {path_list}.'
                ),
            )
            for path in unique_paths
        )
    return tuple(findings)


def _heading_anchor_key(title: str) -> str:
    return _ANCHOR_NON_ALNUM_RE.sub('-', title.lower()).strip('-')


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


def _renamed_requirement_findings(path: str, text: str) -> tuple[OpenSpecSpecFinding, ...]:
    findings: list[OpenSpecSpecFinding] = []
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


def _h2_headings(text: str) -> tuple[str, ...]:
    return tuple(match.strip() for match in _H2_HEADING_RE.findall(text))


def _select_section_text(text: str, *, section_titles: tuple[str, ...]) -> str:
    selected = []
    allowed_titles = set(section_titles)
    for match in _SECTION_BLOCK_RE.finditer(text):
        title = match.group('title').strip()
        if title not in allowed_titles:
            continue
        selected.append(match.group(0))
    return '\n\n'.join(selected)


def _requirement_body_facts(body: str) -> tuple[str, bool]:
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
