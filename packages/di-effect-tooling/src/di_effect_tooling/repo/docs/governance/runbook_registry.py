"""Runbook registry CLI inventory helpers.

Responsibility: Resolve and parse the tracked runbook CLI inventory block.
Usage: Shared by runbook search, quality inventory coverage, and sync workflows.
Boundary: Read curated runbook inventory content only; does not render or mutate docs.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from typing import Dict
from typing import List

from di_effect_stdlib.io.text import read_text

# ============================================================================
# Types and Constants
# ============================================================================

RUNBOOK_CLI_INVENTORY_START_MARKER = '<!-- CLI-INVENTORY:START -->'
RUNBOOK_CLI_INVENTORY_END_MARKER = '<!-- CLI-INVENTORY:END -->'
RUNBOOK_REGISTRY_PATH = Path('docs/guides/reference/runbook-registry.md')
_MIN_RUNBOOK_COLUMNS = 3
_RUNBOOK_COLUMNS_WITH_EXAMPLE = 4
_SPLIT_RUNBOOK_ROW_RE = re.compile(r'(?<!\\)\|')

# ============================================================================
# Public API
# ============================================================================


def resolve_runbook_registry(root: Path) -> Path:
    """Resolve the tracked runbook registry path."""
    return root / RUNBOOK_REGISTRY_PATH


def load_runbook_cli_inventory(runbook: Path) -> List[Dict[str, str]]:
    """Parse the runbook registry CLI inventory block into rows."""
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
        parts = _split_runbook_row(line)
        if len(parts) < _MIN_RUNBOOK_COLUMNS:
            continue
        command = parts[0]
        purpose = parts[1]
        if len(parts) >= _RUNBOOK_COLUMNS_WITH_EXAMPLE:
            example = parts[2] or command
            source = '|'.join(parts[3:]).strip()
        else:
            example = command
            source = parts[2]
        rows.append(
            {
                'command': command,
                'purpose': purpose,
                'example': example,
                'source': source,
            }
        )
    return rows


# ============================================================================
# Private Helpers
# ============================================================================


def _split_runbook_row(line: str) -> List[str]:
    parts = _SPLIT_RUNBOOK_ROW_RE.split(line.strip().strip('|'))
    return [part.strip().replace('\\|', '|') for part in parts]
