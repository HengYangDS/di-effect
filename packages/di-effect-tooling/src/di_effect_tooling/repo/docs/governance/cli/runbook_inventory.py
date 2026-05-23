"""Sync the runbook CLI inventory block.

Responsibility: refresh the tracked runbook command inventory from canonical CLI metadata.
Usage: invoke via ``di-effect docs inventory sync``.
Boundary: inventory rendering, cache management, and runbook updates only.
"""

# ============================================================================
# Imports
# ============================================================================

import os
import sys
import time
from pathlib import Path
from typing import Protocol

import di_effect_tooling.cli.metadata.inventory.build as inventory_build
import di_effect_tooling.cli.metadata.inventory.cache as inventory_cache
import di_effect_tooling.cli.metadata.inventory.discovery as inventory_discovery
import di_effect_tooling.cli.metadata.inventory.docstrings as inventory_docstrings
import di_effect_tooling.cli.metadata.inventory.modules as inventory_modules
import di_effect_tooling.repo.runtime.command_plane_registry.catalog as command_plane_catalog
from di_effect_core.runtime.fingerprints.content import fingerprint_tokens
from di_effect_core.runtime.fingerprints.filesystem_content import append_path_content_tokens
from di_effect_core.runtime.fingerprints.filesystem_content import path_content_token
from di_effect_core.runtime.fingerprints.filesystem_paths import fingerprint_path_label
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.reporting.checks.result.cache import run_fingerprint_check
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime_support.cache import CACHE_PATH_OPTION
from di_effect_tooling.cli.runtime_support.cache import cache_option
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.contracts.surface import check_option
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.docs.runtime.mdformat import format_strict_markdown
from di_effect_tooling.docs.runtime.mdformat import resolve_mdformat_config_dir
from di_effect_tooling.repo.docs.governance.runbook_registry import (
    RUNBOOK_CLI_INVENTORY_END_MARKER as END_MARKER,
)
from di_effect_tooling.repo.docs.governance.runbook_registry import (
    RUNBOOK_CLI_INVENTORY_START_MARKER as START_MARKER,
)
from di_effect_tooling.repo.docs.governance.runbook_registry import (
    resolve_runbook_registry as resolve_shared_runbook_registry,
)
from di_effect_tooling.repo.layout.packages import CLI_PACKAGE
from di_effect_tooling.repo.paths.packages import package_module_path
from di_effect_tooling.repo.runtime.artifacts.sync import text_artifact_projection
from di_effect_tooling.repo.runtime.command_plane_registry.manifest import (
    iter_cli_command_plane_registry_payload_paths,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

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
    check: bool = check_option(
        default=DEFAULT_CHECK,
        help_text='Check without writing updates.',
    ),
    cache: bool | None = cache_option(
        'Use cache to skip inventory sync when inputs are unchanged.',
    ),
    cache_path: str | None = CACHE_PATH_OPTION,
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Sync the CLI inventory block in the runbook registry."""
    return run_local_prepared_command(
        locals(),
        runner=_run,
    )


# ============================================================================
# Private Helpers
# ============================================================================


class _RunbookInventoryArgs(Protocol):
    cache: bool | None
    cache_path: str | None
    check: bool


def _escape_cell(value: str) -> str:
    return str(value or '').replace('|', '\\|')


def _render_source_cell(*, root: Path, runbook: Path, source: str) -> str:
    target = root / source
    if not target.exists():
        return f'`{_escape_cell(source)}`'
    relative = os.path.relpath(target, start=runbook.parent)
    href = Path(relative).as_posix()
    label = _escape_cell(source)
    return f'[`{label}`]({href})'


def _build_table(*, runbook: Path) -> list[str]:
    root = repo_root()
    entries = inventory_build.build_cli_inventory(root)
    lines = [
        '| Command | Purpose | Example | Source |',
        '| --- | --- | --- | --- |',
    ]
    for entry in entries:
        command = f'`{_escape_cell(entry.command)}`'
        purpose = _escape_cell(entry.purpose or '')
        example = f'`{_escape_cell(entry.example or entry.command)}`'
        source = _render_source_cell(root=root, runbook=runbook, source=entry.source)
        lines.append(f'| {command} | {purpose} | {example} | {source} |')
    return lines


def _build_formatted_table(*, path: Path, config_dir: Path | None) -> list[str]:
    table_lines = _build_table(runbook=path)
    block = '\n'.join(table_lines) + '\n'
    try:
        return format_strict_markdown(path, block, config_dir=config_dir).splitlines()
    except RuntimeError as exc:
        if 'mdformat runtime is unavailable' not in str(exc):
            raise
        return table_lines


def _replace_block(lines: list[str], start: str, end: str, block_lines: list[str]) -> list[str]:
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


def _cache_key() -> str:
    return 'cli_inventory'


def _timing_enabled() -> bool:
    raw = os.environ.get(TIMING_ENV)
    if raw is None:
        return False
    return raw.strip().lower() in {'1', 'true', 'yes', 'y', 'on'}


def _emit_timing(*, enabled: bool, label: str, started: float) -> None:
    if not enabled:
        return
    elapsed = time.monotonic() - started
    emit_line(f'CLI inventory timing: {label}={elapsed:.2f}s')


def _source_token(root: Path) -> str | None:
    return path_content_token(Path(__file__), root=root)


def _collect_cli_sources(root: Path) -> list[Path]:
    entries: list[Path] = []
    seen = set()
    for path in inventory_discovery.iter_cli_command_sources(root):
        if inventory_discovery.is_noncanonical_cli_surface(path):
            continue
        candidate_paths = (
            path.resolve(),
            inventory_discovery.canonical_cli_inventory_source(path).resolve(),
            inventory_discovery.canonical_cli_docstring_source(path).resolve(),
        )
        for resolved in candidate_paths:
            if resolved in seen:
                continue
            seen.add(resolved)
            entries.append(resolved)
    for path in inventory_modules.iter_cli_module_paths(root):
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


def _compute_fingerprint(  # noqa: C901
    root: Path, runbook: Path, config_dir: Path | None
) -> str | None:
    tokens = [f'version:{CACHE_VERSION}']
    source_token = _source_token(root)
    if source_token:
        tokens.append(f'source:{source_token}')
    inventory_module_paths = [
        Path(command_plane_catalog.__file__).resolve(),
        Path(inventory_build.__file__).resolve(),
        Path(inventory_cache.__file__).resolve(),
        Path(inventory_discovery.__file__).resolve(),
        Path(inventory_docstrings.__file__).resolve(),
        Path(inventory_modules.__file__).resolve(),
    ]
    if not append_path_content_tokens(tokens, inventory_module_paths, root=root):
        return None
    if not append_path_content_tokens(
        tokens,
        iter_cli_command_plane_registry_payload_paths(),
        root=root,
    ):
        return None

    if config_dir:
        for name in ('mdformat.toml', '.mdformat.toml'):
            config_path = config_dir / name
            if not config_path.exists():
                continue
            if not append_path_content_tokens(tokens, [config_path], root=root):
                return None
            break
    tokens.append(f'runbook:{fingerprint_path_label(runbook, root=root)}')
    if not append_path_content_tokens(tokens, [runbook.resolve()], root=root):
        return None

    docstring_tokens = inventory_docstrings.collect_cli_docstring_fingerprints(root)
    if docstring_tokens is not None:
        tokens.extend(sorted(docstring_tokens))
        return fingerprint_tokens(tokens)

    sources = _collect_cli_sources(root)
    if not append_path_content_tokens(tokens, sorted(sources), root=root):
        return None
    return fingerprint_tokens(tokens)


def _timed_fingerprint(
    root: Path,
    runbook: Path,
    config_dir: Path | None,
    *,
    timing_enabled: bool,
) -> str | None:
    started = time.monotonic()
    fingerprint = _compute_fingerprint(root, runbook, config_dir)
    _emit_timing(enabled=timing_enabled, label='fingerprint', started=started)
    return fingerprint


def _render_updated_runbook(*, content: str, runbook: Path, config_dir: Path | None) -> str:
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
    return updated


def _run(args: _RunbookInventoryArgs) -> int:
    root = repo_root()
    config_dir = resolve_mdformat_config_dir(root)
    runbook = resolve_shared_runbook_registry(root)
    if not runbook.exists():
        emit_line('Runbook registry not found.', file=sys.stderr)
        return 2
    timing_enabled = _timing_enabled()
    return run_fingerprint_check(
        title='CLI inventory',
        root=root,
        cache_env=CACHE_ENV,
        cache_path_env=CACHE_PATH_ENV,
        default_path=DEFAULT_CACHE_PATH,
        cache_version=CACHE_VERSION,
        cache_key=_cache_key(),
        fingerprint_provider=lambda: _timed_fingerprint(
            root,
            runbook,
            config_dir,
            timing_enabled=timing_enabled,
        ),
        value=args.cache,
        path_value=args.cache_path,
        check_version=False,
        run_check=lambda _cache_state: _run_inventory_sync(
            args,
            runbook=runbook,
            config_dir=config_dir,
            timing_enabled=timing_enabled,
        ),
        emit_skip=lambda _title, **_kwargs: emit_line('CLI inventory cache hit; skipping.'),
    )


def _run_inventory_sync(
    args: _RunbookInventoryArgs,
    *,
    runbook: Path,
    config_dir: Path | None,
    timing_enabled: bool,
) -> int:
    content = read_text(runbook, encoding='utf-8')
    started = time.monotonic()
    updated = _render_updated_runbook(content=content, runbook=runbook, config_dir=config_dir)
    _emit_timing(enabled=timing_enabled, label='render', started=started)
    projection = text_artifact_projection(Path(), runbook, updated)
    if not projection.is_mismatched():
        emit_line('CLI inventory already up to date.')
        return 0
    if args.check:
        emit_line('CLI inventory is out of date. Run di-effect docs inventory sync')
        return 1
    projection.write()
    emit_line('Updated CLI inventory in runbook registry.')
    return 0


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
