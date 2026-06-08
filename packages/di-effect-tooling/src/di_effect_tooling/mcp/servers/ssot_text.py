"""Text-oriented SSOT MCP tool registration.

Responsibility: Register markdown search and read tools for the SSOT MCP server.
Usage: Imported by ``di_effect_tooling.mcp.servers.ssot`` during server setup.
Boundary: Reads local markdown files only; owns no server lifecycle state.
"""

# ============================================================================
# Imports
# ============================================================================

from __future__ import annotations

import re
from pathlib import Path
from typing import TYPE_CHECKING

from di_effect_core.constants import DEFAULT_ENCODING
from di_effect_core.normalize.numbers import normalize_int
from di_effect_stdlib.io.text import read_text as read_text_file

if TYPE_CHECKING:
    from collections.abc import Callable
    from collections.abc import Iterable
    from collections.abc import Sequence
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


def register_text_tools(
    *,
    mcp: McpRegistrar,
    repo_paths: Callable[[], RepoPaths],
    drift_block: Callable[[str], dict[str, object] | None],
    record_tool_invocation: Callable[..., None],
) -> dict[str, Callable[..., dict[str, object]]]:
    """Register text SSOT tools and return callable handles for tests."""

    @mcp.tool(name='ssot_search')
    def _ssot_search_tool(
        query: str,
        limit: int = 5,
        include_rules: bool = True,
        context_lines: int = 2,
    ) -> dict[str, object]:
        """Search SSOT/rules markdown for a query and return ranked snippets."""
        return _search(
            repo_paths(),
            query=query,
            limit=limit,
            include_rules=include_rules,
            context_lines=context_lines,
            drift_block=drift_block,
            record_tool_invocation=record_tool_invocation,
        )

    @mcp.tool(name='ssot_read')
    def _ssot_read_tool(path: str, start_line: int = 1, max_lines: int = 200) -> dict[str, object]:
        """Read a repo-relative markdown file with line slicing."""
        return _read_repo_markdown(
            repo_paths(),
            path=path,
            start_line=start_line,
            max_lines=max_lines,
            drift_block=drift_block,
            record_tool_invocation=record_tool_invocation,
        )

    @mcp.tool(name='ssot_paths')
    def _ssot_paths_tool() -> dict[str, object]:
        """Return key repo roots for SSOT and rules."""
        return _repo_paths_payload(
            repo_paths(),
            drift_block=drift_block,
            record_tool_invocation=record_tool_invocation,
        )

    return {
        'ssot_search': _ssot_search_tool,
        'ssot_read': _ssot_read_tool,
        'ssot_paths': _ssot_paths_tool,
    }


# ============================================================================
# Private Helpers
# ============================================================================


def _search(
    repo_paths: RepoPaths,
    *,
    query: str,
    limit: int,
    include_rules: bool,
    context_lines: int,
    drift_block: Callable[[str], dict[str, object] | None],
    record_tool_invocation: Callable[..., None],
) -> dict[str, object]:
    blocked = drift_block('ssot_search')
    if blocked is not None:
        return blocked
    query = query.strip()
    tokens = _tokenize(query)
    phrase = query.lower()
    results: list[dict[str, object]] = []

    for path in _iter_targets(repo_paths, include_rules):
        text = _read_text(path)
        lower = text.lower()
        score, offset = _score_matches(lower, tokens, phrase)
        if score <= 0:
            continue
        lines = text.splitlines()
        line_index = _line_index_from_offset(text, offset)
        line_start, line_end, snippet = _extract_snippet(lines, line_index, context_lines)
        results.append(
            {
                'path': path.relative_to(repo_paths.root).as_posix(),
                'score': score,
                'line_start': line_start,
                'line_end': line_end,
                'snippet': snippet,
            }
        )

    results.sort(key=_score_sort_key, reverse=True)
    result: dict[str, object] = {
        'query': query,
        'limit': limit,
        'results': results[: max(1, limit)],
    }
    record_tool_invocation(
        'ssot_search',
        ok=True,
        payload={'query': query, 'result_count': len(result['results'])},
    )
    return result


