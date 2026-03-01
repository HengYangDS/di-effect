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

from di_effect_core.constants import DEFAULT_ENCODING
from di_effect_stdlib.io.text import read_text as _read_text
from scripts._shared._script_utils import repo_root as _repo_root

# ============================================================================
# Public API
# ============================================================================


class RepoPaths(object):
    """Container for repo path roots used by MCP servers."""

    def __init__(
        self,
        root: Path,
        ssot_root: Path,
        rules_root: Path,
        runbook_registry: Path,
    ) -> None:
        """Initialize repo path roots."""
        self.root = root
        self.ssot_root = ssot_root
        self.rules_root = rules_root
        self.runbook_registry = runbook_registry


# ============================================================================
# Helpers
# ============================================================================


def _fastmcp(app_name: str, json_response: bool = True) -> object:
    """Resolve a FastMCP instance or stub."""
    try:
        from mcp.server import fastmcp as fastmcp_module
    except Exception:  # pragma: no cover - optional dependency
        fastmcp_module = None

    if fastmcp_module is None:

        class _FastMCPStub(object):
            """Fallback stub when the MCP dependency is unavailable."""

            def __init__(self, _name: str, **_kwargs: object) -> None:
                self._error = 'Missing dependency: install "mcp" to run MCP servers.'

            def tool(self, *_args: object, **_kwargs: object) -> Callable[[object], object]:
                def decorator(func):
                    return func

                return decorator

            def run(self) -> None:
                raise SystemExit(self._error)

        fast_mcp_cls = _FastMCPStub
    else:
        fast_mcp_cls = fastmcp_module.FastMCP

    return fast_mcp_cls(app_name, json_response=json_response)


def _build_repo_paths(root: Optional[Path] = None) -> RepoPaths:
    """Build repo path roots for MCP servers."""
    root_path = (root or _repo_root()).resolve()
    return RepoPaths(
        root=root_path,
        ssot_root=root_path / 'docs' / 'ssot',
        rules_root=root_path / 'rules',
        runbook_registry=root_path
        / 'docs'
        / 'ssot'
        / 'guides'
        / 'reference'
        / '05_RUNBOOK_REGISTRY.md',
    )


def _bootstrap_repo_paths(
    ctx: object,
    root: str,
    config_path: Optional[str],
    config_section: Optional[str],
    log_json: bool,
    script_path: Path,
) -> RepoPaths:
    """Resolve repo paths from CLI options."""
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
    """Join a base path with a relative path safely."""
    candidate = (base / relative_path).resolve()
    if base not in candidate.parents and base != candidate:
        message = f'Path escapes base: {relative_path}'
        raise ValueError(message)
    return candidate


def _read_text(path: Path) -> str:
    """Read text from a path with default encoding."""
    return _read_text(path, encoding=DEFAULT_ENCODING, errors='replace')


def _iter_markdown_files(root: Path) -> Iterable[Path]:
    """Yield markdown files under a root."""
    if not root.exists():
        return iter(())
    return root.rglob('*.md')


def _to_lines(text: str) -> List[str]:
    """Split text into lines."""
    return text.splitlines()


def _extract_snippet(lines: Sequence[str], line_index: int, context: int) -> Tuple[int, int, str]:
    """Extract a context snippet from line indices."""
    if not lines:
        return 0, 0, ''
    start = max(0, line_index - context)
    end = min(len(lines), line_index + context + 1)
    snippet = '\n'.join(lines[start:end]).rstrip()
    return start + 1, end, snippet


def _tokenize(query: str) -> List[str]:
    """Tokenize a query string into lowercase tokens."""
    tokens = re.split(r'\s+', query.strip())
    return [token.lower() for token in tokens if token]


def _score_matches(text_lower: str, tokens: Sequence[str], phrase: str) -> Tuple[int, int]:
    """Score token and phrase matches for search ranking."""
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
    """Convert a text offset into a line index."""
    if offset <= 0:
        return 0
    return text[:offset].count('\n')


def _json_loads_lines(payload: str) -> List[object]:
    """Parse newline-delimited JSON payloads into objects."""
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
    """Merge environment overrides into a new env mapping."""
    merged = os.environ.copy()
    if env:
        merged.update(env)
    return merged
