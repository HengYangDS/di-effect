#!/usr/bin/env python
"""Migrate legacy ACP-2 agent config JSON files to TOML."""

# ============================================================================
# Imports
# ============================================================================

import json
import math
import re
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from typing import Dict
from typing import Iterable
from typing import List
from typing import Mapping
from typing import Optional
from typing import Tuple

from di_effect_cli.output import emit_line
from di_effect_cli.runtime import run_app
from di_effect_cli.runtime import typer
from di_effect_compat.toml import tomllib
from di_effect_core.exceptions.config import ConfigError
from di_effect_stdlib.config.loaders.files import load_json_file
from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text
from scripts._shared._bootstrap import bootstrap_script
from scripts._shared._config import CONFIG_OPTION
from scripts._shared._config import CONFIG_SECTION_OPTION
from scripts._shared._config import LOG_JSON_OPTION
from scripts._shared._config import apply_cli_options
from scripts._shared._script_utils import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
REPO_ROOT = repo_root()

DEFAULT_SOURCE_DIR = REPO_ROOT / '.config' / 'agents'
DEFAULT_DEST_DIR = REPO_ROOT / '.config' / 'tooling' / 'agents'

LEGACY_MAP: Tuple[Tuple[str, str], ...] = (
    ('score.json', 'score.toml'),
    ('git.json', 'git.toml'),
)

_BARE_KEY_RE = re.compile(r'^[A-Za-z0-9_-]+$')

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Migrate legacy ACP-2 agent config JSON files to TOML.',
    add_completion=False,
)

SOURCE_OPTION = typer.Option(
    DEFAULT_SOURCE_DIR,
    '--source',
    help='Legacy config directory (JSON).',
)
DEST_OPTION = typer.Option(
    DEFAULT_DEST_DIR,
    '--dest',
    help='Destination config directory (TOML).',
)
CHECK_OPTION = typer.Option(False, '--check', help='Check only; do not write changes.')
OVERWRITE_OPTION = typer.Option(False, '--overwrite', help='Overwrite existing TOML files.')
KEEP_SOURCE_OPTION = typer.Option(
    False,
    '--keep-source',
    help='Keep legacy JSON files after migration.',
)


