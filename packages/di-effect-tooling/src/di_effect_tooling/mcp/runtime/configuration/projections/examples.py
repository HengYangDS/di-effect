#!/usr/bin/env python
"""Sync generated MCP example projections from packaged MCP materializations."""

# ============================================================================
# Imports
# ============================================================================

import re
from collections.abc import Mapping as MappingABC
from pathlib import Path
from typing import Dict
from typing import List
from typing import Sequence
from typing import Tuple

from di_effect_compat.typing.dynamic import DynamicValue
from di_effect_stdlib.config.loaders.formats.json.dump import dump_json_mapping
from di_effect_stdlib.config.loaders.formats.json.load import load_json_mapping
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime_support.command import build_check_command
from di_effect_tooling.cli.runtime_support.config import prepare_cli_args  # noqa: F401
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.mcp.runtime.configuration.payload.templates import (
    load_repo_example_template_env_values,
)
from di_effect_tooling.mcp.runtime.templating.template_contract import (
    MCP_TEMPLATE_EXAMPLE_SAMPLE_VALUES,
)
from di_effect_tooling.repo.env.paths import (
    TOOLS_ENV_EXAMPLE_REL_PATH as REPO_TOOLS_ENV_EXAMPLE_REL_PATH,
)
from di_effect_tooling.repo.runtime.artifacts.sync import text_artifact_projection
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.runtime.shape import mapping_or_empty

# ============================================================================
# Types and Constants
# ============================================================================

PKGDATA_MCP_DIR = Path('packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp')
TOOLS_MCP_DIR = Path('tools/mcp')
TOOLS_ENV_EXAMPLE_REL_PATH = REPO_TOOLS_ENV_EXAMPLE_REL_PATH
EXAMPLE_SOURCE_GLOB = 'mcp*.json'
REMOVED_MCP_EXAMPLE_FILES = ('mcp.docs-memory.shared.example.json',)
PLACEHOLDER_PATTERN = re.compile(r'\$\{([A-Z0-9_]+)\}')
PLACEHOLDER_SAMPLE_VALUES = dict(MCP_TEMPLATE_EXAMPLE_SAMPLE_VALUES)

# ============================================================================
# Private Helpers
# ============================================================================


def _run(args: DynamicValue) -> int:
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
    removed_stale_targets, removed_targets = _collect_removed_targets(root, check=check)
    stale_targets, updated_targets = _sync_source_targets(
        root,
        check=check,
        source_files=source_files,
        sample_values=sample_values,
    )
    if check:
        return _report_check_results(
            removed_stale_targets=removed_stale_targets,
            stale_targets=stale_targets,
        )
    return _report_apply_results(
        removed_targets=removed_targets,
        updated_targets=updated_targets,
    )


def _collect_removed_targets(root: Path, *, check: bool) -> Tuple[List[Path], List[Path]]:
    removed_stale_targets: List[Path] = []
    removed_targets: List[Path] = []
    for removed_name in REMOVED_MCP_EXAMPLE_FILES:
        target_path = (root / TOOLS_MCP_DIR / removed_name).resolve()
        if not target_path.exists():
            continue
        if check:
            removed_stale_targets.append(target_path)
            continue
        target_path.unlink()
        removed_targets.append(target_path)
    return removed_stale_targets, removed_targets


def _sync_source_targets(
    root: Path,
    *,
    check: bool,
    source_files: Sequence[str],
    sample_values: Dict[str, str],
) -> Tuple[List[Path], List[Path]]:
    stale_targets: List[Path] = []
    updated_targets: List[Path] = []
    for source_name in source_files:
        source_path = (root / PKGDATA_MCP_DIR / source_name).resolve()
        target_path = (root / _resolve_example_target_path(source_name)).resolve()
        rendered = _render_example_text(source_path, source_name, sample_values)
        projection = text_artifact_projection(root, target_path, rendered)
        if not projection.is_mismatched():
            continue
        if check:
            stale_targets.append(target_path)
            continue
        projection.write()
        updated_targets.append(target_path)
    return stale_targets, updated_targets


