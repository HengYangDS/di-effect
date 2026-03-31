"""Doc redirect mapping policy helpers.

Responsibility: Load control-plane redirect mapping source registration from TOML.
Usage: Import constants in checks that validate compatibility mapping surfaces.
Boundary: Parse policy only; enforcement belongs to calling checks.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Mapping
from typing import NamedTuple
from typing import Tuple
from typing import cast

from di_effect_tooling.repo.policy_loader import load_toml_policy_strict
from di_effect_tooling.repo.policy_loader import normalize_rel_path

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'DOC_REDIRECT_MAPPING_POLICY_DEFAULT_PATH',
    'DOC_REDIRECT_MAPPING_POLICY_ENV',
    'DOC_REDIRECT_MAPPING_POLICY_PATH',
    'DOC_REDIRECT_MAPPING_REDIRECTS_PATH',
    'DOC_REDIRECT_MAPPING_SOURCES',
    'DocRedirectMappingSource',
]

# ============================================================================
# Types and Constants
# ============================================================================

DOC_REDIRECT_MAPPING_POLICY_ENV = 'DI_EFFECT_DOC_REDIRECT_MAPPING_POLICY_PATH'
DOC_REDIRECT_MAPPING_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/doc_redirect_mapping.toml')
DOC_REDIRECT_MAPPING_POLICY_PATH = DOC_REDIRECT_MAPPING_POLICY_DEFAULT_PATH.as_posix()


class DocRedirectMappingSource(NamedTuple):
    """One explicit compatibility mapping surface to validate against redirect SSOT.

    Attributes:
        label (str): Human-readable source label used in diagnostics.
        module (str): Import path that exports the redirect mapping attribute.
        attribute (str): Attribute name containing the redirect mapping payload.
        file_path (str): Repo-relative source file path for the mapping surface.
    """

    label: str
    module: str
    attribute: str
    file_path: str


# ============================================================================
# Private Helpers
# ============================================================================


def _as_rel_path(raw: object, *, label: str) -> str:
    if not isinstance(raw, str):
        raise TypeError(f'Expected {label} str, got {type(raw).__name__}')
    token = normalize_rel_path(raw)
    if not token:
        raise ValueError(f'{label} must be non-empty')
    return token


def _as_string(raw: object, *, label: str) -> str:
    if not isinstance(raw, str):
        raise TypeError(f'Expected {label} str, got {type(raw).__name__}')
    token = raw.strip()
    if not token:
        raise ValueError(f'{label} must be non-empty')
    return token


def _as_source_tuple(raw: object) -> Tuple[DocRedirectMappingSource, ...]:
    if not isinstance(raw, list):
        raise TypeError(f'Expected mapping_sources list, got {type(raw).__name__}')
    entries = []
    seen = set()
    for raw_item in raw:
        if not isinstance(raw_item, dict):
            raise TypeError('Expected mapping_sources list[table]')
        item = cast(Mapping[str, object], raw_item)
        label = _as_string(item.get('label'), label='mapping_sources.label')
        if label in seen:
            raise ValueError(f'Duplicate mapping_sources.label: {label}')
        seen.add(label)
        entries.append(
            DocRedirectMappingSource(
                label=label,
                module=_as_string(item.get('module'), label=f'{label}.module'),
                attribute=_as_string(item.get('attribute'), label=f'{label}.attribute'),
                file_path=_as_rel_path(item.get('file_path'), label=f'{label}.file_path'),
            )
        )
    return tuple(entries)


def _apply_payload(payload: dict) -> None:
    global DOC_REDIRECT_MAPPING_REDIRECTS_PATH  # noqa: PLW0603
    global DOC_REDIRECT_MAPPING_SOURCES  # noqa: PLW0603

    redirects = payload['redirects']
    DOC_REDIRECT_MAPPING_REDIRECTS_PATH = _as_rel_path(
        redirects.get('path'),
        label='redirects.path',
    )
    DOC_REDIRECT_MAPPING_SOURCES = _as_source_tuple(payload.get('mapping_sources', []))


# ============================================================================
# Module State
# ============================================================================

DOC_REDIRECT_MAPPING_REDIRECTS_PATH = ''  # type: str
DOC_REDIRECT_MAPPING_SOURCES = ()  # type: Tuple[DocRedirectMappingSource, ...]

_POLICY_PAYLOAD = load_toml_policy_strict(
    env_key=DOC_REDIRECT_MAPPING_POLICY_ENV,
    default_rel=DOC_REDIRECT_MAPPING_POLICY_DEFAULT_PATH,
)
if True:
    _apply_payload(_POLICY_PAYLOAD)
