"""OpenSpec capability-family catalog loading."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import Optional
from typing import Tuple

from di_effect_tooling.repo.openspec_spec.sources.capability_profiles.loading.constants import (
    OPENSPEC_CAPABILITY_FAMILIES_PATH,
)
from di_effect_tooling.repo.openspec_spec.sources.capability_profiles.loading.model import (
    CapabilityFamily,
)
from di_effect_tooling.repo.openspec_spec.sources.capability_profiles.loading.normalization import (
    required_string,
)
from di_effect_tooling.repo.openspec_spec.sources.capability_profiles.loading.payload import (
    load_family_catalog_payload,
)
from di_effect_tooling.repo.openspec_spec.sources.capability_profiles.loading.profiles import (
    load_openspec_capability_profiles,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.runtime.shape import mapping_or_empty

# ============================================================================
# Public API
# ============================================================================


def load_capability_family_catalog(
    root: Optional[Path] = None,
) -> Dict[str, CapabilityFamily]:
    """Return tracked capability family metadata keyed by family name."""
    resolved_root = (root or repo_root()).resolve()
    catalog_path = resolved_root / OPENSPEC_CAPABILITY_FAMILIES_PATH
    if not catalog_path.is_file():
        return {}
    payload = load_family_catalog_payload(catalog_path)
    families_payload = payload.get('families', {})
    if not isinstance(families_payload, dict):
        msg = f'{OPENSPEC_CAPABILITY_FAMILIES_PATH.as_posix()}: capability family catalog must define a [families] table'
        raise TypeError(msg)
    catalog: Dict[str, CapabilityFamily] = {}
    for raw_family, raw_body in families_payload.items():
        if not isinstance(raw_family, str):
            raise TypeError('OpenSpec capability family names must be strings')
        family = raw_family.strip()
        if not family:
            raise ValueError('OpenSpec capability family names must not be blank')
        if not isinstance(raw_body, dict):
            msg = f'OpenSpec capability family `{family}` must decode to a TOML table'
            raise TypeError(msg)
        body = mapping_or_empty(raw_body)
        catalog[family] = CapabilityFamily(
            family=family,
            description=required_string(
                body.get('description'),
                label=f'family `{family}` description',
            ),
            catalog_path=OPENSPEC_CAPABILITY_FAMILIES_PATH.as_posix(),
        )
    return catalog


def load_capability_families(root: Optional[Path] = None) -> Tuple[str, ...]:
    """Return the declared capability family names in sorted order."""
    catalog = load_capability_family_catalog(root)
    if catalog:
        return tuple(sorted(catalog))
    families = {entry.family for entry in load_openspec_capability_profiles(root).values()}
    return tuple(sorted(families))
