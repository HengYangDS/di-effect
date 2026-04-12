"""Skill-discovery catalog helpers.

Responsibility: Load skill catalog entries and parse tracked SKILL.md frontmatter for discovery.
Usage: Call from local-first discovery flows to read available skills and metadata.
Boundary: Repo-local skill-file reads only; no ranking or diagnostic side effects.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict

import yaml  # type: ignore[import]

from di_effect_stdlib.io.text import read_lines

# ============================================================================
# Exports
# ============================================================================

__all__ = ['load_skill_catalog', 'parse_skill_frontmatter']

# ============================================================================
# Public API
# ============================================================================

_SKILL_FRONTMATTER_MIN_LINES = 3


def load_skill_catalog(skills_root: Path) -> Dict[str, Dict[str, str]]:
    """Load available skills from SKILL.md frontmatter.

    Args:
        skills_root (Path): Skill root directory.

    Returns:
        Dict[str, Dict[str, str]]: Catalog keyed by skill name.
    """
    catalog: Dict[str, Dict[str, str]] = {}
    if not skills_root.exists():
        return catalog
    for entry in sorted(skills_root.iterdir()):
        if not entry.is_dir():
            continue
        skill_md = entry / 'SKILL.md'
        if not skill_md.exists():
            continue
        frontmatter = parse_skill_frontmatter(skill_md)
        name = frontmatter.get('name') or entry.name
        catalog[name] = {
            'path': str(skill_md),
            'description': frontmatter.get('description', ''),
        }
    return catalog


def parse_skill_frontmatter(path: Path) -> Dict[str, str]:
    """Parse YAML frontmatter fields from one skill markdown file.

    Args:
        path (Path): Target SKILL.md path.

    Returns:
        Dict[str, str]: Parsed frontmatter fields.
    """
    lines = read_lines(path, encoding='utf-8')
    if len(lines) < _SKILL_FRONTMATTER_MIN_LINES or lines[0].strip() != '---':
        return {}
    closing_index = None
    for index, line in enumerate(lines[1:], start=1):
        if line.strip() == '---':
            closing_index = index
            break
    if closing_index is None:
        return {}
    raw_frontmatter = '\n'.join(lines[1:closing_index])
    try:
        payload = yaml.safe_load(raw_frontmatter) or {}
    except yaml.YAMLError:
        return {}
    if not isinstance(payload, dict):
        return {}
    normalized: Dict[str, str] = {}
    for key, value in payload.items():
        text_value = str(value).strip()
        if text_value:
            normalized[str(key).strip()] = text_value
    return normalized
