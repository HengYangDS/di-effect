"""OpenSpec capability-local profile loading and validation helpers.

Responsibility: Load tracked capability metadata from live capability directories.
Usage: Import from taxonomy projection, routing, and validation helpers.
Boundary: Local TOML parsing only; no subprocess or network access.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import Iterable
from typing import List
from typing import Mapping
from typing import Optional
from typing import Set
from typing import Tuple

from di_effect_compat.attrs import frozen
from di_effect_compat.toml import tomllib
from di_effect_tooling.repo.openspec_dynamic_facets import load_dynamic_facet_axes
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'CapabilityFamily',
    'CapabilityProfile',
    'OPENSPEC_CAPABILITY_FAMILIES_PATH',
    'OPENSPEC_CAPABILITY_PROFILE_FILENAME',
    'OPENSPEC_CAPABILITY_PROFILES_GLOB',
    'capability_alias_map',
    'capability_profile_path',
    'live_capability_dirs',
    'load_capability_family_catalog',
    'load_capability_families',
    'load_openspec_capability_profiles',
    'validate_capability_profiles',
]

# ============================================================================
# Types and Constants
# ============================================================================

OPENSPEC_CAPABILITY_PROFILE_FILENAME = 'capability.toml'
OPENSPEC_CAPABILITY_PROFILES_GLOB = 'openspec/specs/*/capability.toml'
OPENSPEC_CAPABILITY_FAMILIES_PATH = Path('openspec/specs/families.toml')


@frozen
class CapabilityProfile:
    """Tracked support metadata for one live capability.

    Attributes:
        capability (str): Live capability name.
        family (str): Declared capability family.
        owner_object (str): Primary owner object for routing identity.
        primary_invariant (str): Invariant that distinguishes the capability.
        routing_question (str): Question used to route change requests.
        decision_axes (Tuple[str, ...]): Dynamic facet axes relevant to this capability.
        aliases (Tuple[str, ...]): Historical aliases that normalize to the live capability.
        recommended_facets (Dict[str, Tuple[str, ...]]): Recommended dynamic facet values by axis.
        profile_path (str): Repo-relative path to the capability profile file.
    """

    capability: str
    family: str
    owner_object: str
    primary_invariant: str
    routing_question: str
    decision_axes: Tuple[str, ...]
    aliases: Tuple[str, ...]
    recommended_facets: Dict[str, Tuple[str, ...]]
    profile_path: str = ''


@frozen
class CapabilityFamily:
    """Tracked support metadata for one capability family.

    Attributes:
        family (str): Canonical capability family name.
        description (str): Human-readable description for taxonomy output.
        catalog_path (str): Repo-relative path to the family catalog source.
    """

    family: str
    description: str
    catalog_path: str = ''


# ============================================================================
# Public API
# ============================================================================


def live_capability_dirs(root: Optional[Path] = None) -> Tuple[Path, ...]:
    """Return live capability directories that publish a normative spec.

    Args:
        root (Optional[Path]): Repository root override.

    Returns:
        Tuple[Path, ...]: Sorted live capability directories containing `spec.md`.
    """
    resolved_root = (root or repo_root()).resolve()
    specs_root = resolved_root / 'openspec' / 'specs'
    if not specs_root.is_dir():
        return ()
    directories: List[Path] = []
    for child in sorted(specs_root.iterdir()):
        if child.is_dir() and (child / 'spec.md').is_file():
            directories.append(child)
    return tuple(directories)


def capability_profile_path(capability_dir: Path) -> Path:
    """Return the canonical local profile path for one capability directory.

    Args:
        capability_dir (Path): Live capability directory.

    Returns:
        Path: Canonical sibling `capability.toml` path.
    """
    return capability_dir / OPENSPEC_CAPABILITY_PROFILE_FILENAME


def load_capability_family_catalog(
    root: Optional[Path] = None,
) -> Dict[str, CapabilityFamily]:
    """Return tracked capability family metadata keyed by family name.

    Args:
        root (Optional[Path]): Repository root override.

    Returns:
        Dict[str, CapabilityFamily]: Family metadata keyed by canonical family name.

    Raises:
        TypeError: If the family catalog payload has invalid types.
        ValueError: If a family name is blank.
    """
    resolved_root = (root or repo_root()).resolve()
    catalog_path = resolved_root / OPENSPEC_CAPABILITY_FAMILIES_PATH
    if not catalog_path.is_file():
        return {}
    payload = _load_family_catalog_payload(catalog_path)
    families_payload = payload.get('families', {})
    if not isinstance(families_payload, dict):
        msg = '{0}: capability family catalog must define a [families] table'.format(
            OPENSPEC_CAPABILITY_FAMILIES_PATH.as_posix()
        )
        raise TypeError(msg)
    catalog: Dict[str, CapabilityFamily] = {}
    for raw_family, raw_body in families_payload.items():
        if not isinstance(raw_family, str):
            raise TypeError('OpenSpec capability family names must be strings')
        family = raw_family.strip()
        if not family:
            raise ValueError('OpenSpec capability family names must not be blank')
        if not isinstance(raw_body, dict):
            msg = 'OpenSpec capability family `{0}` must decode to a TOML table'.format(family)
            raise TypeError(msg)
        catalog[family] = CapabilityFamily(
            family=family,
            description=_required_string(
                raw_body.get('description'),
                label=f'family `{family}` description',
            ),
            catalog_path=OPENSPEC_CAPABILITY_FAMILIES_PATH.as_posix(),
        )
    return catalog


def load_capability_families(root: Optional[Path] = None) -> Tuple[str, ...]:
    """Return the declared capability family names in sorted order.

    Args:
        root (Optional[Path]): Repository root override.

    Returns:
        Tuple[str, ...]: Sorted capability family names.
    """
    catalog = load_capability_family_catalog(root)
    if catalog:
        return tuple(sorted(catalog))
    families = {entry.family for entry in load_openspec_capability_profiles(root).values()}
    return tuple(sorted(families))


def load_openspec_capability_profiles(
    root: Optional[Path] = None,
) -> Dict[str, CapabilityProfile]:
    """Return capability-local profiles keyed by live capability name.

    Args:
        root (Optional[Path]): Repository root override.

    Returns:
        Dict[str, CapabilityProfile]: Capability profiles keyed by live capability name.
    """
    resolved_root = (root or repo_root()).resolve()
    profiles: Dict[str, CapabilityProfile] = {}
    for capability_dir in live_capability_dirs(resolved_root):
        capability = capability_dir.name
        profile_path = capability_profile_path(capability_dir)
        if not profile_path.is_file():
            continue
        payload = _load_profile_payload(profile_path)
        profiles[capability] = CapabilityProfile(
            capability=capability,
            family=_required_string(
                payload.get('family'), label=f'capability `{capability}` family'
            ),
            owner_object=_required_string(
                payload.get('owner_object'),
                label=f'capability `{capability}` owner_object',
            ),
            primary_invariant=_required_string(
                payload.get('primary_invariant'),
                label=f'capability `{capability}` primary_invariant',
            ),
            routing_question=_required_string(
                payload.get('routing_question'),
                label=f'capability `{capability}` routing_question',
            ),
            decision_axes=_string_tuple(
                payload.get('decision_axes', []),
                label=f'capability `{capability}` decision_axes',
            ),
            aliases=_string_tuple(
                payload.get('aliases', []),
                label=f'capability `{capability}` aliases',
            ),
            recommended_facets=_facet_mapping(
                payload.get('recommended_facets', {}),
                label=f'capability `{capability}` recommended_facets',
            ),
            profile_path=profile_path.relative_to(resolved_root).as_posix(),
        )
    return profiles


def capability_alias_map(
    profiles: Optional[Mapping[str, CapabilityProfile]] = None,
    *,
    root: Optional[Path] = None,
) -> Dict[str, str]:
    """Return historical alias to live capability mapping.

    Args:
        profiles (Optional[Mapping[str, CapabilityProfile]]): Preloaded capability profiles.
        root (Optional[Path]): Repository root override used when profiles are not supplied.

    Returns:
        Dict[str, str]: Alias-to-live-capability mapping.
    """
    rows = dict(profiles or load_openspec_capability_profiles(root))
    alias_map: Dict[str, str] = {}
    for capability, entry in rows.items():
        for alias in entry.aliases:
            alias_map[alias] = capability
    return alias_map


def validate_capability_profiles(
    profiles: Optional[Mapping[str, CapabilityProfile]] = None,
    *,
    family_catalog: Optional[Mapping[str, CapabilityFamily]] = None,
    live_capabilities: Optional[Iterable[str]] = None,
    facet_axes: Optional[Mapping[str, Tuple[str, ...]]] = None,
    root: Optional[Path] = None,
) -> List[str]:
    """Validate capability-local profile consistency and return issues.

    Args:
        profiles (Optional[Mapping[str, CapabilityProfile]]): Preloaded capability profiles.
        family_catalog (Optional[Mapping[str, CapabilityFamily]]): Preloaded capability families.
        live_capabilities (Optional[Iterable[str]]): Explicit live capability names to validate.
        facet_axes (Optional[Mapping[str, Tuple[str, ...]]]): Dynamic facet registry override.
        root (Optional[Path]): Repository root override used when lookups are needed.

    Returns:
        List[str]: Validation issues describing taxonomy/profile inconsistencies.
    """
    resolved_profiles = dict(profiles or load_openspec_capability_profiles(root))
    resolved_family_catalog = dict(family_catalog or load_capability_family_catalog(root))
    resolved_facet_axes = dict(facet_axes or load_dynamic_facet_axes())
    issues: List[str] = []
    issues.extend(_validate_family_catalog(resolved_family_catalog))
    issues.extend(
        _validate_local_profile_alignment(
            resolved_profiles,
            live_capabilities=live_capabilities,
            root=root,
        )
    )
    issues.extend(
        _validate_family_alignment(
            resolved_profiles,
            family_catalog=resolved_family_catalog,
        )
    )
    issues.extend(_validate_owner_tuple_uniqueness(resolved_profiles))
    issues.extend(_validate_routing_question_uniqueness(resolved_profiles))
    issues.extend(_validate_aliases(resolved_profiles))
    issues.extend(
        _validate_decision_axes(
            resolved_profiles,
            facet_axes=resolved_facet_axes,
        )
    )
    issues.extend(
        _validate_recommended_facets(
            resolved_profiles,
            facet_axes=resolved_facet_axes,
        )
    )
    return issues


# ============================================================================
# Private Helpers
# ============================================================================


def _load_profile_payload(path: Path) -> Dict[str, object]:
    """Load one capability profile TOML payload.

    Args:
        path (Path): Capability profile TOML path.

    Returns:
        Dict[str, object]: Parsed TOML payload.

    Raises:
        TypeError: If the TOML root is not a table.
        ValueError: If the TOML content is invalid.
    """
    try:
        with path.open('rb') as handle:
            payload = tomllib.load(handle)
    except tomllib.TOMLDecodeError as exc:
        message = '{0}: invalid capability profile TOML: {1}'.format(path.as_posix(), exc)
        raise ValueError(message) from exc
    if not isinstance(payload, dict):
        msg = '{0}: capability profile must decode to a TOML table'.format(path.as_posix())
        raise TypeError(msg)
    return payload


def _load_family_catalog_payload(path: Path) -> Dict[str, object]:
    """Load one capability family catalog TOML payload.

    Args:
        path (Path): Capability family catalog TOML path.

    Returns:
        Dict[str, object]: Parsed TOML payload.

    Raises:
        TypeError: If the TOML root is not a table.
        ValueError: If the TOML content is invalid.
    """
    try:
        with path.open('rb') as handle:
            payload = tomllib.load(handle)
    except tomllib.TOMLDecodeError as exc:
        message = '{0}: invalid capability family catalog TOML: {1}'.format(
            path.as_posix(),
            exc,
        )
        raise ValueError(message) from exc
    if not isinstance(payload, dict):
        msg = '{0}: capability family catalog must decode to a TOML table'.format(path.as_posix())
        raise TypeError(msg)
    return payload


def _required_string(value: object, *, label: str) -> str:
    """Return one required non-blank string value.

    Args:
        value (object): Candidate value.
        label (str): Source label used in diagnostics.

    Returns:
        str: Normalized non-blank string value.

    Raises:
        TypeError: If the value is not a string.
        ValueError: If the string is blank.
    """
    if not isinstance(value, str):
        raise TypeError(f'OpenSpec capability profile {label} must be a string')
    text = value.strip()
    if not text:
        raise ValueError(f'OpenSpec capability profile {label} must not be blank')
    return text


def _string_tuple(value: object, *, label: str) -> Tuple[str, ...]:
    """Normalize one list of strings into ordered unique tuple form.

    Args:
        value (object): Candidate list value.
        label (str): Source label used in diagnostics.

    Returns:
        Tuple[str, ...]: Ordered unique normalized string tuple.

    Raises:
        TypeError: If the value is not a list of strings.
    """
    if not isinstance(value, list):
        raise TypeError(f'OpenSpec capability profile {label} must be a list')
    ordered: List[str] = []
    seen: Set[str] = set()
    for raw_item in value:
        if not isinstance(raw_item, str):
            raise TypeError(f'OpenSpec capability profile {label} items must be strings')
        item = raw_item.strip()
        if not item or item in seen:
            continue
        ordered.append(item)
        seen.add(item)
    return tuple(ordered)


def _facet_mapping(value: object, *, label: str) -> Dict[str, Tuple[str, ...]]:
    """Normalize recommended facet mapping to `axis -> values`.

    Args:
        value (object): Candidate mapping value.
        label (str): Source label used in diagnostics.

    Returns:
        Dict[str, Tuple[str, ...]]: Normalized facet mapping keyed by lowercase axis.

    Raises:
        TypeError: If the value is not a mapping with string keys.
        ValueError: If an axis name is blank.
    """
    if not isinstance(value, dict):
        raise TypeError(f'OpenSpec capability profile {label} must be a TOML table')
    mapping: Dict[str, Tuple[str, ...]] = {}
    for raw_axis, raw_values in value.items():
        if not isinstance(raw_axis, str):
            raise TypeError(f'OpenSpec capability profile {label} keys must be strings')
        axis = raw_axis.strip().lower()
        if not axis:
            raise ValueError(f'OpenSpec capability profile {label} axis names must not be blank')
        mapping[axis] = _string_tuple(raw_values, label=f'{label}.{axis}')
    return mapping


def _validate_local_profile_alignment(
    profiles: Mapping[str, CapabilityProfile],
    *,
    live_capabilities: Optional[Iterable[str]],
    root: Optional[Path],
) -> List[str]:
    """Return profile-to-live-spec alignment issues.

    Args:
        profiles (Mapping[str, CapabilityProfile]): Capability profiles keyed by capability name.
        live_capabilities (Optional[Iterable[str]]): Explicit live capability names to validate.
        root (Optional[Path]): Repository root override used when live capabilities are discovered.

    Returns:
        List[str]: Alignment issues between live specs and sibling profiles.
    """
    if live_capabilities is None:
        resolved_root = (root or repo_root()).resolve()
        live = {child.name for child in live_capability_dirs(resolved_root)}
    else:
        live = {str(item).strip() for item in live_capabilities if str(item).strip()}
    profile_names = set(profiles)
    issues: List[str] = []
    for capability in sorted(live - profile_names):
        issues.append(
            'live capability `{0}` is missing sibling `{1}`'.format(
                capability,
                OPENSPEC_CAPABILITY_PROFILE_FILENAME,
            )
        )
    for capability in sorted(profile_names - live):
        issues.append('capability profile `{0}` has no live spec owner'.format(capability))
    return issues


def _validate_family_catalog(
    family_catalog: Mapping[str, CapabilityFamily],
) -> List[str]:
    """Return capability-family catalog issues.

    Args:
        family_catalog (Mapping[str, CapabilityFamily]): Capability family catalog.

    Returns:
        List[str]: Validation issues for the family catalog.
    """
    if family_catalog:
        return []
    return [
        'tracked capability family catalog is missing: `{0}`'.format(
            OPENSPEC_CAPABILITY_FAMILIES_PATH.as_posix()
        )
    ]


def _validate_family_alignment(
    profiles: Mapping[str, CapabilityProfile],
    *,
    family_catalog: Mapping[str, CapabilityFamily],
) -> List[str]:
    """Return family-reference alignment issues.

    Args:
        profiles (Mapping[str, CapabilityProfile]): Capability profiles keyed by capability name.
        family_catalog (Mapping[str, CapabilityFamily]): Capability family catalog.

    Returns:
        List[str]: Validation issues for profile family references.
    """
    issues: List[str] = []
    declared_families = set(family_catalog)
    used_families = {entry.family for entry in profiles.values()}
    for entry in profiles.values():
        if entry.family not in declared_families:
            issues.append(
                'capability `{0}` uses unknown family `{1}`'.format(
                    entry.capability,
                    entry.family,
                )
            )
    for family in sorted(declared_families - used_families):
        issues.append('capability family `{0}` is declared but unused'.format(family))
    return issues


def _validate_owner_tuple_uniqueness(
    profiles: Mapping[str, CapabilityProfile],
) -> List[str]:
    """Return duplicated owner-tuple issues.

    Args:
        profiles (Mapping[str, CapabilityProfile]): Capability profiles keyed by capability name.

    Returns:
        List[str]: Validation issues for duplicate owner tuples.
    """
    seen: Dict[Tuple[str, str, str], str] = {}
    issues: List[str] = []
    for entry in profiles.values():
        owner_tuple = (
            entry.family,
            entry.owner_object,
            entry.primary_invariant,
        )
        previous = seen.get(owner_tuple)
        if previous is not None and previous != entry.capability:
            issues.append(
                'capabilities `{0}` and `{1}` share owner tuple `{2}`'.format(
                    previous,
                    entry.capability,
                    ' / '.join(owner_tuple),
                )
            )
            continue
        seen[owner_tuple] = entry.capability
    return issues


def _validate_routing_question_uniqueness(
    profiles: Mapping[str, CapabilityProfile],
) -> List[str]:
    """Return duplicate routing-question issues.

    Args:
        profiles (Mapping[str, CapabilityProfile]): Capability profiles keyed by capability name.

    Returns:
        List[str]: Validation issues for duplicate routing questions.
    """
    seen: Dict[str, str] = {}
    issues: List[str] = []
    for entry in profiles.values():
        question = entry.routing_question
        previous = seen.get(question)
        if previous is not None and previous != entry.capability:
            issues.append(
                f'capabilities `{previous}` and `{entry.capability}` share the same routing_question'
            )
            continue
        seen[question] = entry.capability
    return issues


def _validate_aliases(
    profiles: Mapping[str, CapabilityProfile],
) -> List[str]:
    """Return alias collision issues.

    Args:
        profiles (Mapping[str, CapabilityProfile]): Capability profiles keyed by capability name.

    Returns:
        List[str]: Validation issues for alias collisions and self-references.
    """
    issues: List[str] = []
    live_names = set(profiles)
    alias_owner: Dict[str, str] = {}
    for entry in profiles.values():
        for alias in entry.aliases:
            if alias == entry.capability:
                issues.append(f'capability `{entry.capability}` repeats itself in aliases')
                continue
            if alias in live_names:
                issues.append(
                    f'capability `{entry.capability}` declares alias `{alias}` that matches a live capability'
                )
                continue
            previous = alias_owner.get(alias)
            if previous is not None and previous != entry.capability:
                issues.append(
                    f'capabilities `{previous}` and `{entry.capability}` share alias `{alias}`'
                )
                continue
            alias_owner[alias] = entry.capability
    return issues


def _validate_decision_axes(
    profiles: Mapping[str, CapabilityProfile],
    *,
    facet_axes: Mapping[str, Tuple[str, ...]],
) -> List[str]:
    """Return decision-axis validation issues.

    Args:
        profiles (Mapping[str, CapabilityProfile]): Capability profiles keyed by capability name.
        facet_axes (Mapping[str, Tuple[str, ...]]): Allowed dynamic facet axes.

    Returns:
        List[str]: Validation issues for declared decision axes.
    """
    issues: List[str] = []
    allowed_axes = set(facet_axes)
    for entry in profiles.values():
        if not entry.decision_axes:
            issues.append(
                f'capability `{entry.capability}` must declare at least one decision axis'
            )
        for axis in entry.decision_axes:
            if axis not in allowed_axes:
                issues.append(
                    f'capability `{entry.capability}` uses unknown decision axis `{axis}`'
                )
        for axis in entry.recommended_facets:
            if axis not in set(entry.decision_axes):
                issues.append(
                    f'capability `{entry.capability}` recommended facet axis `{axis}` '
                    'is not declared in decision_axes'
                )
    return issues


def _validate_recommended_facets(
    profiles: Mapping[str, CapabilityProfile],
    *,
    facet_axes: Mapping[str, Tuple[str, ...]],
) -> List[str]:
    """Return invalid recommended-facet issues.

    Args:
        profiles (Mapping[str, CapabilityProfile]): Capability profiles keyed by capability name.
        facet_axes (Mapping[str, Tuple[str, ...]]): Allowed dynamic facet axes and values.

    Returns:
        List[str]: Validation issues for recommended facet mappings.
    """
    issues: List[str] = []
    for entry in profiles.values():
        for axis, values in entry.recommended_facets.items():
            allowed = facet_axes.get(axis)
            if allowed is None:
                issues.append(
                    f'capability `{entry.capability}` uses unknown recommended facet axis `{axis}`'
                )
                continue
            allowed_values = set(allowed)
            if not values:
                issues.append(
                    f'capability `{entry.capability}` recommended facet axis `{axis}` has no values'
                )
                continue
            for value in values:
                if value not in allowed_values:
                    issues.append(
                        f'capability `{entry.capability}` uses unknown recommended facet value '
                        f'`{value}` for axis `{axis}`'
                    )
    return issues
