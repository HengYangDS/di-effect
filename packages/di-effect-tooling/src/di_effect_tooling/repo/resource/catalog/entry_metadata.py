"""Resource catalog entry metadata helpers.

Responsibility: build default entry tags and apply tracked metadata overrides.
Usage: import from resource catalog generation when shaping entry owner/tag metadata.
Boundary: metadata normalization only; no filesystem traversal or catalog emission.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_stdlib.resources.paths import DEFAULT_SQL_DIALECT

# ============================================================================
# Public API
# ============================================================================


def build_catalog_entry_tags(
    pack_tags: Iterable[str],
    resource_type: str,
    domain: Iterable[str],
    dialect: Optional[str],
) -> List[str]:
    """Build deduplicated default tags for one generated resource entry."""
    tags: List[str] = []
    tags.extend(pack_tags)
    tags.append(resource_type)
    tags.extend(domain)
    if dialect and dialect != DEFAULT_SQL_DIALECT:
        tags.append(dialect)
    return _dedupe_tags(tags)


def apply_catalog_metadata_override(entry: dict, override: dict) -> Optional[str]:  # noqa: C901
    """Apply one metadata override payload to a generated resource entry."""
    if not override:
        return None
    uri = str(entry['uri'])
    updates: dict = {}
    owner = override.get('owner')
    if owner is not None:
        if not isinstance(owner, str) or not owner.strip():
            return f'override owner must be a non-empty string for {uri}'
        updates['owner'] = owner.strip()
    tags_base = None
    tags_base, error = _normalize_override_tag_list(override.get('tags'), field='tags', uri=uri)
    if error is not None:
        return error
    add_tags, error = _normalize_override_tag_list(
        override.get('add_tags'),
        field='add_tags',
        uri=uri,
    )
    if error is not None:
        return error
    if add_tags is not None:
        if tags_base is None:
            tags_base = list(entry.get('tags') or [])
        tags_base.extend(add_tags)
    if override.get('deprecated') is True:
        if tags_base is None:
            tags_base = list(entry.get('tags') or [])
        tags_base.append('deprecated')
    if tags_base is not None:
        updates['tags'] = _dedupe_tags(tags_base)
    entry.update(updates)
    return None


def extract_catalog_metadata_overrides(metadata: dict) -> Tuple[Dict[str, dict], List[str]]:
    """Extract normalized per-resource metadata overrides from one metadata payload."""
    if not metadata:
        return {}, []
    errors: List[str] = []
    overrides_payload = None
    for key in ('resources', 'overrides'):
        if key in metadata:
            overrides_payload = metadata.get(key)
            break
    if overrides_payload is None:
        return {}, errors
    if not isinstance(overrides_payload, dict):
        return {}, ['metadata overrides must be a mapping']
    overrides: Dict[str, dict] = {}
    for uri, payload in overrides_payload.items():
        if not isinstance(uri, str) or not uri.strip():
            errors.append('metadata override keys must be non-empty strings')
            continue
        normalized_uri = uri.strip()
        override, error = _normalize_override_payload(payload, uri=normalized_uri)
        if error is not None:
            errors.append(error)
            continue
        overrides[normalized_uri] = override
    return overrides, errors


# ============================================================================
# Private Helpers
# ============================================================================


def _dedupe_tags(tags: Iterable[str]) -> List[str]:
    seen = set()
    ordered: List[str] = []
    for tag in tags:
        if tag in seen:
            continue
        seen.add(tag)
        ordered.append(tag)
    return ordered


def _normalize_override_payload(payload: object, *, uri: str) -> Tuple[dict, Optional[str]]:
    if payload is None:
        return {}, None
    if not isinstance(payload, dict):
        return {}, f'override for {uri} must be a mapping'
    return dict(payload), None


def _normalize_override_tag_list(
    value: object,
    *,
    field: str,
    uri: str,
) -> Tuple[Optional[List[str]], Optional[str]]:
    if value is None:
        return None, None
    if not isinstance(value, list):
        return None, f'override {field} must be a list of strings for {uri}'
    items: List[str] = []
    for item in value:
        if not isinstance(item, str):
            return None, f'override {field} must be a list of strings for {uri}'
        token = item.strip()
        if token:
            items.append(token)
    return items, None
