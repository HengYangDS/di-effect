"""Runbook registry CLI inventory helpers.

Responsibility: Resolve and parse the tracked runbook CLI inventory block.
Usage: Shared by runbook search, quality inventory coverage, and sync workflows.
Boundary: Read curated runbook inventory content only; does not render or mutate docs.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import List

from di_effect_stdlib.io.text import read_text

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'RUNBOOK_CLI_INVENTORY_END_MARKER',
    'RUNBOOK_CLI_INVENTORY_START_MARKER',
    'RUNBOOK_REGISTRY_CANDIDATES',
    'load_runbook_cli_inventory',
    'resolve_runbook_registry',
]

# ============================================================================
# Types and Constants
# ============================================================================

RUNBOOK_CLI_INVENTORY_START_MARKER = '<!-- CLI-INVENTORY:START -->'
RUNBOOK_CLI_INVENTORY_END_MARKER = '<!-- CLI-INVENTORY:END -->'
RUNBOOK_REGISTRY_CANDIDATES = (
    Path('packages/di-effect-tooling/docs/runbook-registry.md'),
    Path('docs/guides/reference/runbook-registry.md'),
    Path('docs/ssot/guides/reference/runbook-registry.md'),
)
_MIN_RUNBOOK_COLUMNS = 3

# ============================================================================
# Public API
# ============================================================================


def resolve_runbook_registry(root: Path) -> Path:
    """Resolve the current runbook registry path with backward-compatible fallbacks.

    Args:
        root (Path): Repository root.

    Returns:
        Path: Resolved runbook registry path.
    """
    for candidate in RUNBOOK_REGISTRY_CANDIDATES:
        path = root / candidate
        if path.exists():
            return path
    return root / RUNBOOK_REGISTRY_CANDIDATES[0]


def load_runbook_cli_inventory(runbook: Path) -> List[Dict[str, str]]:
    """Parse the runbook registry CLI inventory block into rows.

    Args:
        runbook (Path): Runbook registry markdown path.

    Returns:
        List[Dict[str, str]]: Parsed command rows from the curated CLI inventory block.
    """
    if not runbook.exists():
        return []
    text = read_text(runbook, encoding='utf-8')
    if RUNBOOK_CLI_INVENTORY_START_MARKER not in text:
        return []
    if RUNBOOK_CLI_INVENTORY_END_MARKER not in text:
        return []
    block = text.split(RUNBOOK_CLI_INVENTORY_START_MARKER, 1)[1]
    block = block.split(RUNBOOK_CLI_INVENTORY_END_MARKER, 1)[0]
    lines = [line.strip() for line in block.splitlines() if line.strip().startswith('|')]
    rows: List[Dict[str, str]] = []
    for line in lines[2:]:
        parts = [part.strip() for part in line.strip('|').split('|')]
        if len(parts) < _MIN_RUNBOOK_COLUMNS:
            continue
        rows.append({'command': parts[0], 'purpose': parts[1], 'source': parts[2]})
    return rows
