"""Markdown formatting helpers for repo docs.

Responsibility: Resolve mdformat config and format markdown content.
Usage: Call format_markdown/resolve_mdformat_config_dir in doc scripts.
Boundary: No filesystem writes; formatting is in-memory only.
"""

# ============================================================================
# Imports
# ============================================================================

import importlib
import re
from pathlib import Path
from types import MappingProxyType
from typing import Any
from typing import List
from typing import Match
from typing import Optional
from typing import Tuple
from typing import cast

from di_effect_tooling.lint.paths import MDFORMAT_CONFIG

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'format_markdown',
    'override_thematic_break_renderer',
    'resolve_mdformat_config_dir',
]

# ============================================================================
# Public API
# ============================================================================


def override_thematic_break_renderer() -> None:
    """Force mdformat to render thematic breaks as '---'."""
    renderer = cast(Any, importlib.import_module('mdformat.renderer'))

    def hr(_node, _context) -> str:
        return '---'

    renderer.DEFAULT_RENDERERS = MappingProxyType(
        {**renderer.DEFAULT_RENDERERS, 'hr': hr},
    )


def resolve_mdformat_config_dir(root: Path) -> Optional[Path]:
    """Return mdformat config directory when present.

    Args:
        root (Path): Repository root.

    Returns:
        Optional[Path]: Directory containing the mdformat config, if found.
    """
    lint_config = root / MDFORMAT_CONFIG
    if lint_config.exists():
        return lint_config.parent
    return None


def format_markdown(path: Path, content: str, *, config_dir: Optional[Path]) -> str:
    """Format markdown text using repo config.

    Args:
        path (Path): Source path for resolving config defaults.
        content (str): Markdown content to format.
        config_dir (Optional[Path]): Optional config directory override.

    Returns:
        str: Formatted markdown content.

    Raises:
        RuntimeError: If the mdformat config is invalid.
    """
    mdformat_plugins = cast(Any, importlib.import_module('mdformat.plugins'))
    mdformat_api = cast(Any, importlib.import_module('mdformat._api'))
    mdformat_conf = cast(Any, importlib.import_module('mdformat._conf'))
    mdformat_util = cast(Any, importlib.import_module('mdformat._util'))
    default_opts = mdformat_conf.DEFAULT_OPTS
    invalid_conf_error = mdformat_conf.InvalidConfError
    read_toml_opts = mdformat_conf.read_toml_opts
    detect_newline_type = mdformat_util.detect_newline_type

    override_thematic_break_renderer()

    try:
        toml_opts, _ = read_toml_opts(config_dir or path.parent)
    except invalid_conf_error as exc:
        raise RuntimeError(str(exc)) from exc
    opts = {**default_opts, **toml_opts}
    extensions = (
        list(mdformat_plugins.PARSER_EXTENSIONS)
        if opts.get('extensions') is None
        else list(opts['extensions'])
    )
    codeformatters = (
        list(mdformat_plugins.CODEFORMATTERS)
        if opts.get('codeformatters') is None
        else list(opts['codeformatters'])
    )
    protected_content, protected_math_blocks = _protect_math_blocks(content)

    formatted = cast(
        str,
        mdformat_api.text(
            protected_content,
            options=opts,
            extensions=extensions,
            codeformatters=codeformatters,
            _filename=str(path),
        ),
    )
    restored = _restore_math_blocks(formatted, protected_math_blocks)
    normalized = _collapse_extra_blank_lines(restored)
    newline = detect_newline_type(content, opts['end_of_line'])
    return normalized.replace('\n', newline)


# ============================================================================
# Private Helpers
# ============================================================================


def _protect_math_blocks(markdown: str) -> Tuple[str, List[str]]:
    """Protect $$...$$ math blocks from mdformat escaping behavior."""
    blocks: List[str] = []

    def _replace(match: Match[str]) -> str:
        idx = len(blocks)
        blocks.append(match.group(0))
        return '@@DI_EFFECT_MATH_BLOCK_{0}@@'.format(idx)

    protected = re.sub(r'\$\$.*?\$\$', _replace, markdown, flags=re.DOTALL)
    return protected, blocks


