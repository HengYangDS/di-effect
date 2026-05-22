"""OpenSpec archive scenario preservation helpers.

Responsibility: preserve pre-existing live scenarios when official archive applies additive
modified-requirement deltas.
Usage: called by the official OpenSpec wrapper after successful archive mutation and before the
live-spec diff guard.
Boundary: static Markdown merge only; official OpenSpec remains lifecycle authority.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from collections.abc import Sequence
from pathlib import Path

from di_effect_foundation.runtime.attrs import frozen
from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text

# ============================================================================
# Types and Constants
# ============================================================================

_SPEC_GLOB = 'openspec/specs/*/spec.md'
_ACTIVE_DELTA_GLOB_TEMPLATE = 'openspec/changes/{change_id}/specs/*/spec.md'
_REQUIREMENT_PREFIX = '### Requirement: '
_SCENARIO_PREFIX = '#### Scenario: '
_SECTION_PREFIX = '## '
_MODIFIED_SECTION = 'MODIFIED Requirements'
_REMOVAL_SECTIONS = frozenset(('REMOVED Requirements', 'RENAMED Requirements'))
_WILDCARD_REQUIREMENT = '*'


@frozen(slots=True)
class _ScenarioBlock:
    title: str
    lines: tuple[str, ...]


@frozen(slots=True)
class _RequirementBlock:
    title: str
    start: int
    end: int
    prefix_lines: tuple[str, ...]
    scenarios: tuple[_ScenarioBlock, ...]


# ============================================================================
# Public API
# ============================================================================


def capture_live_spec_texts(root: Path) -> dict[str, str]:
    """Return current live spec texts keyed by repo-relative path."""
    return {
        path.relative_to(root).as_posix(): read_text(path, encoding='utf-8')
        for path in sorted(root.glob(_SPEC_GLOB))
        if path.is_file()
    }


def read_active_change_delta_texts(
    *,
    root: Path,
    change_id: str,
) -> tuple[str, ...]:
    """Return active change delta spec texts for one change id."""
    if not change_id:
        return ()
    return tuple(
        read_text(path, encoding='utf-8')
        for path in sorted(root.glob(_ACTIVE_DELTA_GLOB_TEMPLATE.format(change_id=change_id)))
        if path.is_file()
    )


def preserve_archived_modified_requirement_scenarios(
    *,
    root: Path,
    before_texts: Mapping[str, str],
    delta_texts: Sequence[str],
) -> tuple[str, ...]:
    """Restore unintentionally dropped live scenarios after official archive."""
    changed_paths = []
    for rel_path, before_text in sorted(before_texts.items()):
        path = root / rel_path
        if not path.is_file():
            continue
        after_text = read_text(path, encoding='utf-8')
        updated_text = preserve_modified_requirement_scenarios_text(
            before_text=before_text,
            after_text=after_text,
            delta_texts=delta_texts,
        )
        if updated_text == after_text:
            continue
        write_text(path, updated_text, encoding='utf-8', newline='\n')
        changed_paths.append(rel_path)
    return tuple(changed_paths)


def preserve_modified_requirement_scenarios_text(
    *,
    before_text: str,
    after_text: str,
    delta_texts: Sequence[str],
) -> str:
    """Return after_text with missing pre-existing modified-requirement scenarios restored."""
    modified_titles = _delta_requirement_titles(delta_texts, section=_MODIFIED_SECTION)
    if not modified_titles:
        return after_text
    explicit_removals = _explicit_removal_requirement_titles(delta_texts)
    before_blocks = _parse_requirement_blocks(before_text)
    after_blocks = _parse_requirement_blocks(after_text)
    after_lines = after_text.splitlines()
    replacements: list[tuple[int, int, tuple[str, ...]]] = []
    for title in sorted(modified_titles):
        if _removal_allows_replacement(title, explicit_removals):
            continue
        before_block = before_blocks.get(title)
        after_block = after_blocks.get(title)
        if before_block is None or after_block is None:
            continue
        merged_lines = _merged_requirement_lines(before_block, after_block)
        if merged_lines == tuple(after_lines[after_block.start : after_block.end]):
            continue
        replacements.append((after_block.start, after_block.end, merged_lines))
    if not replacements:
        return after_text
    updated_lines = list(after_lines)
    for start, end, lines in sorted(replacements, reverse=True):
        updated_lines[start:end] = lines
    return '\n'.join(updated_lines) + ('\n' if after_text.endswith('\n') else '')


# ============================================================================
# Private Helpers
# ============================================================================


def _parse_requirement_blocks(text: str) -> dict[str, _RequirementBlock]:
    lines = tuple(text.splitlines())
    starts = [index for index, line in enumerate(lines) if line.startswith(_REQUIREMENT_PREFIX)]
    blocks = {}
    for position, start in enumerate(starts):
        end = starts[position + 1] if position + 1 < len(starts) else len(lines)
        block_lines = lines[start:end]
        title = block_lines[0].removeprefix(_REQUIREMENT_PREFIX).strip()
        scenarios = _parse_scenario_blocks(block_lines)
        first_scenario = _first_scenario_index(block_lines)
        prefix_end = len(block_lines) if first_scenario is None else first_scenario
        blocks[title] = _RequirementBlock(
            title=title,
            start=start,
            end=end,
            prefix_lines=tuple(block_lines[:prefix_end]),
            scenarios=scenarios,
        )
    return blocks


def _parse_scenario_blocks(lines: Sequence[str]) -> tuple[_ScenarioBlock, ...]:
    starts = [index for index, line in enumerate(lines) if line.startswith(_SCENARIO_PREFIX)]
    scenarios = []
    for position, start in enumerate(starts):
        end = starts[position + 1] if position + 1 < len(starts) else len(lines)
        scenario_lines = tuple(lines[start:end])
        title = scenario_lines[0].removeprefix(_SCENARIO_PREFIX).strip()
        scenarios.append(_ScenarioBlock(title=title, lines=scenario_lines))
    return tuple(scenarios)


def _first_scenario_index(lines: Sequence[str]) -> int | None:
    for index, line in enumerate(lines):
        if line.startswith(_SCENARIO_PREFIX):
            return index
    return None


def _merged_requirement_lines(
    before_block: _RequirementBlock,
    after_block: _RequirementBlock,
) -> tuple[str, ...]:
    after_scenarios = {scenario.title: scenario for scenario in after_block.scenarios}
    before_titles = {scenario.title for scenario in before_block.scenarios}
    merged_lines = list(after_block.prefix_lines)
    emitted = set()
    for before_scenario in before_block.scenarios:
        scenario = after_scenarios.get(before_scenario.title, before_scenario)
        merged_lines.extend(scenario.lines)
        emitted.add(scenario.title)
    for after_scenario in after_block.scenarios:
        if after_scenario.title in before_titles or after_scenario.title in emitted:
            continue
        merged_lines.extend(after_scenario.lines)
    return tuple(merged_lines)


def _delta_requirement_titles(
    delta_texts: Sequence[str],
    *,
    section: str,
) -> frozenset[str]:
    titles = set()
    for text in delta_texts:
        active_section = ''
        for line in text.splitlines():
            if line.startswith(_SECTION_PREFIX) and not line.startswith(_REQUIREMENT_PREFIX):
                active_section = line.removeprefix(_SECTION_PREFIX).strip()
                continue
            if active_section == section and line.startswith(_REQUIREMENT_PREFIX):
                titles.add(line.removeprefix(_REQUIREMENT_PREFIX).strip())
    return frozenset(titles)


def _explicit_removal_requirement_titles(delta_texts: Sequence[str]) -> frozenset[str]:
    titles = set()
    saw_removal_section = False
    for section in _REMOVAL_SECTIONS:
        section_titles = _delta_requirement_titles(delta_texts, section=section)
        if section_titles:
            titles.update(section_titles)
        elif _delta_section_present(delta_texts, section=section):
            saw_removal_section = True
    if saw_removal_section and not titles:
        titles.add(_WILDCARD_REQUIREMENT)
    return frozenset(titles)


def _delta_section_present(delta_texts: Sequence[str], *, section: str) -> bool:
    heading = f'{_SECTION_PREFIX}{section}'
    return any(line.strip() == heading for text in delta_texts for line in text.splitlines())


def _removal_allows_replacement(title: str, explicit_removals: frozenset[str]) -> bool:
    return _WILDCARD_REQUIREMENT in explicit_removals or title in explicit_removals
