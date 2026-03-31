"""Sync CLI inventory block in the runbook registry."""

# ============================================================================
# Imports
# ============================================================================

import hashlib
import os
import sys
import time
from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional

import di_effect_tooling.cli.inventory as cli_inventory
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
from di_effect_tooling.repo.layout import CLI_PACKAGE
from di_effect_tooling.repo.packages import package_module_path
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.repo.runbook_registry_inventory import (
    RUNBOOK_CLI_INVENTORY_END_MARKER as END_MARKER,
)
from di_effect_tooling.repo.runbook_registry_inventory import (
    RUNBOOK_CLI_INVENTORY_START_MARKER as START_MARKER,
)
from di_effect_tooling.repo.runbook_registry_inventory import (
    resolve_runbook_registry as _resolve_shared_runbook_registry,
)
from di_effect_tooling.workflow.cache import load_cache_entries
from di_effect_tooling.workflow.cache import resolve_cache_enabled
from di_effect_tooling.workflow.cache import resolve_cache_path
from di_effect_tooling.workflow.cache import save_cache_entries

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

CACHE_ENV = 'DI_EFFECT_CLI_INVENTORY_CACHE'
CACHE_PATH_ENV = 'DI_EFFECT_CLI_INVENTORY_CACHE_PATH'
CACHE_VERSION = 1
DEFAULT_CACHE_PATH = Path('var/cache/cli_inventory.json')
TIMING_ENV = 'DI_EFFECT_CLI_INVENTORY_TIMING'
DEFAULT_CHECK = False

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Sync CLI inventory block in the runbook registry.', add_completion=False)


