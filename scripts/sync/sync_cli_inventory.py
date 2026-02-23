"""Sync CLI inventory block in the runbook registry."""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional

from scripts._shared._bootstrap import bootstrap_script
from scripts._shared._cli_inventory import build_cli_inventory
from scripts._shared._config import CONFIG_OPTION
from scripts._shared._config import CONFIG_SECTION_OPTION
from scripts._shared._config import LOG_JSON_OPTION
from scripts._shared._config import apply_cli_options
from scripts._shared._logging import emit_line
from scripts._shared._mdformat_utils import format_markdown
from scripts._shared._mdformat_utils import resolve_mdformat_config_dir
from scripts._shared._script_utils import repo_root
from scripts._shared._text_io import read_text
from scripts._shared._text_io import write_text
from scripts._shared._typer import run_app
from scripts._shared._typer import typer

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

START_MARKER = '<!-- CLI-INVENTORY:START -->'
END_MARKER = '<!-- CLI-INVENTORY:END -->'

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Sync CLI inventory block in the runbook registry.', add_completion=False)


@app.command()
def run(
    ctx: typer.Context,
    check: bool = typer.Option(False, '--check', help='Check without writing updates.'),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    args = SimpleNamespace(check=check)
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


def _escape_cell(value: str) -> str:
    """Return escape cell."""
    return value.replace('|', '\\|')


def _build_table() -> List[str]:
    """Build table."""
    root = repo_root()
    entries = build_cli_inventory(root)
    lines = [
        '| Command | Purpose | Source |',
        '| --- | --- | --- |',
    ]
    for entry in entries:
        command = f'`{_escape_cell(entry.command)}`'
        purpose = _escape_cell(entry.purpose or '')
        source = f'`{_escape_cell(entry.source)}`'
        lines.append(f'| {command} | {purpose} | {source} |')
    return lines


def _replace_block(lines: List[str], start: str, end: str, block_lines: List[str]) -> List[str]:
    """Replace block."""
    start_idx = None
    end_idx = None
    for idx, line in enumerate(lines):
        if line.strip() == start:
            start_idx = idx
            continue
        if start_idx is not None and line.strip() == end:
            end_idx = idx
            break
    if start_idx is None or end_idx is None:
        raise ValueError('CLI inventory markers not found.')
    return lines[: start_idx + 1] + block_lines + lines[end_idx:]


def _run(args) -> int:
    """Run."""
    root = repo_root()
    config_dir = resolve_mdformat_config_dir(root)
    runbook = root / 'docs' / 'ssot' / 'guides' / 'reference' / '05_RUNBOOK_REGISTRY.md'
    if not runbook.exists():
        emit_line('Runbook registry not found.', file=sys.stderr)
        return 2

    content = read_text(runbook, encoding='utf-8-sig')
    lines = content.splitlines()
    block = _build_table()
    updated_lines = _replace_block(lines, START_MARKER, END_MARKER, block)
    updated = '\n'.join(updated_lines)
    if content.endswith('\n'):
        updated += '\n'

    formatted = format_markdown(runbook, updated, config_dir=config_dir)

    if formatted == content:
        emit_line('CLI inventory already up to date.')
        return 0
    if args.check:
        emit_line('CLI inventory is out of date. Run python -m scripts.sync.sync_cli_inventory')
        return 1
    write_text(runbook, formatted, encoding='utf-8', newline='\n')
    emit_line('Updated CLI inventory in runbook registry.')
    return 0


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
