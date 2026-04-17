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
        """Render thematic breaks with the repo's canonical marker."""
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
    try:
        mdformat_plugins = cast(Any, importlib.import_module('mdformat.plugins'))
        mdformat_api = cast(Any, importlib.import_module('mdformat._api'))
        mdformat_conf = cast(Any, importlib.import_module('mdformat._conf'))
        mdformat_util = cast(Any, importlib.import_module('mdformat._util'))
        default_opts = mdformat_conf.DEFAULT_OPTS
        invalid_conf_error = mdformat_conf.InvalidConfError
        read_toml_opts = mdformat_conf.read_toml_opts
        detect_newline_type = mdformat_util.detect_newline_type

        override_thematic_break_renderer()

        toml_opts, _ = read_toml_opts(config_dir or path.parent)
    except ModuleNotFoundError as exc:
        raise _build_mdformat_runtime_error(exc) from exc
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
    protected_content, protected_frontmatter_blocks = _protect_frontmatter(content)
    protected_content, protected_math_blocks = _protect_math_blocks(protected_content)

    try:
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
    except ModuleNotFoundError as exc:
        raise _build_mdformat_runtime_error(exc) from exc
    restored = _restore_math_blocks(formatted, protected_math_blocks)
    restored = _restore_frontmatter(restored, protected_frontmatter_blocks)
    normalized = _collapse_extra_blank_lines(restored)
    stabilized = _restore_required_blank_lines(normalized)
    newline = detect_newline_type(content, opts['end_of_line'])
    return stabilized.replace('\n', newline)


# ============================================================================
# Private Helpers
# ============================================================================


def _build_mdformat_runtime_error(exc: ModuleNotFoundError) -> RuntimeError:
    """Return a governed runtime error for missing mdformat dependencies."""
    missing = str(getattr(exc, 'name', '') or '').strip() or 'mdformat runtime dependency'
    return RuntimeError(
        'mdformat runtime is unavailable in the current interpreter '
        '(missing module: {0}). Repair the active environment with '
        '"python -m scripts.checks.check_dev_toolchain_runtime --repair".'.format(missing)
    )


def _protect_math_blocks(markdown: str) -> Tuple[str, List[str]]:
    """Protect $$...$$ math blocks from mdformat escaping behavior."""
    blocks: List[str] = []

    def _replace(match: Match[str]) -> str:
        idx = len(blocks)
        blocks.append(match.group(0))
        return '@@DI_EFFECT_MATH_BLOCK_{0}@@'.format(idx)

    protected = re.sub(r'\$\$.*?\$\$', _replace, markdown, flags=re.DOTALL)
    return protected, blocks


def _protect_frontmatter(markdown: str) -> Tuple[str, List[str]]:
    """Protect one leading YAML frontmatter block from mdformat parsing."""
    lines = markdown.splitlines(keepends=True)
    if not lines or lines[0].rstrip('\r\n') != '---':
        return markdown, []

    closing_idx = None
    for idx in range(1, len(lines)):
        if lines[idx].rstrip('\r\n') == '---':
            closing_idx = idx
            break
    if closing_idx is None:
        return markdown, []

    block = ''.join(lines[: closing_idx + 1])
    remainder = ''.join(lines[closing_idx + 1 :])
    return '@@DI_EFFECT_FRONTMATTER_BLOCK_0@@{0}'.format(remainder), [block]


def _restore_math_blocks(markdown: str, blocks: List[str]) -> str:
    """Restore protected $$...$$ math blocks after formatting."""
    restored = markdown
    for idx, block in enumerate(blocks):
        restored = restored.replace('@@DI_EFFECT_MATH_BLOCK_{0}@@'.format(idx), block)
    return restored


def _restore_frontmatter(markdown: str, blocks: List[str]) -> str:
    """Restore protected frontmatter blocks after formatting."""
    restored = markdown
    for idx, block in enumerate(blocks):
        restored = restored.replace('@@DI_EFFECT_FRONTMATTER_BLOCK_{0}@@'.format(idx), block)
    return restored


