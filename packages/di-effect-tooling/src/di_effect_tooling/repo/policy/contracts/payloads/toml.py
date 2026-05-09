"""TOML payload materialization helpers for policy contracts.

Responsibility: load declared TOML payload specs and preserve stable parse/missing diagnostics.
Usage: import from policy checks that validate multiple tracked TOML surfaces.
Boundary: TOML file reads and shape projection only; semantic validation lives in validation suites.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import List
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_compat.runtime.attrs import frozen
from di_effect_stdlib.config.loaders.formats.toml import load_toml_mapping

# ============================================================================
# Public API
# ============================================================================


@frozen
class TomlPayloadSpec:
    """One declared TOML payload source."""

    key: str
    rel_path: Path
    missing_label: str
    parse_label: str


@frozen
class LoadedTomlPayload:
    """One loaded TOML payload with its declaration metadata."""

    key: str
    rel_path: Path
    payload: Optional[Dict[str, object]]


def load_toml_payload(root: Path, spec: TomlPayloadSpec) -> Tuple[LoadedTomlPayload, List[str]]:
    """Load one declared TOML payload and return ``(payload, issues)``."""
    path = root / spec.rel_path
    if not path.is_file():
        return _loaded_payload(spec, None), [f'missing {spec.missing_label}: {path.as_posix()}']
    try:
        payload = load_toml_mapping(path, encoding='utf-8')
    except TypeError:
        return _loaded_payload(spec, None), [f'{spec.parse_label} must be a TOML object']
    except (OSError, ValueError) as exc:
        return _loaded_payload(spec, None), [f'failed to parse {spec.parse_label}: {exc}']
    return _loaded_payload(spec, payload), []


def load_toml_payloads(
    root: Path,
    specs: Sequence[TomlPayloadSpec],
) -> Tuple[Tuple[LoadedTomlPayload, ...], List[str]]:
    """Load declared TOML payloads in spec order with accumulated issues."""
    loaded: List[LoadedTomlPayload] = []
    issues: List[str] = []
    for spec in specs:
        payload, payload_issues = load_toml_payload(root, spec)
        loaded.append(payload)
        issues.extend(payload_issues)
    return tuple(loaded), issues


def loaded_payload_mapping(
    loaded: Sequence[LoadedTomlPayload],
) -> Mapping[str, Dict[str, object]]:
    """Return successfully loaded payloads keyed by payload spec key."""
    payloads: Dict[str, Dict[str, object]] = {}
    for item in loaded:
        if item.payload is None:
            continue
        payloads[item.key] = item.payload
    return payloads


# ============================================================================
# Private Helpers
# ============================================================================


def _loaded_payload(
    spec: TomlPayloadSpec,
    payload: Optional[Dict[str, object]],
) -> LoadedTomlPayload:
    return LoadedTomlPayload(
        key=spec.key,
        rel_path=spec.rel_path,
        payload=payload,
    )