def _restore_math_blocks(markdown: str, blocks: List[str]) -> str:
    """Restore protected $$...$$ math blocks after formatting."""
    restored = markdown
    for idx, block in enumerate(blocks):
        restored = restored.replace('@@DI_EFFECT_MATH_BLOCK_{0}@@'.format(idx), block)
    return restored


def _build_next_nonblank_lines(lines: List[str]) -> List[str]:
    """Precompute the next nonblank line content for each input line."""
    next_nonblank = [''] * len(lines)
    future_nonblank = ''
    for idx in range(len(lines) - 1, -1, -1):
        next_nonblank[idx] = future_nonblank
        if lines[idx].strip():
            future_nonblank = lines[idx].lstrip()
    return next_nonblank


def _consume_frontmatter_line(
    idx: int,
    stripped: str,
    line: str,
    collapsed: List[str],
    *,
    in_frontmatter: bool,
) -> Tuple[bool, bool]:
    """Append frontmatter lines and return updated frontmatter state."""
    if idx == 0 and stripped == '---':
        collapsed.append(line)
        return True, True
    if not in_frontmatter:
        return False, False

    collapsed.append(line)
    return True, stripped != '---'


def _consume_fence_line(
    line: str,
    collapsed: List[str],
    *,
    in_fence: bool,
    fence_char: str,
    fence_len: int,
) -> Tuple[bool, bool, str, int]:
    """Append fenced-block lines and return updated fence state."""
    fence_match = _FENCE_RE.match(line)
    if fence_match:
        fence_chars = fence_match.group(1)
        if not in_fence:
            collapsed.append(line)
            return True, True, fence_chars[0], len(fence_chars)
        if fence_chars[0] == fence_char and len(fence_chars) >= fence_len:
            collapsed.append(line)
            return True, False, '', 0
        collapsed.append(line)
        return True, in_fence, fence_char, fence_len
    if in_fence:
        collapsed.append(line)
        return True, in_fence, fence_char, fence_len
    return False, in_fence, fence_char, fence_len


def _is_list_item_pair(previous: str, upcoming: str) -> bool:
    """Return whether a blank line separates two adjacent list items."""
    return bool(
        previous and upcoming and _LIST_ITEM_RE.match(previous) and _LIST_ITEM_RE.match(upcoming)
    )


def _should_skip_blank_line(
    collapsed: List[str],
    *,
    previous_nonblank: str,
    upcoming_nonblank: str,
) -> bool:
    """Return whether the current blank line is redundant."""
    if not collapsed:
        return True
    if collapsed[-1].strip() == '':
        return True
    return _is_list_item_pair(previous_nonblank, upcoming_nonblank)


def _collapse_extra_blank_lines(markdown: str) -> str:
    """Collapse redundant blank lines outside frontmatter and fenced code blocks."""
    if '\n\n' not in markdown:
        return markdown

    lines = markdown.split('\n')
    next_nonblank_lines = _build_next_nonblank_lines(lines)
    collapsed: List[str] = []
    in_frontmatter = False
    in_fence = False
    fence_char = ''
    fence_len = 0
    last_nonblank = ''

    for idx, line in enumerate(lines):
        stripped = line.strip()
        consumed, in_frontmatter = _consume_frontmatter_line(
            idx,
            stripped,
            line,
            collapsed,
            in_frontmatter=in_frontmatter,
        )
        if consumed:
            continue

        consumed, in_fence, fence_char, fence_len = _consume_fence_line(
            line,
            collapsed,
            in_fence=in_fence,
            fence_char=fence_char,
            fence_len=fence_len,
        )
        if consumed:
            continue

        if stripped:
            collapsed.append(line)
            last_nonblank = line.lstrip()
            continue

        if _should_skip_blank_line(
            collapsed,
            previous_nonblank=last_nonblank,
            upcoming_nonblank=next_nonblank_lines[idx],
        ):
            continue
        collapsed.append(line)

    return '\n'.join(collapsed)


# ============================================================================
# Module State
# ============================================================================

_FENCE_RE = re.compile(r'^\s*([`~]{3,})(.*)$')
_LIST_ITEM_RE = re.compile(r'^(?:[-*+]\s+|\d+\.\s+)')
