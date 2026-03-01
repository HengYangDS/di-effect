"""Shared utilities for MCP server implementations.

Responsibility: Provide repo path resolution and markdown utilities.
Usage: Imported by MCP server modules.
Boundary: Local file reads only; no network or external execution.
"""

# ============================================================================
# Imports
# ============================================================================

import json
import os
import re
from pathlib import Path
from types import SimpleNamespace
from typing import Callable
from typing import Dict
from typing import Iterable
from typing import List
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Tuple
from typing import Union

# ============================================================================
# Config
# ============================================================================

DEFAULT_ENCODING = 'utf-8'

# ============================================================================
# Helpers
# ============================================================================


def _fastmcp(app_name: str, json_response: bool = True) -> object:
    """Resolve a FastMCP instance or stub.

    Args:
        app_name (str): MCP application name.
        json_response (bool): Whether to return JSON responses.

    Returns:
        object: FastMCP instance or stub.
    """
    try:
        from mcp.server import fastmcp as fastmcp_module
    except Exception:  # pragma: no cover - optional dependency
        fastmcp_module = None

    if fastmcp_module is None:

        class _FastMCPStub(object):
            """Fallback stub when the MCP dependency is unavailable."""

            def __init__(self, _name: str, **_kwargs: object) -> None:
                """Initialize the stub server.

                Args:
                    _name (str): MCP application name.
                    **_kwargs (object): Ignored keyword args.
                """
                self._error = 'Missing dependency: install "mcp" to run MCP servers.'

            def tool(self, *_args: object, **_kwargs: object) -> Callable[[object], object]:
                """Return a no-op decorator for tool registration.

                Args:
                    *_args (object): Decorator args.
                    **_kwargs (object): Decorator kwargs.

                Returns:
                    Callable[[object], object]: Decorator returning the original function.
                """

                def decorator(func):
                    return func

                return decorator

            def run(self) -> None:
                """Raise an error explaining the missing dependency.

                Raises:
                    SystemExit: Always raised with a missing dependency message.
                """
                raise SystemExit(self._error)

        fast_mcp_cls = _FastMCPStub
    else:
        fast_mcp_cls = fastmcp_module.FastMCP

    return fast_mcp_cls(app_name, json_response=json_response)


class _RepoPaths(object):
    """Container for repo path roots used by MCP servers."""

    def __init__(
        self,
        root: Path,
        ssot_root: Path,
        rules_root: Path,
        runbook_registry: Path,
    ) -> None:
        """Initialize repo path roots.

        Args:
            root (Path): Repository root.
            ssot_root (Path): SSOT root.
            rules_root (Path): Rules root.
            runbook_registry (Path): Runbook registry path.
        """
        self.root = root
        self.ssot_root = ssot_root
        self.rules_root = rules_root
        self.runbook_registry = runbook_registry


def _find_repo_root(start: Path) -> Path:
    """Find the repo root by walking up from a start path.

    Args:
        start (Path): Starting path.

    Returns:
        Path: Repository root.
    """
    cursor = start.resolve()
    for _ in range(10):
        if (cursor / 'pyproject.toml').exists():
            return cursor
        if cursor.parent == cursor:
            break
        cursor = cursor.parent
    return start.resolve()


def _build_repo_paths(root: Path) -> _RepoPaths:
    """Build repo path roots for MCP servers.

    Args:
        root (Path): Repository root.

    Returns:
        _RepoPaths: Repo path container.
    """
    root = root.resolve()
    return _RepoPaths(
        root=root,
        ssot_root=root / 'docs' / 'ssot',
        rules_root=root / 'rules',
        runbook_registry=root / 'docs' / 'ssot' / 'guides' / 'reference' / '05_RUNBOOK_REGISTRY.md',
    )


