"""Shared reporting helpers for the MCP CLI.

Responsibility: Provide small report-building helpers used by MCP CLI entrypoints.
Usage: Import from MCP CLI command/support modules when assembling human-facing report sections.
Boundary: Formats strings and section payloads only; no filesystem mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_tooling.cli.reporting.presentation import section_payload

# ============================================================================
# Public API
# ============================================================================


def mcp_status_label(ok: bool) -> str:
    """Return a stable human-facing status label."""
    return 'ok' if ok else 'failed'


def mcp_join_human_list(values: Iterable[str]) -> str:
    """Join display values for human-facing MCP reports."""
    items = [str(value).strip() for value in values if str(value).strip()]
    return ', '.join(items) if items else '(none)'


def mcp_format_doctor_check(entry: Dict[str, object]) -> str:
    """Render one MCP doctor check as a readable bullet item."""
    name = str(entry.get('name') or '-').replace('_', ' ')
    status = 'ok' if bool(entry.get('ok')) else 'fail'
    requirement = 'required' if bool(entry.get('required')) else 'optional'
    detail = str(entry.get('detail') or '-')
    return f'{name}: {status} ({requirement}) - {detail}'


def mcp_client_path_rows(
    clients: Iterable[Dict[str, str]],
    *,
    label_suffix: str = '',
) -> List[Tuple[str, str]]:
    """Return stable client/path rows for MCP reports."""
    return [(f'{client["label"]}{label_suffix}', str(client['config_path'])) for client in clients]


def mcp_repo_local_client_path_rows(
    clients: Iterable[Dict[str, str]],
    *,
    label_suffix: str = '',
) -> List[Tuple[str, str]]:
    """Return stable repo-local client/path rows for MCP reports."""
    return [
        (
            f'Repo-local {client["label"]}{label_suffix}',
            str(client['config_path']),
        )
        for client in clients
    ]


def mcp_clients_report_sections(
    clients: Iterable[Dict[str, str]],
    *,
    repo_local_clients: Optional[Iterable[Dict[str, str]]] = None,
) -> List[Dict[str, object]]:
    """Build structured MCP clients report sections."""
    rows = mcp_client_path_rows(clients)
    if repo_local_clients is not None:
        rows.extend(mcp_repo_local_client_path_rows(repo_local_clients))
    if rows:
        return [section_payload('Clients', rows=rows)]
    return [section_payload('Clients', body=['No clients resolved.'])]
