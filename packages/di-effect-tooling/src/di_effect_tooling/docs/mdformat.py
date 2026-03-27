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
    newline = detect_newline_type(content, opts['end_of_line'])
    return restored.replace('\n', newline)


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
