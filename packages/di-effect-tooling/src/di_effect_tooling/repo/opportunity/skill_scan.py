"""Skill opportunity discovery.

Responsibility: find actionable portfolio-quality issues in tracked skill folders.
Usage: called by the opportunity CLI to build deterministic skill scan rows.
Boundary: reads local skill Markdown, references, interface YAML, and skill proof suites only.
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

from di_effect_stdlib.config.loaders.formats.toml import load_toml_mapping
from di_effect_stdlib.io.text import read_lines
from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import read_text_lines
from di_effect_tooling.repo.opportunity.skill_proof.contract import (
    collect_skill_proof_opportunities,
)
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
_INTERFACE_META_SCHEMA_REF = 'resources/schema/docos/skill-interface.schema.json'
_SKILL_INVOCATION_TOKEN_RE = re.compile(r'\$[a-z0-9][a-z0-9-]*')
_EXTERNAL_SKILL_SOURCE_TOKENS = (
    'third-party skill',
    'third party skill',
    'external skill',
    'skill marketplace',
    'installable skill',
    'github repo path',
    '$codex_home/skills',
)
_SKILL_TRUST_BOUNDARY_TOKENS = (
    'provenance',
    'trusted source',
    'trust boundary',
    'allowlist',
    'pinned',
    'review',
    'approval',
    'checksum',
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
    rows.extend(collect_skill_proof_opportunities(root=root, skill_dir=skill_dir, text=text))
    rows.extend(_external_skill_trust_opportunities(skill_name, text, source_label='SKILL.md'))
    rows.extend(_reference_external_skill_trust_opportunities(root, skill_name, references))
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
    rows = _interface_meta_opportunities(
        root=root,
        skill_name=skill_name,
        interface_path=interface_path,
    )
    if not isinstance(interface, MappingABC):
        rows.append(
            _row(skill_name, 'missing_interface', 30, 'agents/interface.yaml interface mapping')
        )
        return rows
    interface_mapping = mapping_or_empty(interface)
    default_prompt = str(interface_mapping.get('default_prompt') or '').strip()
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


def _interface_meta_opportunities(
    *,
    root: Path,
    skill_name: str,
    interface_path: Path,
) -> list[dict[str, object]]:
    meta_path = interface_path.with_name('interface.yaml.meta.toml')
    if not meta_path.is_file():
        return [
            _row(
                skill_name,
                'missing_interface_meta',
                25,
                f'{_repo_rel(root, meta_path)}',
            )
        ]
    payload = _parse_toml_mapping(meta_path)
    schema_ref = str(payload.get('schema_ref') or '').strip()
    if schema_ref == _INTERFACE_META_SCHEMA_REF:
        return []
    return [
        _row(
            skill_name,
            'interface_meta_schema_mismatch',
            25,
            f'{_repo_rel(root, meta_path)} schema_ref must be {_INTERFACE_META_SCHEMA_REF!r}',
        )
    ]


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
        reference_lines = read_lines(reference_path, encoding='utf-8')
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


def _has_reference_toc(reference_lines: Sequence[str]) -> bool:
    return any(line.strip() in _REFERENCE_TOC_HEADERS for line in reference_lines[:30])


def _reference_external_skill_trust_opportunities(
    root: Path,
    skill_name: str,
    references: Sequence[Path],
) -> list[dict[str, object]]:
    rows = []
    for reference_path in references:
        reference_rel = _repo_rel(root, reference_path)
        rows.extend(
            _external_skill_trust_opportunities(
                skill_name,
                read_text(reference_path, encoding='utf-8'),
                source_label=reference_rel,
                path=reference_rel,
            )
        )
    return rows


def _external_skill_trust_opportunities(
    skill_name: str,
    text: str,
    *,
    source_label: str,
    path: str | None = None,
) -> list[dict[str, object]]:
    lowered_text = text.lower()
    source_token = next(
        (token for token in _EXTERNAL_SKILL_SOURCE_TOKENS if token in lowered_text),
        '',
    )
    if not source_token:
        return []
    if any(token in lowered_text for token in _SKILL_TRUST_BOUNDARY_TOKENS):
        return []
    return [
        _row(
            skill_name,
            'external_skill_without_trust_boundary',
            35,
            f'{source_label} mentions {source_token!r} without provenance or trust boundary',
            path=path,
        )
    ]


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
    payload = _yaml_safe_load(read_text(path, encoding='utf-8')) or {}
    return mapping_or_empty(payload) if isinstance(payload, MappingABC) else {}


def _parse_toml_mapping(path: Path) -> Mapping[str, object]:
    try:
        payload = load_toml_mapping(path, encoding='utf-8')
    except (OSError, TypeError, ValueError):
        return {}
    return mapping_or_empty(payload) if isinstance(payload, MappingABC) else {}


def _yaml_safe_load(text: str) -> object:
    return cast(Any, yaml.safe_load(text))


def _repo_rel(root: Path, path: Path) -> str:
    return path.resolve().relative_to(root.resolve()).as_posix()