@app.command()
def run(
    ctx: typer.Context,
    source: Path = SOURCE_OPTION,
    dest: Path = DEST_OPTION,
    check: bool = CHECK_OPTION,
    overwrite: bool = OVERWRITE_OPTION,
    keep_source: bool = KEEP_SOURCE_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    args = SimpleNamespace(
        source=source,
        dest=dest,
        check=check,
        overwrite=overwrite,
        keep_source=keep_source,
    )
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


def _run(args: SimpleNamespace) -> int:  # noqa: C901, PLR0912
    source_dir = args.source
    dest_dir = args.dest

    if not source_dir.exists():
        emit_line(f'Legacy agent config directory not found: {source_dir}')
        return 0

    dest_dir.mkdir(parents=True, exist_ok=True)
    results: List[Dict[str, str]] = []
    errors: List[str] = []

    handled = {name for name, _ in LEGACY_MAP}
    legacy_files = sorted(source_dir.glob('*.json'))

    for filename, target in LEGACY_MAP:
        src_path = source_dir / filename
        if not src_path.exists():
            continue
        dest_path = dest_dir / target
        try:
            data = load_json_file(str(src_path))
        except ConfigError as exc:
            errors.append(str(exc))
            continue
        try:
            toml_text = _render_toml(data)
            _validate_toml(toml_text, src_path)
        except (TypeError, ValueError) as exc:
            errors.append(f'{src_path}: {exc}')
            continue

        if dest_path.exists():
            existing = read_text(dest_path, encoding='utf-8')
            if existing == toml_text:
                results.append({'path': str(dest_path), 'status': 'already-migrated'})
            elif args.overwrite:
                if not args.check:
                    write_text(dest_path, toml_text, encoding='utf-8', newline='\n')
                results.append({'path': str(dest_path), 'status': 'overwritten'})
            else:
                results.append({'path': str(dest_path), 'status': 'conflict'})
        else:
            if not args.check:
                write_text(dest_path, toml_text, encoding='utf-8', newline='\n', ensure_parent=True)
            results.append({'path': str(dest_path), 'status': 'created'})

        if not args.check and not args.keep_source and src_path.exists():
            src_path.unlink()

    unknown = [path for path in legacy_files if path.name not in handled]
    for path in unknown:
        results.append({'path': str(path), 'status': 'unknown'})

    for entry in results:
        emit_line(f'{entry["status"]}: {entry["path"]}')

    if unknown:
        emit_line('Unknown legacy JSON configs detected; review and migrate manually.')

    if errors:
        for message in errors:
            emit_line(f'error: {message}')
        return 1

    if args.check:
        pending = {'created', 'overwritten', 'conflict'}
        has_pending = any(entry['status'] in pending for entry in results)
        if has_pending or unknown:
            emit_line('Legacy config migration required. Run without --check to apply.')
            return 1

    if results:
        emit_line('Legacy config migration complete.')
    else:
        emit_line('No legacy agent configs found.')
    return 0


def _render_toml(data: Mapping[str, Any]) -> str:
    """Render a TOML document from a mapping."""
    if not isinstance(data, Mapping):
        raise TypeError('Config must be a mapping.')
    lines: List[str] = []
    tables: List[Tuple[Tuple[str, ...], Mapping[str, Any]]] = []

    for key, value in data.items():
        if isinstance(value, Mapping):
            tables.append(((str(key),), value))
        else:
            lines.append(_render_kv(key, value))

    for table_key, table_value in tables:
        if lines:
            lines.append('')
        lines.extend(_render_table(table_key, table_value))

    return '\n'.join(lines).rstrip() + '\n'


def _validate_toml(text: str, source: Path) -> None:
    try:
        payload = tomllib.loads(text)
    except Exception as exc:
        message = f'TOML validation failed: {exc}'
        raise ValueError(message) from exc
    if not isinstance(payload, dict):
        message = f'TOML root must be a mapping for {source}.'
        raise TypeError(message)


def _render_table(path: Tuple[str, ...], data: Mapping[str, Any]) -> List[str]:
    lines: List[str] = []
    nested: List[Tuple[Tuple[str, ...], Mapping[str, Any]]] = []
    table_name = '.'.join(_render_key(segment) for segment in path)
    lines.append(f'[{table_name}]')
    for key, value in data.items():
        if isinstance(value, Mapping):
            nested.append(((*path, str(key)), value))
        else:
            lines.append(_render_kv(key, value))
    for nested_path, nested_value in nested:
        lines.append('')
        lines.extend(_render_table(nested_path, nested_value))
    return lines


def _render_kv(key: Any, value: Any) -> str:
    return '{0} = {1}'.format(_render_key(key), _render_value(value))


def _render_key(key: Any) -> str:
    key_str = str(key)
    if _BARE_KEY_RE.match(key_str):
        return key_str
    return json.dumps(key_str, ensure_ascii=True)


def _render_value(value: Any) -> str:  # noqa: C901
    if isinstance(value, bool):
        return 'true' if value else 'false'
    if isinstance(value, int) and not isinstance(value, bool):
        return str(value)
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError('Floating point values must be finite.')
        return repr(value)
    if isinstance(value, str):
        return json.dumps(value, ensure_ascii=True)
    if isinstance(value, Mapping):
        raise TypeError('Nested tables must be handled separately.')
    if isinstance(value, Iterable):
        items = []
        for item in value:
            if isinstance(item, Mapping):
                raise TypeError('Array of tables is not supported.')
            items.append(_render_value(item))
        return '[{0}]'.format(', '.join(items))
    if value is None:
        raise ValueError('null values are not supported in TOML.')
    message = 'Unsupported value type: {0}'.format(type(value))
    raise ValueError(message)


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
