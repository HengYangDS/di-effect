"""Agent harness repository artifact reference validation.

Responsibility: validate local harness-map refs that point at map fields or repository artifacts.
Usage: imported by the agent-harness surface-map doctor row validators.
Boundary: read-only local path and fragment validation; no remote fetches or repository mutation.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from collections.abc import Mapping
from pathlib import Path
from urllib.parse import unquote

from di_effect_stdlib.io.text import read_text

# ============================================================================
# Types and Constants
# ============================================================================

HARNESS_MAP_REL_PATH = Path('docs') / '_meta' / 'agent_harness_surface_map.json'

_HEADING_RE = re.compile(r'^(?P<level>#{1,6})\s+(?P<title>.+?)\s*#*\s*$', re.MULTILINE)
_INLINE_LINK_RE = re.compile(r'\[([^\]]+)\]\([^)]+\)')
_CODE_SPAN_RE = re.compile(r'`([^`]*)`')
_MARKDOWN_SUFFIXES = frozenset({'.md', '.markdown'})

# ============================================================================
# Public API
# ============================================================================


def collect_map_or_artifact_ref_issue(
    root: Path,
    payload: Mapping[str, object],
    raw_ref: str,
    prefix: str,
    field: str,
    issues: list[str],
) -> None:
    """Append issues for a ref that may target a map field or repository artifact."""
    if not raw_ref:
        issues.append(f'{prefix}.{field} contains an empty ref')
        return
    if raw_ref.startswith(('http://', 'https://')):
        issues.append(
            f'{prefix}.{field} must reference map fields or repository artifacts: {raw_ref}'
        )
        return
    ref_path, fragment = _split_fragment(raw_ref)
    if '/' in ref_path:
        _collect_artifact_ref_issue(
            root, payload, ref_path, fragment, raw_ref, prefix, field, issues
        )
        return
    top_level_field = ref_path.split('.', maxsplit=1)[0]
    if top_level_field not in payload:
        issues.append(f'{prefix}.{field} references unknown map field: {raw_ref}')


def collect_repo_artifact_ref_issue(
    root: Path,
    payload: Mapping[str, object],
    raw_ref: str,
    prefix: str,
    field: str,
    issues: list[str],
) -> None:
    """Append issues for a ref that must target a repository artifact."""
    if not raw_ref:
        issues.append(f'{prefix}.{field} contains an empty ref')
        return
    if raw_ref.startswith(('http://', 'https://')):
        issues.append(f'{prefix}.{field} must reference repository artifacts: {raw_ref}')
        return
    ref_path, fragment = _split_fragment(raw_ref)
    if not ref_path:
        issues.append(f'{prefix}.{field} contains an empty path')
        return
    if '*' in ref_path:
        _collect_glob_ref_issue(root, ref_path, fragment, raw_ref, prefix, field, issues)
        return
    _collect_artifact_ref_issue(root, payload, ref_path, fragment, raw_ref, prefix, field, issues)


# ============================================================================
# Private Helpers
# ============================================================================


def _collect_artifact_ref_issue(
    root: Path,
    payload: Mapping[str, object],
    ref_path: str,
    fragment: str,
    raw_ref: str,
    prefix: str,
    field: str,
    issues: list[str],
) -> None:
    target_path = root / ref_path
    if not target_path.exists():
        issues.append(f'{prefix}.{field} missing repository artifact: {raw_ref}')
        return
    if fragment:
        _collect_fragment_issue(
            target_path, payload, ref_path, fragment, raw_ref, prefix, field, issues
        )


def _collect_glob_ref_issue(
    root: Path,
    ref_path: str,
    fragment: str,
    raw_ref: str,
    prefix: str,
    field: str,
    issues: list[str],
) -> None:
    if fragment:
        issues.append(f'{prefix}.{field} glob refs must not use fragments: {raw_ref}')
        return
    if not tuple(root.glob(ref_path)):
        issues.append(f'{prefix}.{field} glob has no matches: {raw_ref}')


def _collect_fragment_issue(
    target_path: Path,
    payload: Mapping[str, object],
    ref_path: str,
    fragment: str,
    raw_ref: str,
    prefix: str,
    field: str,
    issues: list[str],
) -> None:
    normalized_fragment = _normalize_fragment(fragment)
    if Path(ref_path) == HARNESS_MAP_REL_PATH:
        if normalized_fragment not in payload:
            issues.append(
                f'{prefix}.{field} fragment #{normalized_fragment} does not reference a '
                f'harness map field: {raw_ref}'
            )
        return
    if target_path.suffix.lower() not in _MARKDOWN_SUFFIXES:
        issues.append(f'{prefix}.{field} anchor target must be Markdown: {raw_ref}')
        return
    if normalized_fragment not in _markdown_anchors(read_text(target_path, encoding='utf-8')):
        issues.append(f'{prefix}.{field} anchor #{normalized_fragment} does not exist: {raw_ref}')


def _split_fragment(value: str) -> tuple[str, str]:
    if '#' not in value:
        return value, ''
    ref_path, fragment = value.split('#', maxsplit=1)
    return ref_path, fragment


def _markdown_anchors(text: str) -> frozenset[str]:
    counts: dict[str, int] = {}
    anchors: list[str] = []
    for match in _HEADING_RE.finditer(text):
        slug = _slug(match.group('title'))
        count = counts.get(slug, 0)
        counts[slug] = count + 1
        anchors.append(slug if count == 0 else f'{slug}-{count}')
    return frozenset(anchors)


def _normalize_fragment(fragment: str) -> str:
    return _slug(unquote(fragment).strip().lstrip('#'))


def _slug(value: str) -> str:
    text = _INLINE_LINK_RE.sub(r'\1', value)
    text = _CODE_SPAN_RE.sub(r'\1', text)
    text = text.lower()
    text = re.sub(r'[^\w\s-]', '', text)
    return re.sub(r'\s+', '-', text.strip())
