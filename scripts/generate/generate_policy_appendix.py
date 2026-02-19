"""Generate the policy appendix table from the registry."""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Mapping
from typing import Optional

from scripts._shared._bootstrap import configure_pycache_prefix
from scripts._shared._config import CONFIG_OPTION
from scripts._shared._config import CONFIG_SECTION_OPTION
from scripts._shared._config import LOG_JSON_OPTION
from scripts._shared._config import apply_cli_options
from scripts._shared._script_utils import package_src_paths
from scripts._shared._script_utils import repo_root
from scripts._shared._typer import run_app
from scripts._shared._typer import typer

app = typer.Typer(help='Generate policy appendix table.', add_completion=False)

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))
configure_pycache_prefix(SCRIPT_ROOT)

# ============================================================================
# Helpers
# ============================================================================


@app.command()
def run(
    ctx: typer.Context,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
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


def _bootstrap_paths() -> None:
    """Internal helper for bootstrap paths."""
    root = repo_root()
    sys.path.insert(0, str(root))
    for src_path in package_src_paths(root):
        sys.path.insert(0, str(src_path))


def _format_value(value, *, quote_strings: bool) -> str:
    """Internal helper for format value."""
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
    """Internal helper for format example."""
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
    """Internal helper for replace section."""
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


def _write_text(path: Path, content: str) -> None:
    """Internal helper for write text."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', encoding='utf-8', newline='\n') as handle:
        handle.write(content)


def _has_markers(content: str) -> bool:
    """Return whether markers."""
    return '<!-- REGISTRY:BEGIN -->' in content and '<!-- REGISTRY:END -->' in content


def _update_target(path: Path, table: str) -> str:
    """Internal helper for update target."""
    content = path.read_text(encoding='utf-8')
    if not _has_markers(content):
        raise ValueError(f'registry markers missing in {path}')
    updated = _replace_section(content, table)
    if updated != content:
        _write_text(path, updated)
        print(f'Updated policy appendix in {path}')
    else:
        print(f'Policy appendix already up to date in {path}')
    return updated


def _run() -> int:
    """Internal helper for run."""
    _bootstrap_paths()
    try:
        from di_effect_data.metadata_registry.loader import load_policy_registry
    except ImportError as exc:
        print(f'ERROR: unable to import policy registry loader: {exc}', file=sys.stderr)
        return 1

    root = repo_root()
    guide_path = root / 'docs' / 'ssot' / 'guides' / 'data-platform' / '90_APPENDIX.md'
    if not guide_path.exists():
        print(
            f'ERROR: appendix not found at {guide_path}',
            file=sys.stderr,
        )
        return 1

    try:
        registry = load_policy_registry()
    except (OSError, TypeError, ValueError) as exc:
        print(f'ERROR: failed to load policy registry: {exc}', file=sys.stderr)
        return 1

    table = _build_table(registry.keys.values())
    try:
        _update_target(guide_path, table)
    except ValueError as exc:
        print(f'ERROR: {exc}', file=sys.stderr)
        return 1

    return 0


def main() -> int:
    return run_app(app)


# ============================================================================
# Main
# ============================================================================

if __name__ == '__main__':
    raise SystemExit(main())