def _build_next_nonblank_lines(lines: List[str]) -> List[str]:
    """Precompute the next nonblank raw line for each input line."""
    next_nonblank = [''] * len(lines)
    future_nonblank = ''
    for idx in range(len(lines) - 1, -1, -1):
        next_nonblank[idx] = future_nonblank
        if lines[idx].strip():
            future_nonblank = lines[idx]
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


def _update_current_list_item(
    line: str,
    current_list_item: Optional[Tuple[str, int]],
) -> Optional[Tuple[str, int]]:
    """Return the active list-item context after consuming one content line."""
    parsed = _parse_list_item(line)
    if parsed is not None:
        return parsed
    if current_list_item is None:
        return None
    if _line_continues_list_item(line, current_list_item):
        return current_list_item
    return None


def _should_skip_blank_line(
    collapsed: List[str],
    *,
    current_list_item: Optional[Tuple[str, int]],
    upcoming_nonblank: str,
) -> bool:
    """Return whether the current blank line is redundant."""
    if not collapsed:
        return True
    if collapsed[-1].strip() == '':
        return True
    return bool(
        current_list_item is not None and current_list_item == _parse_list_item(upcoming_nonblank)
    )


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
    current_list_item: Optional[Tuple[str, int]] = None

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
            current_list_item = _update_current_list_item(line, current_list_item)
            continue

        if _should_skip_blank_line(
            collapsed,
            current_list_item=current_list_item,
            upcoming_nonblank=next_nonblank_lines[idx],
        ):
            continue
        collapsed.append(line)

    return '\n'.join(collapsed)


def _restore_required_blank_lines(markdown: str) -> str:
    """Restore blank lines required around fences and between distinct list blocks."""
    if '\n' not in markdown:
        return markdown

    lines = markdown.split('\n')
    restored: List[str] = []
    in_frontmatter = False
    in_fence = False
    fence_char = ''
    fence_len = 0
    previous_kind = ''
    previous_list_item: Optional[Tuple[str, int]] = None

    for idx, line in enumerate(lines):
        stripped = line.strip()
        next_nonblank = _next_nonblank_line(lines, start=idx + 1)

        consumed, in_frontmatter = _consume_frontmatter_line(
            idx,
            stripped,
            line,
            restored,
            in_frontmatter=in_frontmatter,
        )
        if consumed:
            previous_kind, previous_list_item = _restored_frontmatter_state(
                stripped,
                previous_kind=previous_kind,
                previous_list_item=previous_list_item,
            )
            continue

        (
            consumed,
            in_fence,
            fence_char,
            fence_len,
            previous_kind,
            previous_list_item,
        ) = _consume_restored_fence_line(
            line,
            restored,
            next_nonblank=next_nonblank,
            in_fence=in_fence,
            fence_char=fence_char,
            fence_len=fence_len,
            previous_kind=previous_kind,
            previous_list_item=previous_list_item,
        )
        if consumed:
            continue

        if in_fence:
            restored.append(line)
            continue

        previous_kind, previous_list_item = _consume_restored_content_line(
            line,
            restored,
            previous_kind=previous_kind,
            previous_list_item=previous_list_item,
        )

    return '\n'.join(restored)


def _restored_frontmatter_state(
    stripped: str,
    *,
    previous_kind: str,
    previous_list_item: Optional[Tuple[str, int]],
) -> Tuple[str, Optional[Tuple[str, int]]]:
    """Return restored-state updates after consuming one frontmatter line."""
    if stripped:
        return 'frontmatter', None
    return previous_kind, previous_list_item


def _consume_restored_fence_line(
    line: str,
    restored: List[str],
    *,
    next_nonblank: str,
    in_fence: bool,
    fence_char: str,
    fence_len: int,
    previous_kind: str,
    previous_list_item: Optional[Tuple[str, int]],
) -> Tuple[bool, bool, str, int, str, Optional[Tuple[str, int]]]:
    """Consume one fence boundary line when present and update restored state."""
    fence_match = _FENCE_RE.match(line)
    if fence_match is None:
        return (
            False,
            in_fence,
            fence_char,
            fence_len,
            previous_kind,
            previous_list_item,
        )
    fence_chars = fence_match.group(1)
    if not in_fence:
        _append_required_blank_line(restored)
        restored.append(line)
        return True, True, fence_chars[0], len(fence_chars), 'opening_fence', None
    if fence_chars[0] != fence_char or len(fence_chars) < fence_len:
        return (
            False,
            in_fence,
            fence_char,
            fence_len,
            previous_kind,
            previous_list_item,
        )
    restored.append(line)
    if next_nonblank:
        _append_required_blank_line(restored)
    return True, False, '', 0, 'closing_fence', None


