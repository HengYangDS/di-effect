"""Shared utilities for MCP server implementations.

Responsibility: Provide repo path resolution and markdown utilities.
Usage: Imported by MCP server modules.
Boundary: Local file reads only; no network or external execution.
"""

# ============================================================================
# Imports
# ============================================================================

import importlib
import json
import os
import re
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from typing import Callable
from typing import Dict
from typing import Iterable
from typing import List
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Tuple
from typing import Union
from typing import cast

from di_effect_core.constants import DEFAULT_ENCODING
from di_effect_stdlib.io.text import read_text as read_text_file
from di_effect_tooling.repo.root import repo_root as _repo_root

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'RepoPaths',
    'bootstrap_repo_paths',
    'build_repo_paths',
    'ensure_env',
    'extract_snippet',
    'fastmcp',
    'iter_markdown_files',
    'json_loads_lines',
    'line_index_from_offset',
    'read_text',
    'safe_join',
    'score_matches',
    'to_lines',
    'tokenize',
]

# ============================================================================
# Public API
# ============================================================================


class RepoPaths(object):
    """Container for repo path roots used by MCP servers."""

    def __init__(
        self,
        root: Path,
        docs_root: Path,
        rules_root: Path,
        runbook_registry: Path,
    ) -> None:
        """Initialize repo path roots.

        Args:
            root (Path): Repository root path.
            docs_root (Path): Docs root path.
            rules_root (Path): Rules root path.
            runbook_registry (Path): Runbook registry path.
        """
        self.root = root
        self.docs_root = docs_root
        # Keep ssot_root as alias for backward compatibility.
        self.ssot_root = docs_root
        self.rules_root = rules_root
        self.runbook_registry = runbook_registry


def fastmcp(app_name: str, json_response: bool = True) -> object:
    """Resolve a FastMCP instance or stub.

    Args:
        app_name (str): MCP app name.
        json_response (bool): Whether to enable JSON responses.

    Returns:
        object: FastMCP instance or stub.
    """
    try:
        server_module = cast(Any, importlib.import_module('mcp.server'))
        fastmcp_module = getattr(server_module, 'fastmcp', None)
    except ImportError:  # pragma: no cover - optional dependency
        fastmcp_module = None

    if fastmcp_module is None:

        class _FastMCPStub(object):
            """Fallback stub when the MCP dependency is unavailable."""

            def __init__(self, _name: str, **_kwargs: object) -> None:
                """Initialize the stub.

                Args:
                    _name (str): App name.
                    **_kwargs (object): Ignored FastMCP kwargs.
                """
                self._error = 'Missing dependency: install "mcp" to run MCP servers.'

            def tool(self, *_args: object, **_kwargs: object) -> Callable[[object], object]:
                """Return a pass-through decorator for tool registration.

                Args:
                    *_args (object): Ignored decorator args.
                    **_kwargs (object): Ignored decorator kwargs.

                Returns:
                    Callable[[object], object]: Decorator that returns the input function unchanged.
                """

                def decorator(func):
                    return func

                return decorator

            def run(self) -> None:
                raise SystemExit(self._error)

        fast_mcp_cls = _FastMCPStub
    else:
        fast_mcp_cls = fastmcp_module.FastMCP

    return fast_mcp_cls(app_name, json_response=json_response)


def build_repo_paths(root: Optional[Path] = None) -> RepoPaths:
    """Build repo path roots for MCP servers.

    Args:
        root (Optional[Path]): Repository root override.

    Returns:
        RepoPaths: Repo path container.
    """
    root_path = (root or _repo_root()).resolve()
    return RepoPaths(
        root=root_path,
        docs_root=root_path / 'docs',
        rules_root=root_path / 'rules',
        runbook_registry=root_path / 'docs' / 'guides' / 'reference' / 'runbook-registry.md',
    )


def bootstrap_repo_paths(
    ctx: object,
    root: str,
    config_path: Optional[str],
    config_section: Optional[str],
    log_json: bool,
    script_path: Path,
) -> RepoPaths:
    """Resolve repo paths from CLI options.

    Args:
        ctx (object): Typer context.
        root (str): Repository root override.
        config_path (Optional[str]): CLI config file path.
        config_section (Optional[str]): CLI config section path.
        log_json (bool): Emit JSON logs.
        script_path (Path): Script path for env prefix derivation.

    Returns:
        RepoPaths: Repo path container.
    """
    from di_effect_tooling.cli.config import apply_cli_options

    args = SimpleNamespace(root=root)
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=script_path,
    )
    return build_repo_paths(Path(args.root))


def safe_join(base: Path, relative_path: Union[str, Path]) -> Path:
    """Join a base path with a relative path safely.

    Args:
        base (Path): Base path.
        relative_path (Union[str, Path]): Relative path.

    Returns:
        Path: Resolved path under base.

    Raises:
        ValueError: If the resolved path escapes the base.
    """
    candidate = (base / relative_path).resolve()
    if base not in candidate.parents and base != candidate:
        message = f'Path escapes base: {relative_path}'
        raise ValueError(message)
    return candidate


def read_text(path: Path) -> str:
    """Read text from a path with default encoding.

    Args:
        path (Path): File path.

    Returns:
        str: File contents.
    """
    return read_text_file(path, encoding=DEFAULT_ENCODING, errors='replace')


def iter_markdown_files(root: Path) -> Iterable[Path]:
    """Yield markdown files under a root.

    Args:
        root (Path): Root directory.

    Returns:
        Iterable[Path]: Markdown file paths.
    """
    if not root.exists():
        return iter(())
    return root.rglob('*.md')


def to_lines(text: str) -> List[str]:
    """Split text into lines.

    Args:
        text (str): Input text.

    Returns:
        List[str]: Lines of text.
    """
    return text.splitlines()


def extract_snippet(lines: Sequence[str], line_index: int, context: int) -> Tuple[int, int, str]:
    """Extract a context snippet from line indices.

    Args:
        lines (Sequence[str]): Text lines.
        line_index (int): Center line index.
        context (int): Context line count.

    Returns:
        Tuple[int, int, str]: 1-based start line, end line, and snippet.
    """
    if not lines:
        return 0, 0, ''
    start = max(0, line_index - context)
    end = min(len(lines), line_index + context + 1)
    snippet = '\n'.join(lines[start:end]).rstrip()
    return start + 1, end, snippet


def tokenize(query: str) -> List[str]:
    """Tokenize a query string into lowercase tokens.

    Args:
        query (str): Query string.

    Returns:
        List[str]: Lowercased tokens.
    """
    tokens = re.split(r'\s+', query.strip())
    return [token.lower() for token in tokens if token]


def score_matches(text_lower: str, tokens: Sequence[str], phrase: str) -> Tuple[int, int]:
    """Score token and phrase matches for search ranking.

    Args:
        text_lower (str): Lowercased text to search.
        tokens (Sequence[str]): Token list.
        phrase (str): Phrase to score.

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


def line_index_from_offset(text: str, offset: int) -> int:
    """Convert a text offset into a line index.

    Args:
        text (str): Input text.
        offset (int): Character offset.

    Returns:
        int: Line index.
    """
    if offset <= 0:
        return 0
    return text[:offset].count('\n')


def json_loads_lines(payload: str) -> List[object]:
    """Parse newline-delimited JSON payloads into objects.

    Args:
        payload (str): Newline-delimited JSON payload.

    Returns:
        List[object]: Parsed JSON objects.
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


def ensure_env(env: Optional[Mapping[str, str]] = None) -> Dict[str, str]:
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
