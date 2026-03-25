"""OpenSpec taxonomy parsing helpers.

Responsibility: Parse live capability boundary docs and sub-capability registries.
Usage: Import from repo-local OpenSpec validation or authoring helpers.
Boundary: Local file reads only when callers provide a repo root.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from typing import Dict
from typing import List
from typing import Tuple

from di_effect_stdlib.io.text import read_text

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'BOUNDARY_REQUIRED_SECTIONS',
    'extract_subcapability_registry',
    'live_capability_dirs',
    'missing_boundary_sections',
    'read_live_capability_taxonomy',
]

# ============================================================================
# Types and Constants
# ============================================================================

BOUNDARY_REQUIRED_SECTIONS = (
    'Role',
    'Primary Invariant',
    'Routing Question',
    'Sub-capability Registry',
    'Excludes',
    'Promotion Guidance',
    'Merge Guidance',
)
_BOUNDARY_SECTION_RE = re.compile(r'(?m)^##\s+(?P<title>.+?)\s*$')
_SUBCAPABILITY_SECTION_RE = re.compile(
    r'(?ms)^##\s+Sub-capability Registry\s*$'
    r'(?P<body>.*?)(?=^##\s+|\Z)'
)
_SUBCAPABILITY_ROW_RE = re.compile(r'(?m)^\|\s*`?(?P<name>[a-z0-9][a-z0-9-]*)`?\s*\|')

# ============================================================================
# Public API
# ============================================================================


def missing_boundary_sections(text: str) -> List[str]:
    """Return missing required sections for one capability boundary doc.

    Args:
        text (str): Boundary doc markdown content.

    Returns:
        List[str]: Required section names that are not present.
    """
    headings = {match.group('title').strip() for match in _BOUNDARY_SECTION_RE.finditer(text)}
    return [section for section in BOUNDARY_REQUIRED_SECTIONS if section not in headings]


def extract_subcapability_registry(text: str) -> Tuple[str, ...]:
    """Return ordered unique sub-capability names from one boundary doc.

    Args:
        text (str): Boundary doc markdown content.

    Returns:
        Tuple[str, ...]: Ordered unique sub-capability names.
    """
    match = _SUBCAPABILITY_SECTION_RE.search(text)
    if match is None:
        return ()
    ordered: List[str] = []
    seen = set()
    for row in _SUBCAPABILITY_ROW_RE.finditer(match.group('body')):
        name = row.group('name').strip()
        if name in seen:
            continue
        seen.add(name)
        ordered.append(name)
    return tuple(ordered)


def live_capability_dirs(root: Path) -> Tuple[Path, ...]:
    """Return live capability directories that publish a normative spec.

    Args:
        root (Path): Repository root.

    Returns:
        Tuple[Path, ...]: Live capability directories under ``openspec/specs``.
    """
    specs_root = root / 'openspec' / 'specs'
    if not specs_root.is_dir():
        return ()
    directories: List[Path] = []
    for child in sorted(specs_root.iterdir()):
        if not child.is_dir():
            continue
        if (child / 'spec.md').is_file():
            directories.append(child)
    return tuple(directories)


def read_live_capability_taxonomy(root: Path) -> Dict[str, Tuple[str, ...]]:
    """Read live capability to sub-capability registry mapping from boundary docs.

    Args:
        root (Path): Repository root.

    Returns:
        Dict[str, Tuple[str, ...]]: Mapping of capability name to registered
            sub-capabilities.
    """
    taxonomy: Dict[str, Tuple[str, ...]] = {}
    for capability_dir in live_capability_dirs(root):
        design_path = capability_dir / 'design.md'
        if not design_path.is_file():
            continue
        text = read_text(design_path, encoding='utf-8-sig', errors='replace')
        taxonomy[capability_dir.name] = extract_subcapability_registry(text)
    return taxonomy
