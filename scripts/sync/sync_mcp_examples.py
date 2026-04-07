#!/usr/bin/env python
"""Sync generated MCP example projections from packaged MCP materializations."""

# ============================================================================
# Imports
# ============================================================================

import json
import re
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import Match
from typing import Optional
from typing import Sequence

from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.mcp.runtime.config import load_repo_example_template_env_values
from di_effect_tooling.mcp.runtime.template_contract import MCP_TEMPLATE_EXAMPLE_SAMPLE_VALUES
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.env import TOOLS_ENV_EXAMPLE_REL_PATH as REPO_TOOLS_ENV_EXAMPLE_REL_PATH
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
PKGDATA_MCP_DIR = Path('packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp')
TOOLS_MCP_DIR = Path('tools/mcp')
TOOLS_ENV_EXAMPLE_REL_PATH = REPO_TOOLS_ENV_EXAMPLE_REL_PATH
EXAMPLE_SOURCE_GLOB = 'mcp*.json'
REMOVED_MCP_EXAMPLE_FILES = ('mcp.docs-memory.shared.example.json',)
PLACEHOLDER_PATTERN = re.compile(r'\$\{([A-Z0-9_]+)\}')
PLACEHOLDER_SAMPLE_VALUES = dict(MCP_TEMPLATE_EXAMPLE_SAMPLE_VALUES)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Sync generated tools/mcp example projections from pkgdata/mcp.',
    add_completion=False,
)