@app.command()
def run(
    ctx: typer.Context,
    *,
    check: bool = typer.Option(
        DEFAULT_CHECK,
        '--check',
        help='Check without writing updates.',
    ),
    cache: Optional[bool] = typer.Option(
        None,
        '--cache/--no-cache',
        help='Use cache to skip inventory sync when inputs are unchanged.',
    ),
    cache_path: Optional[str] = typer.Option(
        None,
        '--cache-path',
        help='Cache file path override.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Sync the CLI inventory block in the runbook registry."""
    args = SimpleNamespace(check=check, cache=cache, cache_path=cache_path)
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


def _render_source_cell(*, root: Path, runbook: Path, source: str) -> str:
    """Render one source cell as a repo-relative markdown link when possible."""
    target = root / source
    if not target.exists():
        return f'`{_escape_cell(source)}`'
    relative = os.path.relpath(target, start=runbook.parent)
    href = Path(relative).as_posix()
    label = _escape_cell(source)
    return f'[`{label}`]({href})'


def _build_table(*, runbook: Path) -> List[str]:
    """Build table."""
    root = repo_root()
    entries = cli_inventory.build_cli_inventory(root)
    lines = [
        '| Command | Purpose | Source |',
        '| --- | --- | --- |',
    ]
    for entry in entries:
        command = f'`{_escape_cell(entry.command)}`'
        purpose = _escape_cell(entry.purpose or '')
        source = _render_source_cell(root=root, runbook=runbook, source=entry.source)
        lines.append(f'| {command} | {purpose} | {source} |')
    return lines


def _build_formatted_table(*, path: Path, config_dir: Optional[Path]) -> List[str]:
    """Build the inventory table and format only that block."""
    block = '\n'.join(_build_table(runbook=path)) + '\n'
    return format_markdown(path, block, config_dir=config_dir).splitlines()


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
    leading_padding = []
    trailing_padding = []
    if start_idx + 1 < end_idx and lines[start_idx + 1].strip() == '':
        leading_padding.append(lines[start_idx + 1])
    if end_idx - 1 > start_idx and lines[end_idx - 1].strip() == '':
        trailing_padding.append(lines[end_idx - 1])
    replacement = leading_padding + block_lines + trailing_padding
    return lines[: start_idx + 1] + replacement + lines[end_idx:]


def _resolve_cache_enabled(*, value: Optional[bool]) -> bool:
    """Resolve cache enablement from CLI/env defaults."""
    return resolve_cache_enabled(value=value, env_name=CACHE_ENV, default=False)


def _resolve_cache_path(root: Path, value: Optional[str]) -> Path:
    """Resolve the cache path from CLI/env defaults."""
    return resolve_cache_path(
        root=root,
        value=value,
        env_name=CACHE_PATH_ENV,
        default_path=DEFAULT_CACHE_PATH,
    )


def _cache_key() -> str:
    """Return the cache entry key for this sync."""
    return 'cli_inventory'


def _timing_enabled() -> bool:
    """Return True when timing output is enabled."""
    raw = os.environ.get(TIMING_ENV)
    if raw is None:
        return False
    return raw.strip().lower() in {'1', 'true', 'yes', 'y', 'on'}


def _emit_timing(*, enabled: bool, label: str, started: float) -> None:
    """Emit timing output for a labeled step."""
    if not enabled:
        return
    elapsed = time.monotonic() - started
    emit_line('CLI inventory timing: {0}={1:.2f}s'.format(label, elapsed))


def _load_cache(path: Path) -> dict:
    """Load cache entries from disk."""
    return load_cache_entries(path)


def _save_cache(path: Path, entries: dict) -> None:
    """Persist cache entries to disk."""
    save_cache_entries(path=path, entries=entries, version=CACHE_VERSION)


def _script_token() -> Optional[str]:
    """Return a fingerprint token for this script."""
    try:
        stat = Path(__file__).resolve().stat()
    except OSError:
        return None
    return '{0}:{1}:{2}'.format(Path(__file__).resolve().as_posix(), stat.st_mtime_ns, stat.st_size)


def _append_stat_tokens(tokens: List[str], paths: List[Path]) -> bool:
    """Append stat tokens for paths, returning success."""
    for path in paths:
        try:
            stat = path.stat()
        except OSError:
            return False
        tokens.append('{0}:{1}:{2}'.format(path.as_posix(), stat.st_mtime_ns, stat.st_size))
    return True


def _collect_cli_sources(root: Path) -> List[Path]:
    """Collect CLI source files for fingerprinting."""
    entries: List[Path] = []
    seen = set()
    for path in cli_inventory.iter_cli_scripts(root):
        resolved = path.resolve()
        if resolved in seen:
            continue
        seen.add(resolved)
        entries.append(resolved)
    for path in cli_inventory.iter_cli_module_paths(root):
        resolved = path.resolve()
        if resolved in seen:
            continue
        seen.add(resolved)
        entries.append(resolved)
    doctor_path = package_module_path(CLI_PACKAGE, root) / 'doctor.py'
    if doctor_path.exists():
        resolved = doctor_path.resolve()
        if resolved not in seen:
            entries.append(resolved)
    return entries


def _resolve_runbook_registry(root: Path) -> Path:
    """Resolve the current runbook registry path with backward-compatible fallbacks."""
    return _resolve_shared_runbook_registry(root)


def _compute_fingerprint(root: Path, runbook: Path, config_dir: Optional[Path]) -> Optional[str]:  # noqa: C901
    """Compute a cache fingerprint for the CLI inventory inputs."""
    tokens = ['version:{0}'.format(CACHE_VERSION)]
    script_token = _script_token()
    if script_token:
        tokens.append('script:{0}'.format(script_token))
    cli_inventory_path = Path(cli_inventory.__file__).resolve()
    if not _append_stat_tokens(tokens, [cli_inventory_path]):
        return None

    if config_dir:
        for name in ('mdformat.toml', '.mdformat.toml'):
            config_path = config_dir / name
            if not config_path.exists():
                continue
            if not _append_stat_tokens(tokens, [config_path]):
                return None
            break
    tokens.append('runbook:{0}'.format(runbook.resolve().as_posix()))
    if not _append_stat_tokens(tokens, [runbook.resolve()]):
        return None

    docstring_tokens = cli_inventory.collect_cli_docstring_fingerprints(root)
    if docstring_tokens is not None:
        tokens.extend(sorted(docstring_tokens))
        return hashlib.sha256('\n'.join(tokens).encode('utf-8')).hexdigest()

    sources = _collect_cli_sources(root)
    if not _append_stat_tokens(tokens, sorted(sources)):
        return None
    return hashlib.sha256('\n'.join(tokens).encode('utf-8')).hexdigest()


def _maybe_update_cache(
    root: Path,
    runbook: Path,
    config_dir: Optional[Path],
    cache_path: Optional[Path],
    cache_entries: Optional[dict],
) -> None:
    """Update cache entries if a fingerprint is available."""
    if cache_path is None or cache_entries is None:
        return
    fingerprint = _compute_fingerprint(root, runbook, config_dir)
    if not fingerprint:
        return
    cache_entries[_cache_key()] = {'fingerprint': fingerprint}
    _save_cache(cache_path, cache_entries)


def _render_updated_runbook(*, content: str, runbook: Path, config_dir: Optional[Path]) -> str:
    """Render the runbook with a refreshed CLI inventory and canonical formatting."""
    lines = content.splitlines()
    updated_lines = _replace_block(
        lines,
        START_MARKER,
        END_MARKER,
        _build_formatted_table(path=runbook, config_dir=config_dir),
    )
    updated = '\n'.join(updated_lines)
    if content.endswith('\n'):
        updated += '\n'
    return format_markdown(runbook, updated, config_dir=config_dir)


def _run(args) -> int:  # noqa: C901
    """Execute the CLI inventory sync."""
    root = repo_root()
    config_dir = resolve_mdformat_config_dir(root)
    runbook = _resolve_runbook_registry(root)
    if not runbook.exists():
        emit_line('Runbook registry not found.', file=sys.stderr)
        return 2
    timing_enabled = _timing_enabled()
    cache_enabled = _resolve_cache_enabled(value=args.cache)
    cache_path = _resolve_cache_path(root, args.cache_path) if cache_enabled else None
    cache_entries = _load_cache(cache_path) if cache_enabled and cache_path else None
    if cache_enabled and cache_entries is not None:
        started = time.monotonic()
        fingerprint = _compute_fingerprint(root, runbook, config_dir)
        _emit_timing(enabled=timing_enabled, label='fingerprint', started=started)
        if fingerprint:
            cached = cache_entries.get(_cache_key(), {})
            if cached.get('fingerprint') == fingerprint:
                emit_line('CLI inventory cache hit; skipping.')
                return 0

    content = read_text(runbook, encoding='utf-8-sig')
    started = time.monotonic()
    updated = _render_updated_runbook(content=content, runbook=runbook, config_dir=config_dir)
    _emit_timing(enabled=timing_enabled, label='render', started=started)
    if updated == content:
        emit_line('CLI inventory already up to date.')
        _maybe_update_cache(root, runbook, config_dir, cache_path, cache_entries)
        return 0
    if args.check:
        emit_line('CLI inventory is out of date. Run python -m scripts.sync.sync_cli_inventory')
        return 1
    write_text(runbook, updated, encoding='utf-8', newline='\n')
    emit_line('Updated CLI inventory in runbook registry.')
    _maybe_update_cache(root, runbook, config_dir, cache_path, cache_entries)
    return 0


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
