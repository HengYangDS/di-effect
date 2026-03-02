"""Markdown formatting helpers for repo docs.

Responsibility: Resolve mdformat config and format markdown content.
Usage: Call format_markdown/resolve_mdformat_config_dir in doc scripts.
Boundary: No filesystem writes; formatting is in-memory only.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import MappingProxyType
from typing import Optional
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
    from mdformat import renderer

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
    import mdformat.plugins
    from mdformat import _api as mdformat_api
    from mdformat._conf import DEFAULT_OPTS
    from mdformat._conf import InvalidConfError
    from mdformat._conf import read_toml_opts
    from mdformat._util import detect_newline_type

    override_thematic_break_renderer()

    try:
        toml_opts, _ = read_toml_opts(config_dir or path.parent)
    except InvalidConfError as exc:
        raise RuntimeError(str(exc)) from exc
    opts = {**DEFAULT_OPTS, **toml_opts}
    extensions = (
        list(mdformat.plugins.PARSER_EXTENSIONS)
        if opts.get('extensions') is None
        else list(opts['extensions'])
    )
    codeformatters = (
        list(mdformat.plugins.CODEFORMATTERS)
        if opts.get('codeformatters') is None
        else list(opts['codeformatters'])
    )

    formatted = cast(
        str,
        mdformat_api.text(
            content,
            options=opts,
            extensions=extensions,
            codeformatters=codeformatters,
            _filename=str(path),
        ),
    )
    newline = detect_newline_type(content, opts['end_of_line'])
    return formatted.replace('\n', newline)