@app.command()
def run(
    ctx: typer.Context,
    check: bool = typer.Option(False, '--check', help='Check without writing changes.'),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Sync MCP example overlays.

    Args:
        ctx (typer.Context): Typer context.
        check (bool): Whether to only check drift.
        config_path (Optional[str]): Optional config path override.
        config_section (Optional[str]): Optional config section override.
        log_json (bool): Whether to emit JSON logs.

    Returns:
        int: Exit code.
    """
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


def _run(args: SimpleNamespace) -> int:
    """Run MCP example overlay sync."""
    root = repo_root()
    sample_values = _build_placeholder_sample_values(root)
    source_files = _discover_example_source_files(root)
    return _sync_examples(
        root,
        check=bool(args.check),
        source_files=source_files,
        sample_values=sample_values,
    )


def _discover_example_source_files(root: Path) -> Sequence[str]:
    """Discover all packaged MCP JSON materializations that should emit examples.

    Args:
        root (Path): Repository root.

    Returns:
        Sequence[str]: Sorted source template filenames.
    """
    source_dir = (root / PKGDATA_MCP_DIR).resolve()
    names = sorted(path.name for path in source_dir.glob(EXAMPLE_SOURCE_GLOB) if path.is_file())
    if not names:
        raise SystemExit(f'No MCP template sources found under {source_dir}')
    return tuple(names)


def _sync_examples(
    root: Path,
    *,
    check: bool,
    source_files: Sequence[str],
    sample_values: Dict[str, str],
) -> int:
    """Sync all configured MCP example projections."""
    removed_stale_targets = []
    removed_targets = []
    for removed_name in REMOVED_MCP_EXAMPLE_FILES:
        target_path = (root / TOOLS_MCP_DIR / removed_name).resolve()
        if not target_path.exists():
            continue
        if check:
            removed_stale_targets.append(target_path)
            continue
        target_path.unlink()
        removed_targets.append(target_path)
    stale_targets = []
    updated_targets = []

    for source_name in source_files:
        source_path = (root / PKGDATA_MCP_DIR / source_name).resolve()
        target_path = (root / _resolve_example_target_path(source_name)).resolve()
        rendered = _render_example_text(source_path, source_name, sample_values)
        current = _read_optional_text(target_path)
        if current == rendered:
            continue
        if check:
            stale_targets.append(target_path)
            continue
        target_path.parent.mkdir(parents=True, exist_ok=True)
        write_text(target_path, rendered, encoding='utf-8', newline='\n')
        updated_targets.append(target_path)

    if check:
        if removed_stale_targets or stale_targets:
            if removed_stale_targets:
                emit_line('Removed legacy MCP example projections are still present.')
            emit_line('MCP example overlays are out of date. Run scripts/sync/sync_mcp_examples.py')
            for target_path in removed_stale_targets:
                emit_line(f'- {target_path}')
            for target_path in stale_targets:
                emit_line(f'- {target_path}')
            return 1
        emit_line('MCP example overlays are up to date.')
        return 0

    if removed_targets:
        emit_line('Removed legacy MCP example projections:')
        for target_path in removed_targets:
            emit_line(f'- {target_path}')
    if updated_targets:
        emit_line('Updated MCP example overlays:')
        for target_path in updated_targets:
            emit_line(f'- {target_path}')
    else:
        emit_line('MCP example overlays already up to date.')
    return 0


def _resolve_example_target_path(source_name: str) -> Path:
    """Resolve example target path from a source filename."""
    if not source_name.endswith('.json'):
        raise ValueError(f'Unsupported MCP source file: {source_name}')
    stem = source_name[: -len('.json')]
    return TOOLS_MCP_DIR / f'{stem}.example.json'


def _render_example_text(source_path: Path, source_name: str, sample_values: Dict[str, str]) -> str:
    """Render one example projection from a source MCP payload."""
    payload = json.loads(read_text(source_path, encoding='utf-8-sig'))
    if not isinstance(payload, dict):
        raise TypeError(f'MCP source payload must be object: {source_path}')
    return _render_example_payload(
        payload=payload,
        source_ref=f'{PKGDATA_MCP_DIR.as_posix()}/{source_name}',
        source_name=source_name,
        sample_values=sample_values,
    )


def _render_example_payload(
    *,
    payload: Dict[str, object],
    source_ref: str,
    source_name: str,
    sample_values: Dict[str, str],
) -> str:
    """Render one example payload from a source payload."""
    rendered_payload = _replace_placeholders(payload, sample_values)
    if not isinstance(rendered_payload, dict):
        raise TypeError(f'Rendered MCP payload must be object: {source_ref}')

    source_comment = rendered_payload.get('_comment')
    detail = source_comment if isinstance(source_comment, str) and source_comment.strip() else ''
    prefix = f'Generated from {source_ref}.'
    suffix = f' {detail}' if detail else ''
    rendered_payload['_comment'] = f'{prefix}{suffix} {_example_edit_hint(source_name)}'

    return f'{json.dumps(rendered_payload, indent=2, ensure_ascii=True)}\n'


def _example_edit_hint(source_name: str) -> str:
    """Return the correct upstream edit hint for one example source file."""
    if source_name.endswith('.shared.json'):
        return (
            'Edit .config/tooling/mcp/catalog.toml and run '
            'scripts/sync/sync_mcp_pkgdata.py then scripts/sync/sync_mcp_examples.py.'
        )
    return 'Edit pkgdata source and run scripts/sync/sync_mcp_examples.py.'


def _replace_placeholders(value: object, sample_values: Dict[str, str]) -> object:
    """Recursively replace ${VAR} placeholders with stable sample values."""
    if isinstance(value, dict):
        return {key: _replace_placeholders(item, sample_values) for key, item in value.items()}
    if isinstance(value, list):
        return [_replace_placeholders(item, sample_values) for item in value]
    if isinstance(value, str):
        return _replace_placeholder_string(value, sample_values)
    return value


def _replace_placeholder_string(text: str, sample_values: Dict[str, str]) -> str:
    """Replace placeholders inside one string value."""

    def _replace(match: Match[str]) -> str:
        key = match.group(1)
        return sample_values.get(key, match.group(0))

    return PLACEHOLDER_PATTERN.sub(_replace, text)


def _build_placeholder_sample_values(root: Path) -> Dict[str, str]:
    """Build stable placeholder sample values with env-template-derived overrides."""
    values = dict(PLACEHOLDER_SAMPLE_VALUES)
    try:
        env_values = load_repo_example_template_env_values(root)
    except Exception:  # noqa: BLE001 - sample rendering fallback only
        return values
    for key, value in env_values.items():
        values[key] = _normalize_example_value(value, root=root)
    return values


def _normalize_example_value(value: str, *, root: Path) -> str:
    """Normalize one env-derived example value and rewrite repo-absolute paths."""
    normalized = str(value).replace('\\', '/')
    root_prefix = str(root.resolve()).replace('\\', '/').rstrip('/')
    if normalized == root_prefix:
        return '<REPO_ROOT>'
    prefix = root_prefix + '/'
    if normalized.startswith(prefix):
        return '<REPO_ROOT>/' + normalized[len(prefix) :]
    return normalized


def _read_optional_text(path: Path) -> str:
    """Read text when the path exists, otherwise return empty content."""
    if not path.exists():
        return ''
    return read_text(path, encoding='utf-8-sig')


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
