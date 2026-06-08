"""Subject-closure SSOT MCP tool registration.

Responsibility: Register subject closure lookup tools over the generated fact ledger.
Usage: Imported by ``di_effect_tooling.mcp.servers.ssot`` during server setup.
Boundary: Projects ``docs/_meta/fact_ledger.json``; owns no independent authority model.
"""

# ============================================================================
# Imports
# ============================================================================

from __future__ import annotations

import json
from typing import TYPE_CHECKING
from typing import cast

from di_effect_core.constants import DEFAULT_ENCODING
from di_effect_stdlib.io.text import read_text as read_text_file

if TYPE_CHECKING:
    from collections.abc import Callable
    from pathlib import Path
    from typing import Protocol

    from di_effect_tooling.mcp.servers.shared.model import RepoPaths

    class McpRegistrar(Protocol):
        """Protocol for FastMCP-compatible tool registration."""

        def tool(
            self,
            *,
            name: str,
        ) -> Callable[[Callable[..., dict[str, object]]], Callable[..., dict[str, object]]]:
            """Register one MCP tool."""

# ============================================================================
# Public API
# ============================================================================


def register_subject_closure_tools(
    *,
    mcp: McpRegistrar,
    repo_paths: Callable[[], RepoPaths],
    drift_block: Callable[[str], dict[str, object] | None],
    record_tool_invocation: Callable[..., None],
) -> dict[str, Callable[..., dict[str, object]]]:
    """Register subject-closure tools and return callable handles for tests."""

    @mcp.tool(name='subject_resolve')
    def _subject_resolve_tool(query: str, limit: int = 10) -> dict[str, object]:
        """Resolve subject IDs from the generated DocOS fact ledger."""
        blocked = drift_block('subject_resolve')
        if blocked is not None:
            return blocked
        return _resolve_subjects(
            repo_paths(),
            query=query,
            limit=limit,
            record_tool_invocation=record_tool_invocation,
        )

    @mcp.tool(name='subject_get')
    def _subject_get_tool(subject_id: str) -> dict[str, object]:
        """Return one subject closure from the generated DocOS fact ledger."""
        return _get_subject(
            repo_paths(),
            subject_id=subject_id,
            drift_block=drift_block,
            record_tool_invocation=record_tool_invocation,
        )

    @mcp.tool(name='authority_chain')
    def _authority_chain_tool(subject_id: str) -> dict[str, object]:
        """Return authority and transition fields for one generated subject closure."""
        return _authority_chain(
            repo_paths(),
            subject_id=subject_id,
            drift_block=drift_block,
            record_tool_invocation=record_tool_invocation,
        )

    @mcp.tool(name='proof_closure')
    def _proof_closure_tool(subject_id: str) -> dict[str, object]:
        """Return proof, evidence, and output fields for one generated subject closure."""
        return _proof_closure(
            repo_paths(),
            subject_id=subject_id,
            drift_block=drift_block,
            record_tool_invocation=record_tool_invocation,
        )

    return {
        'subject_resolve': _subject_resolve_tool,
        'subject_get': _subject_get_tool,
        'authority_chain': _authority_chain_tool,
        'proof_closure': _proof_closure_tool,
    }


# ============================================================================
# Private Helpers
# ============================================================================


def _get_subject(
    repo_paths: RepoPaths,
    *,
    subject_id: str,
    drift_block: Callable[[str], dict[str, object] | None],
    record_tool_invocation: Callable[..., None],
) -> dict[str, object]:
    blocked = drift_block('subject_get')
    if blocked is not None:
        return blocked
    closure_result = _load_subject_closure(
        repo_paths,
        'subject_get',
        subject_id,
        record_tool_invocation=record_tool_invocation,
    )
    record_tool_invocation(
        'subject_get',
        ok=bool(closure_result.get('ok', False)),
        payload={'subject_id': subject_id},
    )
    return closure_result


def _authority_chain(
    repo_paths: RepoPaths,
    *,
    subject_id: str,
    drift_block: Callable[[str], dict[str, object] | None],
    record_tool_invocation: Callable[..., None],
) -> dict[str, object]:
    blocked = drift_block('authority_chain')
    if blocked is not None:
        return blocked
    result = _load_subject_closure(
        repo_paths,
        'authority_chain',
        subject_id,
        record_tool_invocation=record_tool_invocation,
    )
    if not result.get('ok', False):
        return result
    closure = cast('dict[str, object]', result['subject'])
    chain_result: dict[str, object] = {
        'ok': True,
        'subject_id': closure.get('subject_id', subject_id),
        'owner_surface': closure.get('owner_surface', ''),
        'authority_sources': closure.get('authority_sources', []),
        'contract_sources': closure.get('contract_sources', []),
        'transition_sources': closure.get('transition_sources', []),
        'gaps': closure.get('gaps', []),
        'source': result['source'],
    }
    record_tool_invocation('authority_chain', ok=True, payload={'subject_id': subject_id})
    return chain_result


