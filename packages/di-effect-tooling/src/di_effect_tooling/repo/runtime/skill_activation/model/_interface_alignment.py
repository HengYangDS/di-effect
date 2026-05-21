"""Skill interface-alignment governance.

Responsibility: enforce identity and invocation alignment across skill metadata and interfaces.
Usage: import from skill-activation contract checks when validating skill portfolio shape.
Boundary: reads skill Markdown frontmatter and bundled interface YAML only.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from collections.abc import Mapping
from pathlib import Path
from typing import Any
from typing import cast

import yaml

from di_effect_core.normalize.tokens.text import text_token
from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import read_text_lines
from di_effect_tooling.runtime.shape import mapping_or_empty

# ============================================================================
# Types and Constants
# ============================================================================

_SKILL_INVOCATION_TOKEN_RE = re.compile(r'\$[a-z0-9][a-z0-9-]*')
_FRONTMATTER_MIN_LINES = 3

# ============================================================================
# Public API
# ============================================================================


def collect_interface_alignment_issues(root: Path) -> list[str]:
    """Collect skill identity, trigger-description, and interface prompt drift issues."""
    issues: list[str] = []
    for skill_dir in _iter_skill_dirs(root):
        skill_path = skill_dir / 'SKILL.md'
        skill_rel = _repo_relative(root, skill_path)
        metadata, frontmatter_error = _frontmatter_mapping(skill_path)
        if frontmatter_error:
            issues.append(f'{skill_rel}: invalid frontmatter: {frontmatter_error}')
            continue
        skill_name = text_token(metadata.get('name'))
        if not skill_name:
            issues.append(f'{skill_rel}: frontmatter name is required')
            skill_name = skill_dir.name
        elif skill_name != skill_dir.name:
            issues.append(
                f'{skill_rel}: frontmatter name {skill_name!r} must match skill directory '
                f'{skill_dir.name!r}'
            )
        description = text_token(metadata.get('description'))
        if not description:
            issues.append(f'{skill_rel}: frontmatter description is required')
        elif 'use when' not in description.lower():
            issues.append(
                f'{skill_rel}: frontmatter description must include Use when trigger guidance'
            )
        issues.extend(_interface_issues(root, skill_dir, skill_name=skill_dir.name))
    return issues


# ============================================================================
# Private Helpers
# ============================================================================


def _interface_issues(root: Path, skill_dir: Path, *, skill_name: str) -> list[str]:
    issues: list[str] = []
    interface_path = skill_dir / 'agents' / 'interface.yaml'
    interface_rel = _repo_relative(root, interface_path)
    if not interface_path.is_file():
        return [f'{interface_rel}: skill is missing canonical interface']
    payload, load_error = _yaml_mapping(interface_path)
    if load_error:
        return [f'{interface_rel}: invalid YAML: {load_error}']
    interface_payload = payload.get('interface')
    if not isinstance(interface_payload, Mapping):
        return [f'{interface_rel}: interface mapping is required']
    interface = mapping_or_empty(interface_payload)
    for field in ('display_name', 'short_description', 'default_prompt'):
        if not text_token(interface.get(field)):
            issues.append(f'{interface_rel}: interface.{field} is required')
    default_prompt = text_token(interface.get('default_prompt'))
    if default_prompt:
        expected_prefix = f'Use ${skill_name}'
        if not default_prompt.startswith(expected_prefix):
            issues.append(
                f'{interface_rel}: interface.default_prompt must start with {expected_prefix!r}'
            )
        expected_token = f'${skill_name}'
        for token in sorted(set(_SKILL_INVOCATION_TOKEN_RE.findall(default_prompt))):
            if token == expected_token:
                continue
            issues.append(
                f'{interface_rel}: interface.default_prompt must not invoke non-own '
                f'skill token {token!r}'
            )
    return issues


def _frontmatter_mapping(path: Path) -> tuple[Mapping[str, object], str | None]:
    _, lines = read_text_lines(path, encoding='utf-8')
    if len(lines) < _FRONTMATTER_MIN_LINES or lines[0].strip() != '---':
        return {}, None
    for index, line in enumerate(lines[1:], start=1):
        if line.strip() != '---':
            continue
        payload, load_error = _yaml_payload('\n'.join(lines[1:index]))
        if load_error:
            return {}, load_error
        if isinstance(payload, Mapping):
            return cast(Mapping[str, object], payload), None
        return {}, 'frontmatter must be a mapping'
    return {}, 'closing frontmatter delimiter not found'


def _yaml_mapping(path: Path) -> tuple[Mapping[str, object], str | None]:
    payload, load_error = _yaml_payload(read_text(path, encoding='utf-8'))
    if load_error:
        return {}, load_error
    if isinstance(payload, Mapping):
        return cast(Mapping[str, object], payload), None
    return {}, 'YAML document must be a mapping'


def _yaml_payload(text: str) -> tuple[object, str | None]:
    try:
        return cast(Any, yaml.safe_load(text)) or {}, None
    except yaml.YAMLError as exc:
        return {}, str(exc)


def _iter_skill_dirs(root: Path) -> tuple[Path, ...]:
    skill_root = root / 'skills'
    if not skill_root.is_dir():
        return ()
    return tuple(
        skill_dir
        for skill_dir in sorted(skill_root.iterdir())
        if skill_dir.is_dir() and (skill_dir / 'SKILL.md').is_file()
    )


def _repo_relative(root: Path, path: Path) -> str:
    return path.relative_to(root).as_posix()
