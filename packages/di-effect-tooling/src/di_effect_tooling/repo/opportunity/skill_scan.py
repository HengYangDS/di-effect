"""Skill opportunity discovery.

Responsibility: find actionable portfolio-quality issues in tracked skill folders.
Usage: called by the opportunity CLI to build deterministic skill scan rows.
Boundary: reads local skill Markdown, references, interface YAML, and eval YAML only.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from collections.abc import Mapping
from collections.abc import Mapping as MappingABC
from collections.abc import Sequence
from pathlib import Path
from typing import Any
from typing import cast

import yaml

from di_effect_stdlib.io.text import read_text_lines
from di_effect_tooling.runtime.shape import mapping_or_empty

# ============================================================================
# Types and Constants
# ============================================================================

_STALE_SKILL_TOKENS = (
    'python -m scripts',
    'agentic-team-' + 'gitlab',
    'YouTrack',
    'youtrack',
    '.config/tooling/agents',
    'tools/youtrack',
)
_LONG_SKILL_LINE_THRESHOLD = 120
_FRONTMATTER_MIN_LINES = 3
_REFERENCE_FILE_RELATIVE_PARTS = 2
_REFERENCE_TOC_LINE_THRESHOLD = 100
_REFERENCE_TOC_HEADERS = ('## Contents', '## Table of Contents')
_SKILL_INVOCATION_TOKEN_RE = re.compile(r'\$[a-z0-9][a-z0-9-]*')
_EVAL_VERSION = 1
_EVAL_REQUIRED_TOKENS = (
    'meta skill',
    'meta-skill',
    'skill evaluation',
    'trigger accuracy',
    'negative control',
    'forward-test',
)
_EVAL_CASE_KINDS = frozenset(
    (
        'positive_activation',
        'negative_activation',
        'boundary_activation',
        'closure_validation',
    )
)

# ============================================================================
# Public API
# ============================================================================


def collect_skill_opportunities(
    *,
    root: Path,
    skill_dir: Path,
    skill_md: Path,
) -> list[dict[str, object]]:
    """Collect deterministic opportunity rows for one skill directory."""
    text, lines = read_text_lines(skill_md, encoding='utf-8')
    metadata = _parse_frontmatter(lines)
    metadata_name = str(metadata.get('name') or '').strip()
    skill_name = metadata_name or skill_dir.name
    rows = []
    if not metadata_name:
        rows.append(_row(skill_name, 'missing_name', 50, 'SKILL.md frontmatter name'))
    elif metadata_name != skill_dir.name:
        rows.append(
            _row(
                skill_name,
                'frontmatter_name_mismatch',
                45,
                f'SKILL.md name {metadata_name!r} != directory {skill_dir.name!r}',
            )
        )
    description = str(metadata.get('description') or '').strip()
    if not description:
        rows.append(_row(skill_name, 'missing_description', 50, 'SKILL.md frontmatter'))
    elif 'use when' not in description.lower():
        rows.append(
            _row(
                skill_name,
                'missing_trigger_guidance',
                35,
                'SKILL.md frontmatter description lacks Use when trigger guidance',
            )
        )
    interface_path = skill_dir / 'agents' / 'interface.yaml'
    if not interface_path.is_file():
        rows.append(_row(skill_name, 'missing_interface', 30, 'agents/interface.yaml'))
    else:
        rows.extend(
            _interface_opportunities(
                root=root,
                skill_name=skill_dir.name,
                interface_path=interface_path,
            )
        )
    references = tuple(sorted((skill_dir / 'references').rglob('*.md')))
    rows.extend(_reference_opportunities(root=root, skill_dir=skill_dir, text=text))
    rows.extend(_eval_opportunities(root=root, skill_dir=skill_dir, text=text))
    if len(lines) > _LONG_SKILL_LINE_THRESHOLD and not references:
        rows.append(_row(skill_name, 'missing_reference', 10, 'long SKILL.md without reference'))
    for token in _STALE_SKILL_TOKENS:
        if token in text:
            rows.append(_row(skill_name, 'stale_token', 40, token))
    for row in rows:
        row.setdefault('path', _repo_rel(root, skill_md))
    return rows


# ============================================================================
# Private Helpers
# ============================================================================


def _interface_opportunities(
    *,
    root: Path,
    skill_name: str,
    interface_path: Path,
) -> list[dict[str, object]]:
    payload = _parse_yaml_mapping(interface_path)
    interface = payload.get('interface')
    if not isinstance(interface, MappingABC):
        return [
            _row(skill_name, 'missing_interface', 30, 'agents/interface.yaml interface mapping')
        ]
    default_prompt = str(interface.get('default_prompt') or '').strip()
    rows = []
    expected_prefix = f'Use ${skill_name}'
    if not default_prompt.startswith(expected_prefix):
        rows.append(
            _row(
                skill_name,
                'interface_prompt_mismatch',
                35,
                f'{_repo_rel(root, interface_path)} default_prompt must start {expected_prefix!r}',
            )
        )
    expected_token = f'${skill_name}'
    for token in sorted(set(_SKILL_INVOCATION_TOKEN_RE.findall(default_prompt))):
        if token == expected_token:
            continue
        rows.append(
            _row(
                skill_name,
                'interface_foreign_skill_token',
                35,
                f'{_repo_rel(root, interface_path)} default_prompt invokes {token!r}',
            )
        )
    return rows


def _reference_opportunities(
    *,
    root: Path,
    skill_dir: Path,
    text: str,
) -> list[dict[str, object]]:
    skill_name = skill_dir.name
    rows = []
    references = tuple(sorted((skill_dir / 'references').rglob('*.md')))
    if '## References' not in text:
        rows.append(_row(skill_name, 'missing_references_section', 35, 'SKILL.md ## References'))
    if not references:
        if '## References' in text and 'No bundled references' not in text:
            rows.append(
                _row(
                    skill_name,
                    'missing_inline_reference_marker',
                    25,
                    'SKILL.md ## References lacks No bundled references',
                )
            )
        return rows
    for reference_path in references:
        reference_rel = _repo_rel(skill_dir, reference_path)
        if len(reference_path.relative_to(skill_dir).parts) != _REFERENCE_FILE_RELATIVE_PARTS:
            rows.append(_row(skill_name, 'nested_reference', 25, _repo_rel(root, reference_path)))
        if reference_rel not in text:
            rows.append(
                _row(
                    skill_name,
                    'missing_reference_link',
                    25,
                    f'SKILL.md does not link {reference_rel}',
                )
            )
        reference_lines = reference_path.read_text(encoding='utf-8').splitlines()
        if len(reference_lines) > _REFERENCE_TOC_LINE_THRESHOLD and not _has_reference_toc(
            reference_lines
        ):
            rows.append(
                _row(
                    skill_name,
                    'reference_missing_contents',
                    20,
                    _repo_rel(root, reference_path),
                )
            )
    return rows


def _eval_opportunities(
    *,
    root: Path,
    skill_dir: Path,
    text: str,
) -> list[dict[str, object]]:
    skill_name = skill_dir.name
    eval_path = skill_dir / 'eval.yaml'
    if not eval_path.is_file():
        lowered_text = text.lower()
        if any(token in lowered_text for token in _EVAL_REQUIRED_TOKENS):
            return [_row(skill_name, 'missing_eval_contract', 30, 'skills/<skill>/eval.yaml')]
        return []
    eval_rel = _repo_rel(root, eval_path)
    payload = _parse_yaml_mapping(eval_path)
    eval_payload = payload.get('eval')
    if not isinstance(eval_payload, MappingABC):
        return [_row(skill_name, 'eval_missing_root', 35, 'eval mapping', path=eval_rel)]
    rows = []
    if eval_payload.get('version') != _EVAL_VERSION:
        rows.append(
            _row(
                skill_name,
                'eval_version_mismatch',
                25,
                f'{eval_rel} eval.version must be {_EVAL_VERSION}',
                path=eval_rel,
            )
        )
    declared_skill = str(eval_payload.get('skill') or '').strip()
    if declared_skill != skill_name:
        rows.append(
            _row(
                skill_name,
                'eval_skill_mismatch',
                35,
                f'{eval_rel} eval.skill must be {skill_name!r}',
                path=eval_rel,
            )
        )
    cases = eval_payload.get('cases')
    if not _is_sequence(cases):
        rows.append(
            _row(
                skill_name,
                'eval_missing_cases',
                30,
                f'{eval_rel} eval.cases',
                path=eval_rel,
            )
        )
        return rows
    if len(cases) == 0:
        rows.append(
            _row(
                skill_name,
                'eval_missing_cases',
                30,
                f'{eval_rel} eval.cases',
                path=eval_rel,
            )
        )
        return rows
    for index, case in enumerate(cases, start=1):
        if not isinstance(case, MappingABC):
            rows.append(
                _row(
                    skill_name,
                    'eval_case_invalid',
                    25,
                    f'{eval_rel} eval.cases[{index}] must be a mapping',
                    path=eval_rel,
                )
            )
            continue
        rows.extend(
            _eval_case_opportunities(
                skill_name=skill_name,
                eval_rel=eval_rel,
                index=index,
                case=case,
            )
        )
    return rows


def _eval_case_opportunities(
    *,
    skill_name: str,
    eval_rel: str,
    index: int,
    case: Mapping[object, object],
) -> list[dict[str, object]]:
    rows = []
    case_id = str(case.get('id') or '').strip()
    if not case_id:
        rows.append(
            _row(
                skill_name,
                'eval_case_missing_id',
                20,
                f'{eval_rel} eval.cases[{index}].id',
                path=eval_rel,
            )
        )
    prompt = str(case.get('prompt') or '').strip()
    if not prompt:
        rows.append(
            _row(
                skill_name,
                'eval_case_missing_prompt',
                25,
                f'{eval_rel} eval.cases[{index}].prompt',
                path=eval_rel,
            )
        )
    kind = str(case.get('kind') or '').strip()
    if kind not in _EVAL_CASE_KINDS:
        rows.append(
            _row(
                skill_name,
                'eval_case_kind_invalid',
                25,
                f'{eval_rel} eval.cases[{index}].kind must be one of {sorted(_EVAL_CASE_KINDS)!r}',
                path=eval_rel,
            )
        )
        return rows
    expected_skills = _string_sequence(case.get('expected_skills'))
    forbidden_skills = _string_sequence(case.get('forbidden_skills'))
    validation_commands = _string_sequence(case.get('validation_commands'))
    if kind == 'positive_activation' and skill_name not in expected_skills:
        rows.append(
            _row(
                skill_name,
                'eval_case_missing_expected_skill',
                30,
                f'{eval_rel} eval.cases[{index}] must expect {skill_name!r}',
                path=eval_rel,
            )
        )
    if kind == 'negative_activation' and skill_name not in forbidden_skills:
        rows.append(
            _row(
                skill_name,
                'eval_case_missing_forbidden_skill',
                30,
                f'{eval_rel} eval.cases[{index}] must forbid {skill_name!r}',
                path=eval_rel,
            )
        )
    if kind == 'boundary_activation' and not (expected_skills or forbidden_skills):
        rows.append(
            _row(
                skill_name,
                'eval_case_missing_expectation',
                25,
                f'{eval_rel} eval.cases[{index}] must name expected_skills or forbidden_skills',
                path=eval_rel,
            )
        )
    if kind == 'closure_validation' and not validation_commands:
        rows.append(
            _row(
                skill_name,
                'eval_case_missing_validation',
                25,
                f'{eval_rel} eval.cases[{index}] must name validation_commands',
                path=eval_rel,
            )
        )
    return rows


def _has_reference_toc(reference_lines: Sequence[str]) -> bool:
    return any(line.strip() in _REFERENCE_TOC_HEADERS for line in reference_lines[:30])


def _row(
    skill: str,
    issue: str,
    severity: int,
    evidence: str,
    *,
    path: str | None = None,
) -> dict[str, object]:
    row: dict[str, object] = {
        'id': re.sub(r'[^A-Za-z0-9_.:-]+', '-', f'{skill}:{issue}').strip('-'),
        'skill': skill,
        'issue': issue,
        'severity': severity,
        'evidence': evidence,
    }
    if path is not None:
        row['path'] = path
    return row


def _is_sequence(value: object) -> bool:
    return isinstance(value, Sequence) and not isinstance(value, (str, bytes))


def _string_sequence(value: object) -> tuple[str, ...]:
    if not _is_sequence(value):
        return ()
    return tuple(item.strip() for item in value if isinstance(item, str) and item.strip())


def _parse_frontmatter(lines: Sequence[str]) -> dict[str, object]:
    if len(lines) < _FRONTMATTER_MIN_LINES or lines[0].strip() != '---':
        return {}
    for index, line in enumerate(lines[1:], start=1):
        if line.strip() != '---':
            continue
        payload = _yaml_safe_load('\n'.join(lines[1:index])) or {}
        return mapping_or_empty(payload) if isinstance(payload, MappingABC) else {}
    return {}


def _parse_yaml_mapping(path: Path) -> Mapping[str, object]:
    payload = _yaml_safe_load(path.read_text(encoding='utf-8')) or {}
    return mapping_or_empty(payload) if isinstance(payload, MappingABC) else {}


def _yaml_safe_load(text: str) -> object:
    return cast(Any, yaml.safe_load(text))


def _repo_rel(root: Path, path: Path) -> str:
    return path.resolve().relative_to(root.resolve()).as_posix()