def _proof_closure(
    repo_paths: RepoPaths,
    *,
    subject_id: str,
    drift_block: Callable[[str], dict[str, object] | None],
    record_tool_invocation: Callable[..., None],
) -> dict[str, object]:
    blocked = drift_block('proof_closure')
    if blocked is not None:
        return blocked
    result = _load_subject_closure(
        repo_paths,
        'proof_closure',
        subject_id,
        record_tool_invocation=record_tool_invocation,
    )
    if not result.get('ok', False):
        return result
    closure = cast('dict[str, object]', result['subject'])
    proof_result: dict[str, object] = {
        'ok': True,
        'subject_id': closure.get('subject_id', subject_id),
        'proof_commands': closure.get('proof_commands', []),
        'chronicle_refs': closure.get('chronicle_refs', []),
        'machine_inputs': closure.get('machine_inputs', []),
        'derived_outputs': closure.get('derived_outputs', []),
        'gaps': closure.get('gaps', []),
        'source': result['source'],
    }
    record_tool_invocation('proof_closure', ok=True, payload={'subject_id': subject_id})
    return proof_result


def _resolve_subjects(
    repo_paths: RepoPaths,
    *,
    query: str,
    limit: int,
    record_tool_invocation: Callable[..., None],
) -> dict[str, object]:
    ledger = _load_fact_ledger(
        repo_paths,
        'subject_resolve',
        record_tool_invocation=record_tool_invocation,
    )
    if not ledger.get('ok', False):
        return ledger
    normalized = query.strip().lower()
    rows: list[dict[str, object]] = []
    for closure in _ledger_subject_closures(ledger):
        subject_id = str(closure.get('subject_id', ''))
        haystack = ' '.join(
            [
                subject_id,
                str(closure.get('owner_surface', '')),
                ' '.join(_string_list(closure.get('authority_sources'))),
                ' '.join(_string_list(closure.get('human_surfaces'))),
                ' '.join(_string_list(closure.get('agent_surfaces'))),
            ]
        ).lower()
        if normalized and normalized not in haystack:
            continue
        rows.append(
            {
                'subject_id': subject_id,
                'owner_surface': closure.get('owner_surface', ''),
                'authority_sources': closure.get('authority_sources', []),
                'gaps': closure.get('gaps', []),
            }
        )
    rows.sort(key=lambda item: str(item.get('subject_id', '')))
    result: dict[str, object] = {
        'ok': True,
        'query': query,
        'results': rows[: max(1, limit)],
        'result_count': min(len(rows), max(1, limit)),
        'total_match_count': len(rows),
        'source': _fact_ledger_source(repo_paths),
    }
    record_tool_invocation(
        'subject_resolve',
        ok=True,
        payload={'query': query, 'result_count': result['result_count']},
    )
    return result


def _load_subject_closure(
    repo_paths: RepoPaths,
    tool: str,
    subject_id: str,
    *,
    record_tool_invocation: Callable[..., None],
) -> dict[str, object]:
    ledger = _load_fact_ledger(
        repo_paths,
        tool,
        record_tool_invocation=record_tool_invocation,
    )
    if not ledger.get('ok', False):
        return ledger
    closure = _find_subject_closure(ledger, subject_id)
    if closure is None:
        record_tool_invocation(tool, ok=False, payload={'subject_id': subject_id})
        return {
            'ok': False,
            'error': f'Subject not found: {subject_id}',
            'source': _fact_ledger_source(repo_paths),
        }
    return {
        'ok': True,
        'subject': closure,
        'source': _fact_ledger_source(repo_paths),
    }


def _load_fact_ledger(
    repo_paths: RepoPaths,
    tool: str,
    *,
    record_tool_invocation: Callable[..., None],
) -> dict[str, object]:
    path = _fact_ledger_path(repo_paths)
    if not path.is_file():
        record_tool_invocation(tool, ok=False, payload={'path': path.as_posix()})
        return {
            'ok': False,
            'error': 'Fact ledger not found; regenerate docs/_meta/fact_ledger.json',
            'source': _fact_ledger_source(repo_paths),
        }
    try:
        payload = json.loads(_read_text(path))
    except (OSError, json.JSONDecodeError) as exc:
        record_tool_invocation(tool, ok=False, payload={'path': path.as_posix()})
        return {
            'ok': False,
            'error': f'Fact ledger read error: {exc}',
            'source': _fact_ledger_source(repo_paths),
        }
    if not isinstance(payload, dict):
        return {
            'ok': False,
            'error': 'Fact ledger payload is not an object',
            'source': _fact_ledger_source(repo_paths),
        }
    payload['ok'] = True
    return payload


def _fact_ledger_path(repo_paths: RepoPaths) -> Path:
    return repo_paths.root / 'docs' / '_meta' / 'fact_ledger.json'


def _fact_ledger_source(repo_paths: RepoPaths) -> str:
    return _fact_ledger_path(repo_paths).relative_to(repo_paths.root).as_posix()


def _ledger_subject_closures(ledger: dict[str, object]) -> list[dict[str, object]]:
    raw = ledger.get('subject_closures', [])
    if not isinstance(raw, list):
        return []
    return [cast('dict[str, object]', item) for item in raw if isinstance(item, dict)]


def _find_subject_closure(
    ledger: dict[str, object],
    subject_id: str,
) -> dict[str, object] | None:
    normalized = subject_id.strip()
    for closure in _ledger_subject_closures(ledger):
        if str(closure.get('subject_id', '')) == normalized:
            return closure
    return None


def _string_list(value: object) -> list[str]:
    if not isinstance(value, list):
        return []
    return [str(item) for item in value if str(item).strip()]


def _read_text(path: Path) -> str:
    return read_text_file(path, encoding=DEFAULT_ENCODING)
