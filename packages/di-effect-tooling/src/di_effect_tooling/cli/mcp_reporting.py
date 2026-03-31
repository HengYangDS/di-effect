"""Shared reporting helpers for the MCP CLI.

Responsibility: Provide small report-building helpers used by MCP CLI entrypoints.
Usage: Import from di_effect_tooling.mcp.cli when assembling human-facing report sections.
Boundary: Formats strings and section payloads only; no filesystem mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional

from di_effect_tooling.cli.presentation import section_payload

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'mcp_clients_report_sections',
    'mcp_format_doctor_check',
    'mcp_join_human_list',
    'mcp_status_label',
    'repo_local_ai_config_path',
]

# ============================================================================
# Public API
# ============================================================================


def mcp_status_label(ok: bool) -> str:
    """Return a stable human-facing status label.

    Args:
        ok (bool): Status flag.

    Returns:
        str: Human-facing status label.
    """
    return 'ok' if ok else 'failed'


def mcp_join_human_list(values: Iterable[str]) -> str:
    """Join display values for human-facing MCP reports.

    Args:
        values (Iterable[str]): Raw display values to normalize and join.

    Returns:
        str: Comma-separated values, or ``(none)`` when no non-empty items remain.
    """
    items = [str(value).strip() for value in values if str(value).strip()]
    return ', '.join(items) if items else '(none)'


def mcp_format_doctor_check(entry: Dict[str, object]) -> str:
    """Render one MCP doctor check as a readable bullet item.

    Args:
        entry (Dict[str, object]): MCP doctor check payload.

    Returns:
        str: Human-facing bullet line that summarizes the check outcome.
    """
    name = str(entry.get('name') or '-').replace('_', ' ')
    status = 'ok' if bool(entry.get('ok')) else 'fail'
    requirement = 'required' if bool(entry.get('required')) else 'optional'
    detail = str(entry.get('detail') or '-')
    return '{0}: {1} ({2}) - {3}'.format(name, status, requirement, detail)


def repo_local_ai_config_path(root: Path) -> str:
    """Return the repo-local AI MCP config path for one checkout root.

    Args:
        root (Path): Active checkout root.

    Returns:
        str: Absolute repo-local AI MCP config path.
    """
    return str((root / '.ai' / 'mcp' / 'mcp.json').resolve())


def mcp_clients_report_sections(
    clients: Iterable[Dict[str, str]],
    *,
    repo_local_ai_config: Optional[str] = None,
) -> List[Dict[str, object]]:
    """Build structured MCP clients report sections.

    Args:
        clients (Iterable[Dict[str, str]]): Resolved MCP client descriptors.
        repo_local_ai_config (Optional[str]): Optional repo-local AI config path.

    Returns:
        List[Dict[str, object]]: Structured section payloads.
    """
    rows = [(str(client['label']), str(client['config_path'])) for client in clients]
    if repo_local_ai_config:
        rows.append(('Repo-local AI', str(repo_local_ai_config)))
    if rows:
        return [section_payload('Clients', rows=rows)]
    return [section_payload('Clients', body=['No clients resolved.'])]
