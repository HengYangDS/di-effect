#!/usr/bin/env python
"""Sync MCP example overlays from packaged MCP templates."""

# ============================================================================
# Imports
# ============================================================================

import json
import re
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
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
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.env import TOOLS_ENV_EXAMPLE_REL_PATH
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
PKGDATA_MCP_DIR = Path('packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp')
TOOLS_MCP_DIR = Path('tools/mcp')
DOCS_SHARED_FILE = 'mcp.docs.shared.json'
MEMORY_BASE_SHARED_FILE = 'mcp.memory-base.shared.json'
MEMORY_SHARED_FILE = 'mcp.memory.shared.json'
DOCS_MEMORY_LEGACY_EXAMPLE = 'mcp.docs-memory.shared.example.json'
EXAMPLE_SOURCE_GLOB = 'mcp*.json'
PLACEHOLDER_PATTERN = re.compile(r'\$\{([A-Z0-9_]+)\}')
PLACEHOLDER_SAMPLE_VALUES = {
    'REPO_ROOT': '<REPO_ROOT>',
    'MCP_PYTHON': '<MCP_PYTHON_EXECUTABLE>',
    'PATHSEP': ';',
    'REPO_PYTHONPATH': '<REPO_PYTHONPATH>',
    'SKILLS_DIR': '<REPO_ROOT>/skills',
    'MEMORY_DB_PATH': '<REPO_ROOT>/var/tools/mcp/memory/memory.db',
    'CONTEXT7_API_KEY': 'replace_with_context7_api_key',
    'GITHUB_PERSONAL_ACCESS_TOKEN': 'replace_with_github_pat',
    'DATABASE_URL': 'postgresql://localhost:5432/ai_memory',
    'REDIS_URL': 'redis://localhost:6379/0',
    'DI_EFFECT_IT_MYSQL_CONNECTION_STRING': 'mysql:3306/app_db',
    'DI_EFFECT_IT_MYSQL_USER': 'user',
    'DI_EFFECT_IT_MYSQL_PASSWORD': '__SET_ME__',
    'DI_EFFECT_IT_MSSQL_SERVER_NAME': 'mssql,1433',
    'DI_EFFECT_IT_MSSQL_DATABASE_NAME': 'db',
    'DI_EFFECT_IT_MSSQL_SQL_AUTH_MODE': 'sql',
    'DI_EFFECT_IT_MSSQL_USERNAME': 'user',
    'DI_EFFECT_IT_MSSQL_PASSWORD': '__SET_ME__',
    'DI_EFFECT_IT_DUCKDB_PATH': '<REPO_ROOT>/var/data/duckdb/warehouse.duckdb',
    'MOTHERDUCK_TOKEN': 'replace_with_motherduck_token',
    'YOUTRACK_MCP_URL': 'http://localhost:8081/mcp',
    'YOUTRACK_MCP_AUTH_HEADER': 'Bearer replace_with_youtrack_token',
}

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Sync tools/mcp example overlays from pkgdata/mcp.', add_completion=False)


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
    """Discover all packaged MCP JSON templates that should emit examples.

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
    """Sync all configured MCP example overlays."""
    legacy_stale, legacy_updated = _sync_legacy_docs_memory_example(
        root,
        check=check,
        sample_values=sample_values,
    )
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
        if legacy_stale or stale_targets:
            if legacy_stale:
                emit_line('Legacy docs-memory overlay is out of date.')
            emit_line('MCP example overlays are out of date. Run scripts/sync/sync_mcp_examples.py')
            if legacy_stale:
                emit_line(f'- {legacy_stale}')
            for target_path in stale_targets:
                emit_line(f'- {target_path}')
            return 1
        emit_line('MCP example overlays are up to date.')
        return 0

    if legacy_updated:
        emit_line(f'Updated legacy docs-memory example: {legacy_updated}')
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


def _sync_legacy_docs_memory_example(
    root: Path,
    *,
    check: bool,
    sample_values: Dict[str, str],
) -> tuple:
    """Sync legacy docs-memory example from docs+memory segments."""
    docs_path = (root / PKGDATA_MCP_DIR / DOCS_SHARED_FILE).resolve()
    memory_base_path = (root / PKGDATA_MCP_DIR / MEMORY_BASE_SHARED_FILE).resolve()
    memory_path = (root / PKGDATA_MCP_DIR / MEMORY_SHARED_FILE).resolve()
    legacy_path = (root / TOOLS_MCP_DIR / DOCS_MEMORY_LEGACY_EXAMPLE).resolve()

    docs_payload = _read_json_payload(docs_path)
    memory_base_payload = _read_json_payload(memory_base_path)
    memory_payload = _read_json_payload(memory_path)
    legacy_payload = _build_legacy_docs_memory_payload(
        docs_payload,
        memory_base_payload,
        memory_payload,
        as_example=True,
    )
    rendered = _render_example_payload(
        payload=legacy_payload,
        source_ref=(
            f'{PKGDATA_MCP_DIR.as_posix()}/{DOCS_SHARED_FILE} + '
            f'{PKGDATA_MCP_DIR.as_posix()}/{MEMORY_BASE_SHARED_FILE} + '
            f'{PKGDATA_MCP_DIR.as_posix()}/{MEMORY_SHARED_FILE}'
        ),
        sample_values=sample_values,
    )
    current = _read_optional_text(legacy_path)
    if current == rendered:
        return (None, None)
    if check:
        return (legacy_path, None)
    legacy_path.parent.mkdir(parents=True, exist_ok=True)
    write_text(legacy_path, rendered, encoding='utf-8', newline='\n')
    return (None, legacy_path)


def _build_legacy_docs_memory_payload(
    docs_payload: Dict[str, object],
    memory_base_payload: Dict[str, object],
    memory_payload: Dict[str, object],
    *,
    as_example: bool,
) -> Dict[str, object]:
    """Build legacy docs-memory payload from docs+memory segment payloads."""
    docs_servers = _extract_server_map(docs_payload, DOCS_SHARED_FILE)
    memory_base_servers = _extract_server_map(memory_base_payload, MEMORY_BASE_SHARED_FILE)
    memory_servers = _extract_server_map(memory_payload, MEMORY_SHARED_FILE)
    merged_servers: Dict[str, object] = {}
    merged_servers.update(docs_servers)
    merged_servers.update(memory_base_servers)
    merged_servers.update(memory_servers)
    comment = (
        'Legacy docs+memory combined overlay example (generated from docs+memory segment sources).'
        if as_example
        else 'Legacy docs+memory combined overlay (generated from docs+memory segment sources).'
    )
    return {
        '_comment': comment,
        'mcpServers': merged_servers,
    }


def _render_example_text(source_path: Path, source_name: str, sample_values: Dict[str, str]) -> str:
    """Render one example payload from a source MCP payload."""
    payload = json.loads(read_text(source_path, encoding='utf-8-sig'))
    if not isinstance(payload, dict):
        raise TypeError(f'MCP source payload must be object: {source_path}')
    return _render_example_payload(
        payload=payload,
        source_ref=f'{PKGDATA_MCP_DIR.as_posix()}/{source_name}',
        sample_values=sample_values,
    )


def _render_example_payload(
    *,
    payload: Dict[str, object],
    source_ref: str,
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
    rendered_payload['_comment'] = (
        f'{prefix}{suffix} Edit pkgdata source and run scripts/sync/sync_mcp_examples.py.'
    )

    return f'{json.dumps(rendered_payload, indent=2, ensure_ascii=True)}\n'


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

    def _replace(match: re.Match) -> str:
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


def _read_json_payload(path: Path) -> Dict[str, object]:
    """Read one JSON object payload from disk."""
    payload = json.loads(read_text(path, encoding='utf-8-sig'))
    if not isinstance(payload, dict):
        raise TypeError(f'MCP payload must be object: {path}')
    return payload


def _extract_server_map(payload: Dict[str, object], source_name: str) -> Dict[str, object]:
    """Extract mcpServers object from one payload."""
    servers = payload.get('mcpServers')
    if not isinstance(servers, dict):
        raise TypeError(f'mcpServers must be object in {source_name}')
    return servers


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
