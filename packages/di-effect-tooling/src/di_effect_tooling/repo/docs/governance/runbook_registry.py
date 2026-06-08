"""Runbook registry CLI inventory helpers.

Responsibility:
    Resolve and parse the tracked runbook CLI inventory block.
Usage:
    Shared by runbook search, quality inventory coverage, and sync workflows.
Boundary:
    Read curated runbook inventory content only; does not render or mutate docs.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path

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


def load_runbook_cli_inventory(runbook: Path) -> list[dict[str, str]]:
    """Parse the runbook registry CLI inventory block into rows."""
    if not runbook.exists():
        return []
    text = read_text(runbook, encoding='utf-8')
    block = _runbook_cli_inventory_block(text)
    if block is None:
        return []
    lines = [line.strip() for line in block.splitlines() if line.strip().startswith('|')]
    rows: list[dict[str, str]] = []
    for line in lines:
        parts = _split_runbook_row(line)
        if _is_runbook_header_row(parts) or _is_runbook_separator_row(parts):
            continue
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


def _runbook_cli_inventory_block(text: str) -> str | None:
    has_start = RUNBOOK_CLI_INVENTORY_START_MARKER in text
    has_end = RUNBOOK_CLI_INVENTORY_END_MARKER in text
    if has_start != has_end:
        return None
    if not has_start:
        return text
    block = text.split(RUNBOOK_CLI_INVENTORY_START_MARKER, 1)[1]
    return block.split(RUNBOOK_CLI_INVENTORY_END_MARKER, 1)[0]


def _split_runbook_row(line: str) -> list[str]:
    parts = _SPLIT_RUNBOOK_ROW_RE.split(line.strip().strip('|'))
    return [part.strip().replace('\\|', '|') for part in parts]


def _is_runbook_header_row(parts: list[str]) -> bool:
    normalized = [_normalize_runbook_cell(part) for part in parts]
    return (
        len(normalized) >= _MIN_RUNBOOK_COLUMNS
        and normalized[0] == 'command'
        and normalized[1] == 'purpose'
        and normalized[-1] == 'source'
    )


def _is_runbook_separator_row(parts: list[str]) -> bool:
    return bool(parts) and all(set(part) <= {'-', ':'} for part in parts)


def _normalize_runbook_cell(value: str) -> str:
    return value.strip().strip('`').lower()
