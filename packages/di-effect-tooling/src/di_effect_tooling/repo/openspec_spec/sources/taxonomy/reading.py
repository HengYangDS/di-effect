"""OpenSpec taxonomy reading owner.

Responsibility: read live capability catalog data and derive overview rows from tracked profile
metadata.
Usage: import from taxonomy rendering, routing snapshot loading, capability-profile CLI checks,
and owner-focused tests.
Boundary: taxonomy source reading and owner-local overview row declarations only; markdown
rendering stays in sibling owner modules.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_foundation.runtime.attrs import field
from di_effect_foundation.runtime.attrs import frozen
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.repo.openspec_spec.sources.capability_profiles.loading.discovery import (
    live_capability_dirs,
)
from di_effect_tooling.repo.openspec_spec.sources.capability_profiles.loading.families import (
    load_capability_family_catalog,
)
from di_effect_tooling.repo.openspec_spec.sources.capability_profiles.loading.model import (
    CapabilityFamily,
)
from di_effect_tooling.repo.openspec_spec.sources.capability_profiles.loading.model import (
    CapabilityProfile,
)
from di_effect_tooling.repo.openspec_spec.sources.capability_profiles.loading.profiles import (
    load_openspec_capability_profiles,
)
from di_effect_tooling.repo.openspec_spec.sources.capability_profiles.validation import (
    validate_capability_profiles,
)
from di_effect_tooling.repo.openspec_spec.validation.checks import extract_purpose_section_text

# ============================================================================
# Public API
# ============================================================================


@frozen
class CapabilityOverview:
    """Derived overview row for one live capability."""

    capability: str
    purpose: str
    family: str | None = None
    family_description: str | None = None
    owner_object: str | None = None
    primary_invariant: str | None = None
    routing_question: str | None = None
    decision_axes: tuple[str, ...] = ()
    recommended_facets: dict[str, tuple[str, ...]] = field(factory=dict)
    profile_path: str | None = None


def extract_capability_purpose(text: str) -> str:
    """Return normalized purpose text from one live capability spec."""
    return extract_purpose_section_text(text)


def read_live_capability_catalog(root: Path) -> dict[str, str]:
    """Read live capability to purpose mapping from current-truth specs."""
    catalog: dict[str, str] = {}
    for capability_dir in live_capability_dirs(root):
        spec_path = capability_dir / 'spec.md'
        text = read_text(spec_path, encoding='utf-8')
        purpose = extract_capability_purpose(text)
        if not purpose:
            rel_path = spec_path.relative_to(root).as_posix()
            message = f'{rel_path}: missing required ## Purpose section text.'
            raise ValueError(message)
        catalog[capability_dir.name] = purpose
    return catalog


def read_live_capability_overview(
    root: Path,
    *,
    require_profile_alignment: bool = True,
) -> tuple[CapabilityOverview, ...]:
    """Return derived live capability overview rows from specs and local profiles."""
    catalog = read_live_capability_catalog(root)
    profiles = load_openspec_capability_profiles(root)
    family_catalog = load_capability_family_catalog(root)
    if require_profile_alignment:
        issues = validate_capability_profiles(
            profiles,
            family_catalog=family_catalog,
            live_capabilities=catalog,
            root=root,
        )
        if issues:
            message = '; '.join(sorted(issues))
            raise ValueError(message)
    rows: list[CapabilityOverview] = []
    for capability, purpose in catalog.items():
        profile = profiles.get(capability)
        family_name = None if profile is None else str(profile.family).strip() or None
        family = None if family_name is None else family_catalog.get(family_name)
        rows.append(
            _build_capability_overview(
                capability=capability,
                purpose=purpose,
                family=family,
                profile=profile,
            )
        )
    return tuple(rows)


# ============================================================================
# Private Helpers
# ============================================================================


def _build_capability_overview(
    *,
    capability: str,
    purpose: str,
    family: CapabilityFamily | None,
    profile: CapabilityProfile | None,
) -> CapabilityOverview:
    if profile is None:
        return CapabilityOverview(
            capability=capability,
            purpose=purpose,
            recommended_facets={},
        )
    return CapabilityOverview(
        capability=capability,
        purpose=purpose,
        family=profile.family,
        family_description=None if family is None else family.description,
        owner_object=profile.owner_object,
        primary_invariant=profile.primary_invariant,
        routing_question=profile.routing_question,
        decision_axes=profile.decision_axes,
        recommended_facets=dict(profile.recommended_facets),
        profile_path=profile.profile_path,
    )
