"""MCP server for SSOT and rules lookups.

Responsibility: Search and read SSOT/rules markdown via MCP tools.
Usage: Run as an MCP server process for documentation queries.
Boundary: Reads local markdown files only.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_core.constants import DEFAULT_ENCODING
from di_effect_core.normalize.numbers import normalize_int
from di_effect_stdlib.io.text import read_text as read_text_file
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.mcp.servers.shared.checkout import activate_server_checkout
from di_effect_tooling.mcp.servers.shared.checkout import server_repo_paths_checkout_drift_payload
from di_effect_tooling.mcp.servers.shared.dependency import fastmcp
from di_effect_tooling.mcp.servers.shared.model import RepoPaths
from di_effect_tooling.mcp.servers.shared.paths import build_repo_paths
from di_effect_tooling.mcp.servers.shared.runtime import run_cli_mcp_server_callback
from di_effect_tooling.mcp.servers.shared.runtime import run_cli_mcp_server_entrypoint
from di_effect_tooling.mcp.servers.shared.state import append_mcp_tool_invocation_event

# ============================================================================
# Types and Constants
# ============================================================================

APP_NAME = 'di-effect-ssot'
MODULE_NAME = 'di_effect_tooling.mcp.servers.ssot'
_ACTIVE_ROOT_ENV = 'DI_EFFECT_MCP_SERVER_ACTIVE_ROOT'
mcp = fastmcp(APP_NAME)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='di-effect SSOT MCP server.', add_completion=False)


@app.callback(invoke_without_command=True)
def run(
    ctx: typer.Context,
    root: Optional[str] = typer.Option(
        None,
        '--root',
        help='Repo root (default: auto-detected).',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> None:
    """Run the MCP server."""
    run_cli_mcp_server_callback(
        mcp=mcp,
        ctx=ctx,
        root=root,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        module_name=MODULE_NAME,
        module_file=Path(__file__),
        active_root_env=_ACTIVE_ROOT_ENV,
        activate_repo_paths=_activate_repo_paths,
    )


# ============================================================================
# Public API
# ============================================================================


@mcp.tool(name='ssot_search')
def ssot_search(
    query: str,
    limit: int = 5,
    include_rules: bool = True,
    context_lines: int = 2,
) -> Dict[str, object]:
    """Search SSOT/rules markdown for a query and return ranked snippets."""
    blocked = _server_checkout_drift_block('ssot_search')
    if blocked is not None:
        return blocked
    query = query.strip()
    tokens = _tokenize(query)
    phrase = query.lower()
    results: List[Dict[str, object]] = []

    for path in _iter_targets(include_rules):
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
                'path': path.relative_to(REPO_PATHS.root).as_posix(),
                'score': score,
                'line_start': line_start,
                'line_end': line_end,
                'snippet': snippet,
            }
        )

    results.sort(key=_score_sort_key, reverse=True)
    result: Dict[str, object] = {
        'query': query,
        'limit': limit,
        'results': results[: max(1, limit)],
    }
    _record_tool_invocation(
        'ssot_search',
        ok=True,
        payload={'query': query, 'result_count': len(result['results'])},
    )
    return result


@mcp.tool(name='ssot_read')
def ssot_read(path: str, start_line: int = 1, max_lines: int = 200) -> Dict[str, object]:
    """Read a repo-relative markdown file with line slicing."""
    blocked = _server_checkout_drift_block('ssot_read')
    if blocked is not None:
        return blocked
    start_line = max(start_line, 1)
    max_lines = max(max_lines, 1)
    target = (REPO_PATHS.root / path).resolve()
    if not target.exists():
        not_found_result: Dict[str, object] = {'ok': False, 'error': f'Not found: {path}'}
        _record_tool_invocation('ssot_read', ok=False, payload={'path': Path(path).as_posix()})
        return not_found_result
    if REPO_PATHS.root not in target.parents and REPO_PATHS.root != target:
        out_of_bounds_result: Dict[str, object] = {
            'ok': False,
            'error': f'Out of bounds: {path}',
        }
        _record_tool_invocation('ssot_read', ok=False, payload={'path': Path(path).as_posix()})
        return out_of_bounds_result
    text = _read_text(target)
    lines = text.splitlines()
    start = start_line - 1
    end = min(len(lines), start + max_lines)
    read_result: Dict[str, object] = {
        'ok': True,
        'path': Path(path).as_posix(),
        'start_line': start + 1,
        'end_line': end,
        'content': '\n'.join(lines[start:end]),
    }
    _record_tool_invocation(
        'ssot_read',
        ok=True,
        payload={
            'path': read_result['path'],
            'start_line': read_result['start_line'],
            'end_line': end,
        },
    )
    return read_result


@mcp.tool(name='ssot_paths')
def ssot_paths() -> Dict[str, object]:
    """Return key repo roots for SSOT and rules."""
    blocked = _server_checkout_drift_block('ssot_paths')
    if blocked is not None:
        return blocked
    result: Dict[str, object] = {
        'repo_root': REPO_PATHS.root.as_posix(),
        'ssot_root': REPO_PATHS.docs_root.as_posix(),
        'rules_root': REPO_PATHS.rules_root.as_posix(),
    }
    _record_tool_invocation('ssot_paths', ok=True)
    return result


# ============================================================================
# Private Helpers
# ============================================================================


def _score_sort_key(item: Dict[str, object]) -> tuple:
    score = normalize_int(item.get('score'))
    line_start = normalize_int(item.get('line_start'))
    return (score, -line_start)


def _iter_targets(include_rules: bool) -> List[Path]:
    """Collect markdown targets under SSOT and optional rules.

    Notes:
        Helper.
    """
    roots = [REPO_PATHS.docs_root]
    if include_rules:
        roots.append(REPO_PATHS.rules_root)
    files: List[Path] = []
    for root in roots:
        files.extend(_iter_markdown_files(root))
    return files


def _read_text(path: Path) -> str:
    return read_text_file(path, encoding=DEFAULT_ENCODING)


def _iter_markdown_files(root: Path) -> Iterable[Path]:
    if not root.exists():
        return iter(())
    return root.rglob('*.md')


def _extract_snippet(lines: Sequence[str], line_index: int, context: int) -> Tuple[int, int, str]:
    if not lines:
        return 0, 0, ''
    start = max(0, line_index - context)
    end = min(len(lines), line_index + context + 1)
    snippet = '\n'.join(lines[start:end]).rstrip()
    return start + 1, end, snippet


def _tokenize(query: str) -> List[str]:
    tokens = re.split(r'\s+', query.strip())
    return [token.lower() for token in tokens if token]


def _score_matches(text_lower: str, tokens: Sequence[str], phrase: str) -> Tuple[int, int]:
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


def _activate_repo_paths(repo_paths: RepoPaths) -> None:
    global REPO_PATHS  # noqa: PLW0603
    global _SERVER_BOOT_CHECKOUT  # noqa: PLW0603
    REPO_PATHS = repo_paths
    _SERVER_BOOT_CHECKOUT = activate_server_checkout(REPO_PATHS, server_name=APP_NAME)


def _server_checkout_drift_block(action_label: str) -> Optional[Dict[str, object]]:
    return server_repo_paths_checkout_drift_payload(
        repo_paths=REPO_PATHS,
        boot_checkout=_SERVER_BOOT_CHECKOUT,
        action_label=action_label,
        server_name=APP_NAME,
    )


def _record_tool_invocation(
    tool: str,
    *,
    ok: bool,
    payload: Optional[Dict[str, object]] = None,
) -> None:
    append_mcp_tool_invocation_event(
        REPO_PATHS.root,
        server_name=APP_NAME,
        tool=tool,
        ok=ok,
        payload=payload,
    )


# ============================================================================
# Module State
# ============================================================================

REPO_PATHS: RepoPaths = build_repo_paths()
_SERVER_BOOT_CHECKOUT: Dict[str, str] = {}

# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_cli_mcp_server_entrypoint(
        app,
        module_name=MODULE_NAME,
        module_file=Path(__file__),
        active_root_env=_ACTIVE_ROOT_ENV,
    )


# ============================================================================
# Entrypoint
# ============================================================================

if __name__ == '__main__':
    raise SystemExit(main())
