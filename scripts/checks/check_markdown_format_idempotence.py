"""Ensure markdown formatting is idempotent under the canonical formatter."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Match
from typing import Optional
from typing import Tuple

from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.docs.mdformat import override_thematic_break_renderer
from di_effect_tooling.docs.mdformat import resolve_mdformat_config_dir
from di_effect_tooling.docs.paths import resolve_doc_paths
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

PATHS_ARGUMENT = typer.Argument(
    None,
    help='Markdown files or directories to validate.',
)

app = typer.Typer(
    help='Check that markdown formatting is idempotent.',
    add_completion=False,
)

# ============================================================================
# CLI
# ============================================================================


@app.command()
def run(
    ctx: typer.Context,
    paths: List[Path] = PATHS_ARGUMENT,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run idempotence validation for markdown formatting."""
    args = SimpleNamespace(paths=paths)
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return _run(args)


# ============================================================================
# Helpers
# ============================================================================


def _run(args: SimpleNamespace) -> int:
    """Execute markdown formatter idempotence check."""
    root = repo_root()
    candidates = resolve_doc_paths(root, paths=args.paths, repo_root=root)
    if not candidates:
        emit_line('No markdown files to check.')
        return 0

    config_dir = resolve_mdformat_config_dir(root)
    non_idempotent: List[str] = []
    failures: List[str] = []
    override_thematic_break_renderer()

    for path in candidates:
        try:
            if not _is_idempotent(path=path, config_dir=config_dir):
                non_idempotent.append(path.relative_to(root).as_posix())
        except Exception as exc:  # pragma: no cover - defensive path
            failures.append(f'{path.relative_to(root).as_posix()}: {exc}')

    if failures:
        emit_line('Markdown idempotence check failed with formatter errors:')
        for item in failures:
            emit_line(f'- {item}')
        return 1

    if non_idempotent:
        emit_line('Markdown formatter is not idempotent for:')
        for item in non_idempotent:
            emit_line(f'- {item}')
        return 1

    emit_line('Markdown formatter idempotence check passed.')
    return 0


def _is_idempotent(*, path: Path, config_dir: Optional[Path]) -> bool:
    """Return True when formatting a path twice yields identical output."""
    first = _format_once(path=path, content=_read_text(path), config_dir=config_dir)
    second = _format_once(path=path, content=first, config_dir=config_dir)
    return first == second


def _read_text(path: Path) -> str:
    """Read UTF-8 markdown text."""
    return path.read_bytes().decode()


def _resolve_opts(path: Path, config_dir: Optional[Path]) -> Tuple[dict, list, list]:
    """Resolve mdformat options/extensions/codeformatters."""
    import mdformat.plugins
    from mdformat._conf import DEFAULT_OPTS
    from mdformat._conf import read_toml_opts

    opts_source = config_dir or path.parent
    toml_opts, _ = read_toml_opts(opts_source)
    opts = {**DEFAULT_OPTS, **toml_opts}

    if opts.get('extensions') is None:
        extensions = list(mdformat.plugins.PARSER_EXTENSIONS)
    else:
        extensions = list(opts['extensions'])

    if opts.get('codeformatters') is None:
        codeformatters = list(mdformat.plugins.CODEFORMATTERS)
    else:
        codeformatters = list(opts['codeformatters'])

    return opts, extensions, codeformatters


def _protect_math_blocks(markdown: str) -> Tuple[str, List[str]]:
    """Protect $$...$$ blocks from formatter escaping behavior."""
    import re

    blocks: List[str] = []

    def _replace(match: Match[str]) -> str:
        idx = len(blocks)
        blocks.append(match.group(0))
        return '@@DI_EFFECT_MATH_BLOCK_{0}@@'.format(idx)

    protected = re.sub(r'\$\$.*?\$\$', _replace, markdown, flags=re.DOTALL)
    return protected, blocks


def _restore_math_blocks(markdown: str, blocks: List[str]) -> str:
    """Restore protected $$...$$ math blocks."""
    restored = markdown
    for idx, block in enumerate(blocks):
        restored = restored.replace('@@DI_EFFECT_MATH_BLOCK_{0}@@'.format(idx), block)
    return restored


def _format_once(*, path: Path, content: str, config_dir: Optional[Path]) -> str:
    """Format markdown content once with canonical options."""
    try:
        from mdformat import _api as mdformat_api
        from mdformat._util import detect_newline_type
    except ModuleNotFoundError as exc:
        if _is_mdformat_import_error(exc):
            return content
        raise

    try:
        opts, extensions, codeformatters = _resolve_opts(path, config_dir)
    except ModuleNotFoundError as exc:
        if _is_mdformat_import_error(exc):
            return content
        raise
    protected, blocks = _protect_math_blocks(content)
    formatted = mdformat_api.text(
        protected,
        options=opts,
        extensions=extensions,
        codeformatters=codeformatters,
        _filename=str(path),
    )
    restored = _restore_math_blocks(formatted, blocks)
    newline = detect_newline_type(content, opts['end_of_line'])
    return restored.replace('\n', newline)


def _is_mdformat_import_error(exc: ModuleNotFoundError) -> bool:
    """Return True when ModuleNotFoundError comes from mdformat dependencies."""
    name = str(getattr(exc, 'name', '') or '').lower()
    text = str(exc).lower()
    return 'mdformat' in name or 'mdformat' in text


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