def _consume_restored_content_line(
    line: str,
    restored: List[str],
    *,
    previous_kind: str,
    previous_list_item: Optional[Tuple[str, int]],
) -> Tuple[str, Optional[Tuple[str, int]]]:
    """Consume one non-frontmatter, non-fence line and update restored state."""
    stripped = line.strip()
    if not stripped:
        _append_optional_blank_line(restored, line)
        return previous_kind, previous_list_item
    current_list_item = _parse_list_item(line)
    if current_list_item is not None:
        if _needs_blank_before_list(
            restored,
            previous_kind=previous_kind,
            previous_list_item=previous_list_item,
            current_list_item=current_list_item,
        ):
            restored.append('')
        restored.append(line)
        return 'list', current_list_item
    if (
        previous_kind == 'list'
        and previous_list_item is not None
        and _line_continues_list_item(
            line,
            previous_list_item,
        )
    ):
        restored.append(line)
        return 'list', previous_list_item
    if _needs_blank_before_other(
        restored,
        previous_kind=previous_kind,
        previous_list_item=previous_list_item,
        current_line=line,
    ):
        restored.append('')
    restored.append(line)
    return 'other', None


def _append_required_blank_line(lines: List[str]) -> None:
    """Append one blank line when the output tail is currently nonblank."""
    if not lines:
        return
    if lines[-1].strip():
        lines.append('')


def _append_optional_blank_line(lines: List[str], line: str) -> None:
    """Append one blank line when the output tail is currently nonblank."""
    if not lines:
        return
    if lines[-1].strip():
        lines.append(line)


def _next_nonblank_line(lines: List[str], *, start: int) -> str:
    """Return the next nonblank line content after one index."""
    for idx in range(start, len(lines)):
        if lines[idx].strip():
            return lines[idx]
    return ''


def _parse_list_item(line: str) -> Optional[Tuple[str, int]]:
    """Return list marker family and indent width for one list item line."""
    match = _LIST_ITEM_RE.match(line)
    if match is None:
        return None
    indent = len(match.group('indent'))
    marker_kind = 'ul' if match.group('ul') else 'ol'
    return marker_kind, indent


def _leading_indent_width(line: str) -> int:
    """Return one line's leading whitespace width."""
    return len(line) - len(line.lstrip())


def _line_continues_list_item(line: str, list_item: Tuple[str, int]) -> bool:
    """Return whether a content line is a wrapped continuation of a list item."""
    return _leading_indent_width(line) > list_item[1]


def _needs_blank_before_list(
    lines: List[str],
    *,
    previous_kind: str,
    previous_list_item: Optional[Tuple[str, int]],
    current_list_item: Tuple[str, int],
) -> bool:
    """Return whether a list item needs a separating blank line."""
    if not lines or not lines[-1].strip():
        return False
    if previous_kind == 'closing_fence':
        return True
    if previous_kind != 'list':
        return True
    return previous_list_item != current_list_item


def _needs_blank_before_other(
    lines: List[str],
    *,
    previous_kind: str,
    previous_list_item: Optional[Tuple[str, int]],
    current_line: str,
) -> bool:
    """Return whether a non-list block needs a separating blank line."""
    if not lines or not lines[-1].strip():
        return False
    if previous_kind == 'closing_fence':
        return True
    if previous_kind != 'list' or previous_list_item is None:
        return False
    return _leading_indent_width(current_line) <= previous_list_item[1]


# ============================================================================
# Module State
# ============================================================================

_FENCE_RE = re.compile(r'^\s*([`~]{3,})(.*)$')
_LIST_ITEM_RE = re.compile(r'^(?P<indent>\s*)(?:(?P<ul>[-*+])\s+|(?P<ol>\d+\.)\s+)')