def _bootstrap_repo_paths(
    ctx: object,
    root: str,
    config_path: Optional[str],
    config_section: Optional[str],
    log_json: bool,
    script_path: Path,
) -> _RepoPaths:
    """Resolve repo paths from CLI options.

    Args:
        ctx (object): Typer context.
        root (str): Repo root override.
        config_path (Optional[str]): Shared config path override.
        config_section (Optional[str]): Shared config section override.
        log_json (bool): Whether to emit JSON logs.
        script_path (Path): CLI script path.

    Returns:
        _RepoPaths: Repo path container.
    """
    from scripts._shared._config import apply_cli_options

    args = SimpleNamespace(root=root)
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=script_path,
    )
    return _build_repo_paths(Path(args.root))


def _safe_join(base: Path, relative_path: Union[str, Path]) -> Path:
    """Join a base path with a relative path safely.

    Args:
        base (Path): Base directory.
        relative_path (Union[str, Path]): Relative path to join.

    Returns:
        Path: Resolved path.

    Raises:
        ValueError: If the path escapes the base directory.
    """
    candidate = (base / relative_path).resolve()
    if base not in candidate.parents and base != candidate:
        raise ValueError(f'Path escapes base: {relative_path}')
    return candidate


def _read_text(path: Path) -> str:
    """Read text from a path with default encoding.

    Args:
        path (Path): Path to read.

    Returns:
        str: File contents.
    """
    return path.read_text(encoding=DEFAULT_ENCODING, errors='replace')


def _iter_markdown_files(root: Path) -> Iterable[Path]:
    """Yield markdown files under a root.

    Args:
        root (Path): Root directory.

    Returns:
        Iterable[Path]: Markdown file paths.
    """
    if not root.exists():
        return iter(())
    return root.rglob('*.md')


def _to_lines(text: str) -> List[str]:
    """Split text into lines.

    Args:
        text (str): Input text.

    Returns:
        List[str]: Text lines.
    """
    return text.splitlines()


def _extract_snippet(lines: Sequence[str], line_index: int, context: int) -> Tuple[int, int, str]:
    """Extract a context snippet from line indices.

    Args:
        lines (Sequence[str]): Source lines.
        line_index (int): Line index for the match.
        context (int): Context lines before/after.

    Returns:
        Tuple[int, int, str]: Start line, end line, and snippet.
    """
    if not lines:
        return 0, 0, ''
    start = max(0, line_index - context)
    end = min(len(lines), line_index + context + 1)
    snippet = '\n'.join(lines[start:end]).rstrip()
    return start + 1, end, snippet


def _tokenize(query: str) -> List[str]:
    """Tokenize a query string into lowercase tokens.

    Args:
        query (str): Search query.

    Returns:
        List[str]: Lowercased tokens.
    """
    tokens = re.split(r'\s+', query.strip())
    return [t.lower() for t in tokens if t]


def _score_matches(text_lower: str, tokens: Sequence[str], phrase: str) -> Tuple[int, int]:
    """Score token and phrase matches for search ranking.

    Args:
        text_lower (str): Lowercased text.
        tokens (Sequence[str]): Query tokens.
        phrase (str): Query phrase.

    Returns:
        Tuple[int, int]: Score and first match index.
    """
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
    """Convert a text offset into a line index.

    Args:
        text (str): Source text.
        offset (int): Character offset.

    Returns:
        int: Line index.
    """
    if offset <= 0:
        return 0
    return text[:offset].count('\n')


def _json_loads_lines(payload: str) -> List[object]:
    """Parse newline-delimited JSON payloads into objects.

    Args:
        payload (str): Newline-delimited JSON payload.

    Returns:
        List[object]: Parsed JSON objects or raw line payloads.
    """
    results = []
    for line in payload.splitlines():
        if not line.strip():
            continue
        try:
            results.append(json.loads(line))
        except json.JSONDecodeError:
            results.append({'raw': line})
    return results


def _ensure_env(env: Optional[Mapping[str, str]] = None) -> Dict[str, str]:
    """Merge environment overrides into a new env mapping.

    Args:
        env (Optional[Mapping[str, str]]): Environment overrides.

    Returns:
        Dict[str, str]: Merged environment mapping.
    """
    merged = os.environ.copy()
    if env:
        merged.update(env)
    return merged
