"""Doc redirect mapping policy helpers.

Responsibility: Load control-plane redirect mapping source registration from TOML.
Usage: Import constants in checks that validate compatibility mapping surfaces.
Boundary: Parse policy only; enforcement belongs to calling checks.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import TYPE_CHECKING
from typing import Mapping
from typing import Tuple
from typing import cast

from di_effect_compat.runtime.attrs import frozen
from di_effect_tooling.repo.runtime.policy.bind.scalars import bind_path_fields
from di_effect_tooling.repo.runtime.policy.loading import bind_lazy_toml_policy_attributes
from di_effect_tooling.repo.runtime.policy.require_scalar import require_string

# ============================================================================
# Types and Constants
# ============================================================================

DOC_REDIRECT_MAPPING_POLICY_ENV = 'DI_EFFECT_DOC_REDIRECT_MAPPING_POLICY_PATH'
DOC_REDIRECT_MAPPING_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/doc_redirect_mapping.toml')
DOC_REDIRECT_MAPPING_POLICY_PATH = DOC_REDIRECT_MAPPING_POLICY_DEFAULT_PATH.as_posix()
_REDIRECT_PATH_BINDINGS = (('DOC_REDIRECT_MAPPING_REDIRECTS_PATH', 'path'),)

_LAZY_POLICY_ATTRIBUTE_NAMES = (
    'DOC_REDIRECT_MAPPING_REDIRECTS_PATH',
    'DOC_REDIRECT_MAPPING_SOURCES',
)

# ============================================================================
# Public API
# ============================================================================


@frozen
class DocRedirectMappingSource:
    """One explicit compatibility mapping surface to validate against redirect SSOT."""

    label: str
    module: str
    attribute: str
    file_path: str


if TYPE_CHECKING:
    DOC_REDIRECT_MAPPING_REDIRECTS_PATH: str
    DOC_REDIRECT_MAPPING_SOURCES: Tuple[DocRedirectMappingSource, ...]

# ============================================================================
# Private Helpers
# ============================================================================


def _as_source_tuple(raw: object) -> Tuple[DocRedirectMappingSource, ...]:
    if not isinstance(raw, list):
        raise TypeError(f'Expected mapping_sources list, got {type(raw).__name__}')
    entries = []
    seen = set()
    for raw_item in raw:
        if not isinstance(raw_item, dict):
            raise TypeError('Expected mapping_sources list[table]')
        item = cast(Mapping[str, object], raw_item)
        label = require_string(item.get('label'), field='mapping_sources.label')
        if label in seen:
            raise ValueError(f'Duplicate mapping_sources.label: {label}')
        seen.add(label)
        entries.append(
            DocRedirectMappingSource(
                label=label,
                module=require_string(item.get('module'), field=f'{label}.module'),
                attribute=require_string(item.get('attribute'), field=f'{label}.attribute'),
                file_path=require_string(
                    item.get('file_path'),
                    field=f'{label}.file_path',
                    normalize_path=True,
                ),
            )
        )
    return tuple(entries)


def _apply_payload(namespace: dict, payload: dict) -> None:
    module_globals = namespace
    redirects = payload['redirects']
    bind_path_fields(
        module_globals,
        redirects,
        section='redirects',
        bindings=_REDIRECT_PATH_BINDINGS,
    )
    module_globals['DOC_REDIRECT_MAPPING_SOURCES'] = _as_source_tuple(
        payload.get('mapping_sources', [])
    )


# ============================================================================
# Module State
# ============================================================================

_BOUND_POLICY_VALUES = bind_lazy_toml_policy_attributes(
    globals(),
    names=_LAZY_POLICY_ATTRIBUTE_NAMES,
    env_key=DOC_REDIRECT_MAPPING_POLICY_ENV,
    default_rel=DOC_REDIRECT_MAPPING_POLICY_DEFAULT_PATH,
    apply_payload=_apply_payload,
)
