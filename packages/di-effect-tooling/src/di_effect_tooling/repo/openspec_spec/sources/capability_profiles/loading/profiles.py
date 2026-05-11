"""OpenSpec capability-profile loading."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import Optional

from di_effect_tooling.repo.openspec_spec.sources.capability_profiles.loading.discovery import (
    capability_profile_path,
)
from di_effect_tooling.repo.openspec_spec.sources.capability_profiles.loading.discovery import (
    live_capability_dirs,
)
from di_effect_tooling.repo.openspec_spec.sources.capability_profiles.loading.model import (
    CapabilityProfile,
)
from di_effect_tooling.repo.openspec_spec.sources.capability_profiles.loading.normalization import (
    facet_mapping,
)
from di_effect_tooling.repo.openspec_spec.sources.capability_profiles.loading.normalization import (
    required_string,
)
from di_effect_tooling.repo.openspec_spec.sources.capability_profiles.loading.normalization import (
    string_tuple,
)
from di_effect_tooling.repo.openspec_spec.sources.capability_profiles.loading.payload import (
    load_profile_payload,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Public API
# ============================================================================


def load_openspec_capability_profiles(
    root: Optional[Path] = None,
) -> Dict[str, CapabilityProfile]:
    """Return capability-local profiles keyed by live capability name."""
    resolved_root = (root or repo_root()).resolve()
    profiles: Dict[str, CapabilityProfile] = {}
    for capability_dir in live_capability_dirs(resolved_root):
        capability = capability_dir.name
        profile_path = capability_profile_path(capability_dir)
        if not profile_path.is_file():
            continue
        payload = load_profile_payload(profile_path)
        profiles[capability] = CapabilityProfile(
            capability=capability,
            family=required_string(
                payload.get('family'),
                label=f'capability `{capability}` family',
            ),
            owner_object=required_string(
                payload.get('owner_object'),
                label=f'capability `{capability}` owner_object',
            ),
            primary_invariant=required_string(
                payload.get('primary_invariant'),
                label=f'capability `{capability}` primary_invariant',
            ),
            routing_question=required_string(
                payload.get('routing_question'),
                label=f'capability `{capability}` routing_question',
            ),
            decision_axes=string_tuple(
                payload.get('decision_axes', []),
                label=f'capability `{capability}` decision_axes',
            ),
            recommended_facets=facet_mapping(
                payload.get('recommended_facets', {}),
                label=f'capability `{capability}` recommended_facets',
            ),
            profile_path=profile_path.relative_to(resolved_root).as_posix(),
        )
    return profiles
