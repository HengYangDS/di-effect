"""Generate the policy appendix table from the registry."""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Mapping
from typing import Optional

from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.docs.mdformat import format_markdown
from di_effect_tooling.docs.mdformat import resolve_mdformat_config_dir
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.pythonpath import apply_sys_path
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
_POLICY_APPENDIX_CANDIDATES = (
    Path('docs/guides/data-platform/appendix.md'),
    Path('docs/ssot/guides/data-platform/90_APPENDIX/02_POLICY_DSL_METADATA_KEYS.md'),
)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Generate policy appendix table.', add_completion=False)


@app.command()
def run(
    ctx: typer.Context,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the command."""
    args = SimpleNamespace()
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return _run()


# ============================================================================
# Helpers
# ============================================================================


def _bootstrap_paths() -> None:
    """Bootstrap paths."""
    apply_sys_path(repo_root())


def _format_value(value, *, quote_strings: bool) -> str:
    """Format value."""
    if isinstance(value, bool):
        return 'true' if value else 'false'
    if isinstance(value, str):
        return f"'{value}'" if quote_strings else value
    if isinstance(value, Mapping):
        items = []
        for key in sorted(value):
            items.append(f"'{key}': {_format_value(value[key], quote_strings=True)}")
        return '{' + ', '.join(items) + '}'
    if isinstance(value, (list, tuple)):
        items = [_format_value(item, quote_strings=True) for item in value]
        return '[' + ', '.join(items) + ']'
    return str(value)


def _format_example(value) -> str:
    """Format example."""
    if value is None:
        return ''
    return _format_value(value, quote_strings=False)


def _build_table(keys) -> str:
    """Build table."""
    lines = [
        '| Scope | Key | Type | Purpose | Example |',
        '| --- | --- | --- | --- | --- |',
    ]
    for entry in keys:
        scope = 'Pipeline' if entry.scope == 'pipeline' else 'Step'
        example = _format_example(entry.example)
        lines.append(f'| {scope} | `{entry.key}` | {entry.type} | {entry.purpose} | `{example}` |')
    return '\n'.join(lines)


def _replace_section(content: str, table: str) -> str:
    """Replace section."""
    begin = '<!-- REGISTRY:BEGIN -->'
    end = '<!-- REGISTRY:END -->'
    start = content.find(begin)
    if start == -1:
        raise ValueError('REGISTRY:BEGIN marker not found')
    finish = content.find(end)
    if finish == -1:
        raise ValueError('REGISTRY:END marker not found')
    before = content[:start]
    after = content[finish + len(end) :]
    return f'{before}{begin}\n{table}\n{end}{after}'


def _has_markers(content: str) -> bool:
    """Return whether markers."""
    return '<!-- REGISTRY:BEGIN -->' in content and '<!-- REGISTRY:END -->' in content


def _update_target(path: Path, table: str, *, config_dir: Optional[Path]) -> str:
    """Return update target."""
    content = read_text(path, encoding='utf-8')
    if not _has_markers(content):
        raise ValueError(f'registry markers missing in {path}')
    updated = _replace_section(content, table)
    updated = format_markdown(path, updated, config_dir=config_dir)
    if updated != content:
        write_text(path, updated, encoding='utf-8', newline='\n', ensure_parent=True)
        emit_line(f'Updated policy appendix in {path}')
    else:
        emit_line(f'Policy appendix already up to date in {path}')
    return updated


def _resolve_policy_appendix_path(root: Path) -> Path:
    """Resolve the canonical policy appendix path with legacy fallback."""
    for candidate in _POLICY_APPENDIX_CANDIDATES:
        resolved = root / candidate
        if resolved.exists():
            return resolved
    checked = ', '.join(str(root / candidate) for candidate in _POLICY_APPENDIX_CANDIDATES)
    raise FileNotFoundError(f'appendix not found; checked: {checked}')


def _run() -> int:
    """Run."""
    _bootstrap_paths()
    try:
        from di_effect_data.metadata_registry.loader import load_policy_registry
    except ImportError as exc:
        emit_line(f'ERROR: unable to import policy registry loader: {exc}', file=sys.stderr)
        return 1

    root = repo_root()
    config_dir = resolve_mdformat_config_dir(root)
    try:
        guide_path = _resolve_policy_appendix_path(root)
    except FileNotFoundError as exc:
        emit_line(
            f'ERROR: {exc}',
            file=sys.stderr,
        )
        return 1

    try:
        registry = load_policy_registry()
    except (OSError, TypeError, ValueError) as exc:
        emit_line(f'ERROR: failed to load policy registry: {exc}', file=sys.stderr)
        return 1

    table = _build_table(registry.keys.values())
    try:
        _update_target(guide_path, table, config_dir=config_dir)
    except ValueError as exc:
        emit_line(f'ERROR: {exc}', file=sys.stderr)
        return 1

    return 0


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