def _report_check_results(
    *, removed_stale_targets: Sequence[Path], stale_targets: Sequence[Path]
) -> int:
    if removed_stale_targets or stale_targets:
        if removed_stale_targets:
            emit_line('Retired MCP example projections are still present.')
        emit_line('MCP example overlays are out of date. Run di-effect workspace mcp sync-examples')
        for target_path in removed_stale_targets:
            emit_line(f'- {target_path}')
        for target_path in stale_targets:
            emit_line(f'- {target_path}')
        return 1
    emit_line('MCP example overlays are up to date.')
    return 0


def _report_apply_results(
    *, removed_targets: Sequence[Path], updated_targets: Sequence[Path]
) -> int:
    if removed_targets:
        emit_line('Removed retired MCP example projections:')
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
    if not source_name.endswith('.json'):
        raise ValueError(f'Unsupported MCP source file: {source_name}')
    stem = source_name[: -len('.json')]
    return TOOLS_MCP_DIR / f'{stem}.example.json'


def _render_example_text(source_path: Path, source_name: str, sample_values: Dict[str, str]) -> str:
    payload = mapping_or_empty(load_json_mapping(source_path, encoding='utf-8'))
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
    rendered_value = _replace_placeholders(payload, sample_values)
    if not isinstance(rendered_value, MappingABC):
        raise TypeError(f'Rendered MCP payload must be object: {source_ref}')
    rendered_payload = mapping_or_empty(rendered_value)

    source_comment = rendered_payload.get('_comment')
    detail = source_comment if isinstance(source_comment, str) and source_comment.strip() else ''
    prefix = f'Generated from {source_ref}.'
    suffix = f' {detail}' if detail else ''
    rendered_payload['_comment'] = f'{prefix}{suffix} {_example_edit_hint(source_name)}'

    return dump_json_mapping(rendered_payload, indent=2, ensure_ascii=True, sort_keys=False) + '\n'


def _example_edit_hint(source_name: str) -> str:
    if source_name.endswith('.shared.json'):
        return (
            'Edit .config/tooling/mcp/catalog.toml and run '
            'di-effect workspace mcp sync-pkgdata then di-effect workspace mcp sync-examples.'
        )
    return 'Edit pkgdata source and run di-effect workspace mcp sync-examples.'


def _replace_placeholders(value: object, sample_values: Dict[str, str]) -> object:
    if isinstance(value, dict):
        return {key: _replace_placeholders(item, sample_values) for key, item in value.items()}
    if isinstance(value, list):
        return [_replace_placeholders(item, sample_values) for item in value]
    if isinstance(value, str):
        return _replace_placeholder_string(value, sample_values)
    return value


def _replace_placeholder_string(text: str, sample_values: Dict[str, str]) -> str:
    def _replace(match: re.Match) -> str:
        """Handle the replace helper logic."""
        key = match.group(1)
        return sample_values.get(key, match.group(0))

    return PLACEHOLDER_PATTERN.sub(_replace, text)


def _build_placeholder_sample_values(root: Path) -> Dict[str, str]:
    values = dict(PLACEHOLDER_SAMPLE_VALUES)
    env_values = load_repo_example_template_env_values(root)
    for key, value in env_values.items():
        values[key] = _normalize_example_value(value, root=root)
    return values


def _normalize_example_value(value: str, *, root: Path) -> str:
    normalized = str(value).replace('\\', '/')
    root_prefix = str(root.resolve()).replace('\\', '/').rstrip('/')
    if normalized == root_prefix:
        return '<REPO_ROOT>'
    prefix = root_prefix + '/'
    if normalized.startswith(prefix):
        return '<REPO_ROOT>/' + normalized[len(prefix) :]
    return normalized


# ============================================================================
# Module State
# ============================================================================

app, run = build_check_command(
    app_help='Sync generated tools/mcp example projections from pkgdata/mcp.',
    runner=_run,
)

# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
