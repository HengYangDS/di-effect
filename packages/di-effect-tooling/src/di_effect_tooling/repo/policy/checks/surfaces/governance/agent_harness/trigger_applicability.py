"""Agent harness review trigger applicability checks.

Responsibility: bind declared harness surfaces to changed-scope review trigger evidence.
Usage: import from the package-owned CLI surface and focused policy tests.
Boundary: changed-path inspection only; no repository mutation or OpenSpec lifecycle execution.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from collections.abc import Sequence
from pathlib import Path

from di_effect_stdlib.config.loaders.formats.json.load import load_json_mapping
from di_effect_tooling.repo.policy.checks.surfaces.governance.agent_harness.surface_map import (
    MAP_REL_PATH,
)
from di_effect_tooling.repo.runtime.paths.globs import matches_path_glob
from di_effect_tooling.runtime.shape import mapping_sequence
from di_effect_tooling.runtime.shape import string_sequence

# ============================================================================
# Types and Constants
# ============================================================================

CHECK_TITLE = 'Agent harness trigger applicability'
CHECK_HINT = (
    'When a changed path touches a mapped agent-harness surface, include review trigger '
    'handling evidence by updating the harness map or archiving an OpenSpec rationale.'
)
_DOSSIER_REL_PATH = 'docs/studies/dossiers/agent-harness-surface-map.md'
_HANDLING_EXACT_PATHS = frozenset(
    {
        MAP_REL_PATH.as_posix(),
        _DOSSIER_REL_PATH,
    }
)
_OPENSPEC_ARCHIVE_PREFIX = 'openspec/changes/archive/'

# ============================================================================
# Public API
# ============================================================================


def collect_agent_harness_trigger_applicability_issues(
    root: Path,
    changed_paths: Sequence[str],
) -> tuple[str, ...]:
    """Return changed-scope review-trigger applicability issues."""
    normalized_paths = tuple(_normalize_changed_path(path) for path in changed_paths)
    changed = tuple(path for path in normalized_paths if path and not path.startswith('var/'))
    if not changed or _has_review_trigger_handling_evidence(changed):
        return ()

    payload = _load_surface_map(root)
    if isinstance(payload, str):
        return (payload,)

    issues: list[str] = []
    for changed_path in changed:
        matches = _matching_surface_ids(payload, changed_path)
        if not matches:
            continue
        issues.append(
            f'{MAP_REL_PATH.as_posix()}: changed harness surface {changed_path} '
            f'matches surface_families[{", ".join(matches)}] but no review trigger handling '
            'evidence changed; update the harness map, archive an OpenSpec rationale, or record '
            'an explicit harness exclusion'
        )
    return tuple(issues)


# ============================================================================
# Private Helpers
# ============================================================================


def _load_surface_map(root: Path) -> Mapping[str, object] | str:
    map_path = root / MAP_REL_PATH
    if not map_path.is_file():
        return f'{MAP_REL_PATH.as_posix()}: missing agent harness surface map'
    try:
        return load_json_mapping(map_path, encoding='utf-8')
    except (OSError, ValueError) as exc:
        return f'{MAP_REL_PATH.as_posix()}: invalid JSON map: {exc}'


def _matching_surface_ids(payload: Mapping[str, object], changed_path: str) -> tuple[str, ...]:
    matches: list[str] = []
    for family in mapping_sequence(payload.get('surface_families')):
        surface_id = str(family.get('id') or '').strip()
        if not surface_id:
            continue
        if any(
            _path_matches_pattern(changed_path, pattern) for pattern in _canonical_paths(family)
        ):
            matches.append(surface_id)
    return tuple(matches)


def _canonical_paths(family: Mapping[str, object]) -> tuple[str, ...]:
    return tuple(
        pattern
        for pattern in (
            _normalize_changed_path(path) for path in string_sequence(family.get('canonical_paths'))
        )
        if pattern and not pattern.startswith('var/')
    )


def _path_matches_pattern(changed_path: str, pattern: str) -> bool:
    if _has_glob(pattern):
        return matches_path_glob(changed_path, pattern)
    return changed_path == pattern or changed_path.startswith(f'{pattern}/')


def _has_review_trigger_handling_evidence(changed_paths: Sequence[str]) -> bool:
    return any(_is_review_trigger_handling_path(path) for path in changed_paths)


def _is_review_trigger_handling_path(path: str) -> bool:
    if path in _HANDLING_EXACT_PATHS:
        return True
    return path.startswith(_OPENSPEC_ARCHIVE_PREFIX) and path.endswith(('.md', '.yaml', '.yml'))


def _normalize_changed_path(path: object) -> str:
    text = str(path or '').strip().replace('\\', '/')
    while text.startswith('./'):
        text = text[2:]
    return text


def _has_glob(pattern: str) -> bool:
    return any(token in pattern for token in '*?[')
