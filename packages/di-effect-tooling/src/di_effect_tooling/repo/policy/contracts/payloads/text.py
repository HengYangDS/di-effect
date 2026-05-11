"""Text payload materialization helpers for policy contracts.

Responsibility: load declared text payload specs and preserve stable missing/read diagnostics.
Usage: import from contract plans that validate source-backed text surfaces.
Boundary: text file reads and payload projection only; semantic validation lives in suites.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import List
from typing import Sequence
from typing import Tuple

from di_effect_compat.runtime.attrs import frozen
from di_effect_stdlib.io.text import read_text

# ============================================================================
# Public API
# ============================================================================


@frozen
class TextPayloadSpec:
    """One declared text payload source set."""

    key: str
    required_paths: Sequence[Path]
    optional_paths: Sequence[Path]
    missing_label: str


@frozen
class LoadedTextPayload:
    """One loaded text payload with its declaration metadata."""

    key: str
    required_paths: Sequence[Path]
    optional_paths: Sequence[Path]
    contents: Tuple[str, ...]


def load_text_payload(root: Path, spec: TextPayloadSpec) -> Tuple[LoadedTextPayload, List[str]]:
    """Load one declared text payload and return ``(payload, issues)``."""
    contents: List[str] = []
    issues: List[str] = []
    for source_path in spec.required_paths:
        resolved = _resolve_source_path(root, source_path)
        if not resolved.is_file():
            issues.append(
                f'missing {spec.missing_label}: {_display_source_path(root, source_path)}'
            )
            continue
        content, content_issues = _read_text_source(root, source_path, spec.missing_label)
        contents.extend(content)
        issues.extend(content_issues)
    for source_path in spec.optional_paths:
        resolved = _resolve_source_path(root, source_path)
        if not resolved.is_file():
            continue
        content, content_issues = _read_text_source(root, source_path, spec.missing_label)
        contents.extend(content)
        issues.extend(content_issues)
    return _loaded_payload(spec, tuple(contents)), issues


def load_text_payloads(
    root: Path,
    specs: Sequence[TextPayloadSpec],
) -> Tuple[Tuple[LoadedTextPayload, ...], List[str]]:
    """Load declared text payloads in spec order with accumulated issues."""
    loaded: List[LoadedTextPayload] = []
    issues: List[str] = []
    for spec in specs:
        payload, payload_issues = load_text_payload(root, spec)
        loaded.append(payload)
        issues.extend(payload_issues)
    return tuple(loaded), issues


def loaded_text_payload_mapping(
    loaded: Sequence[LoadedTextPayload],
) -> Dict[str, Tuple[str, ...]]:
    """Return successfully loaded text payloads keyed by payload spec key."""
    payloads: Dict[str, Tuple[str, ...]] = {}
    for item in loaded:
        if not item.contents:
            continue
        payloads[item.key] = item.contents
    return payloads


# ============================================================================
# Private Helpers
# ============================================================================


def _loaded_payload(spec: TextPayloadSpec, contents: Tuple[str, ...]) -> LoadedTextPayload:
    return LoadedTextPayload(
        key=spec.key,
        required_paths=spec.required_paths,
        optional_paths=spec.optional_paths,
        contents=contents,
    )


def _read_text_source(
    root: Path, source_path: Path, label: str
) -> Tuple[Tuple[str, ...], List[str]]:
    resolved = _resolve_source_path(root, source_path)
    try:
        return (read_text(resolved, encoding='utf-8'),), []
    except OSError as exc:
        return (), [f'failed to read {label}: {_display_source_path(root, source_path)}: {exc}']


def _resolve_source_path(root: Path, source_path: Path) -> Path:
    if source_path.is_absolute():
        return source_path
    return root / source_path


def _display_source_path(root: Path, source_path: Path) -> str:
    resolved = _resolve_source_path(root, source_path)
    try:
        return resolved.relative_to(root).as_posix()
    except ValueError:
        return resolved.as_posix()