def _read_repo_markdown(
    repo_paths: RepoPaths,
    *,
    path: str,
    start_line: int,
    max_lines: int,
    drift_block: Callable[[str], dict[str, object] | None],
    record_tool_invocation: Callable[..., None],
) -> dict[str, object]:
    blocked = drift_block('ssot_read')
    if blocked is not None:
        return blocked
    start_line = max(start_line, 1)
    max_lines = max(max_lines, 1)
    target = (repo_paths.root / path).resolve()
    normalized_path = Path(path).as_posix()
    if not target.exists():
        not_found_result: dict[str, object] = {'ok': False, 'error': f'Not found: {path}'}
        record_tool_invocation('ssot_read', ok=False, payload={'path': normalized_path})
        return not_found_result
    if repo_paths.root not in target.parents and repo_paths.root != target:
        out_of_bounds_result: dict[str, object] = {
            'ok': False,
            'error': f'Out of bounds: {path}',
        }
        record_tool_invocation('ssot_read', ok=False, payload={'path': normalized_path})
        return out_of_bounds_result
    text = _read_text(target)
    lines = text.splitlines()
    start = start_line - 1
    end = min(len(lines), start + max_lines)
    read_result: dict[str, object] = {
        'ok': True,
        'path': normalized_path,
        'start_line': start + 1,
        'end_line': end,
        'content': '\n'.join(lines[start:end]),
    }
    record_tool_invocation(
        'ssot_read',
        ok=True,
        payload={
            'path': read_result['path'],
            'start_line': read_result['start_line'],
            'end_line': end,
        },
    )
    return read_result


def _repo_paths_payload(
    repo_paths: RepoPaths,
    *,
    drift_block: Callable[[str], dict[str, object] | None],
    record_tool_invocation: Callable[..., None],
) -> dict[str, object]:
    blocked = drift_block('ssot_paths')
    if blocked is not None:
        return blocked
    result: dict[str, object] = {
        'repo_root': repo_paths.root.as_posix(),
        'ssot_root': repo_paths.docs_root.as_posix(),
        'rules_root': repo_paths.rules_root.as_posix(),
    }
    record_tool_invocation('ssot_paths', ok=True)
    return result


def _score_sort_key(item: dict[str, object]) -> tuple:
    score = normalize_int(item.get('score'))
    line_start = normalize_int(item.get('line_start'))
    return (score, -line_start)


def _iter_targets(repo_paths: RepoPaths, include_rules: bool) -> list[Path]:
    roots = [repo_paths.docs_root]
    if include_rules:
        roots.append(repo_paths.rules_root)
    files: list[Path] = []
    for root in roots:
        files.extend(_iter_markdown_files(root))
    return files


def _read_text(path: Path) -> str:
    return read_text_file(path, encoding=DEFAULT_ENCODING)


def _iter_markdown_files(root: Path) -> Iterable[Path]:
    if not root.exists():
        return iter(())
    return root.rglob('*.md')


def _extract_snippet(lines: Sequence[str], line_index: int, context: int) -> tuple[int, int, str]:
    if not lines:
        return 0, 0, ''
    start = max(0, line_index - context)
    end = min(len(lines), line_index + context + 1)
    snippet = '\n'.join(lines[start:end]).rstrip()
    return start + 1, end, snippet


def _tokenize(query: str) -> list[str]:
    tokens = re.split(r'\s+', query.strip())
    return [token.lower() for token in tokens if token]


def _score_matches(text_lower: str, tokens: Sequence[str], phrase: str) -> tuple[int, int]:
    if not tokens:
        return 0, -1
    phrase_hits = text_lower.count(phrase) if phrase else 0
    token_hits = sum(text_lower.count(token) for token in tokens)
    score = phrase_hits * 4 + token_hits
    first_index = text_lower.find(phrase) if phrase else -1
    if first_index < 0:
        for token in tokens:
            first_index = text_lower.find(token)
            if first_index >= 0:
                break
    return score, first_index


def _line_index_from_offset(text: str, offset: int) -> int:
    if offset <= 0:
        return 0
    return text[:offset].count('\n')
