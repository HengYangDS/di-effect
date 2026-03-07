"""Sync path-level internal package allowlists in internal imports policy."""

# ============================================================================
# Imports
# ============================================================================

import ast
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence
from typing import Set
from typing import Tuple

from di_effect_compat.toml import tomllib
from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix
from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.internal_imports_policy import INTERNAL_IMPORTS_POLICY_DEFAULT_PATH
from di_effect_tooling.repo.policy_loader import normalize_rel_path
from di_effect_tooling.repo.python_ast_scan import iter_import_targets
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
_PATH_ALLOWED_HEADER = '[[layers.path_allowed_packages]]'

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Sync internal imports policy path_allowed_packages blocks.',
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
    """Sync path allowlists in internal imports policy."""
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


def _normalize_path_prefix(value: str) -> str:
    """Return normalized path prefix with trailing slash."""
    token = normalize_rel_path(value)
    if not token:
        return ''
    if not token.endswith('/'):
        token += '/'
    return token


def _module_to_package(module: str) -> Optional[str]:
    """Return internal package name for module, if any."""
    if not module.startswith('di_effect_'):
        return None
    root = module.split('.', 1)[0]
    suffix = root[len('di_effect_') :]
    if not suffix:
        return None
    return 'di-effect-' + suffix.replace('_', '-')


def _extract_path_layers(payload: dict) -> List[str]:
    """Extract normalized path layer prefixes from policy payload."""
    layers = payload.get('layers')
    if not isinstance(layers, dict):
        return []
    rows = layers.get('path_layers')
    if not isinstance(rows, list):
        return []
    prefixes: List[str] = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        raw = row.get('path_prefix')
        if not isinstance(raw, str):
            continue
        prefix = _normalize_path_prefix(raw)
        if prefix:
            prefixes.append(prefix)
    return prefixes


def _extract_current_path_allowed_packages(payload: dict) -> Dict[str, Tuple[str, ...]]:
    """Extract current path-allowlist mapping from policy payload."""
    layers = payload.get('layers')
    if not isinstance(layers, dict):
        return {}
    rows = layers.get('path_allowed_packages')
    if not isinstance(rows, list):
        return {}
    parsed: Dict[str, Tuple[str, ...]] = {}
    for row in rows:
        if not isinstance(row, dict):
            continue
        raw_prefix = row.get('path_prefix')
        if not isinstance(raw_prefix, str):
            continue
        prefix = _normalize_path_prefix(raw_prefix)
        if not prefix:
            continue
        raw_packages = row.get('packages')
        if raw_packages is None:
            raw_packages = row.get('target_packages')
        if not isinstance(raw_packages, list):
            continue
        values = sorted(
            {item.strip() for item in raw_packages if isinstance(item, str) and item.strip()}
        )
        parsed[prefix] = tuple(values)
    return parsed


def _collect_imported_internal_packages(root: Path, path_prefix: str) -> Set[str]:
    """Collect imported internal packages under one path prefix."""
    base = root / path_prefix.rstrip('/')
    if not base.exists():
        return set()
    imported: Set[str] = set()
    for path in iter_repo_paths_by_suffix(base, suffixes=['.py']):
        text = read_text(path, encoding='utf-8', errors='ignore')
        try:
            tree = ast.parse(text)
        except SyntaxError:
            continue
        for target in iter_import_targets(tree):
            package = _module_to_package(target.module)
            if package is not None:
                imported.add(package)
    return imported


def _build_desired_path_allowed_packages(
    root: Path,
    path_prefixes: Sequence[str],
) -> Dict[str, Tuple[str, ...]]:
    """Build desired path-allowlist mapping from live AST imports."""
    desired: Dict[str, Tuple[str, ...]] = {}
    for path_prefix in path_prefixes:
        packages = sorted(_collect_imported_internal_packages(root, path_prefix))
        desired[path_prefix] = tuple(packages)
    return desired


def _find_path_allowed_ranges(lines: Sequence[str]) -> List[Tuple[int, int]]:
    """Return line ranges of existing path_allowed_packages blocks."""
    ranges: List[Tuple[int, int]] = []
    line_count = len(lines)
    index = 0
    while index < line_count:
        if lines[index].strip() != _PATH_ALLOWED_HEADER:
            index += 1
            continue
        start = index
        index += 1
        while index < line_count:
            stripped = lines[index].strip()
            if stripped.startswith('[') and stripped.endswith(']'):
                break
            index += 1
        ranges.append((start, index))
    return ranges


def _validate_ranges_contiguous(ranges: Sequence[Tuple[int, int]]) -> None:
    """Validate path_allowed_packages blocks are contiguous."""
    for idx in range(len(ranges) - 1):
        if ranges[idx][1] != ranges[idx + 1][0]:
            raise ValueError('path_allowed_packages blocks must be contiguous in policy file')


def _format_path_allowed_blocks(
    path_prefixes: Sequence[str],
    mapping: Dict[str, Tuple[str, ...]],
) -> List[str]:
    """Render canonical TOML blocks for path_allowed_packages."""
    lines: List[str] = []
    for idx, path_prefix in enumerate(path_prefixes):
        packages = mapping.get(path_prefix, ())
        lines.append(_PATH_ALLOWED_HEADER)
        lines.append(f'path_prefix = "{path_prefix}"')
        if packages:
            lines.append('packages = [')
            for package in packages:
                lines.append(f'  "{package}",')
            lines.append(']')
        else:
            lines.append('packages = []')
        if idx != len(path_prefixes) - 1:
            lines.append('')
    return lines


def _render_updated_policy_text(
    content: str,
    path_prefixes: Sequence[str],
    mapping: Dict[str, Tuple[str, ...]],
) -> str:
    """Return policy text with canonical path_allowed_packages blocks."""
    lines = content.splitlines()
    ranges = _find_path_allowed_ranges(lines)
    block_lines = _format_path_allowed_blocks(path_prefixes, mapping)
    if not ranges:
        if lines and lines[-1] != '':
            lines.append('')
        lines.extend(block_lines)
        return '\n'.join(lines) + '\n'

    _validate_ranges_contiguous(ranges)
    first_start = ranges[0][0]
    last_end = ranges[-1][1]

    prefix = lines[:first_start]
    suffix = lines[last_end:]
    if prefix and prefix[-1] != '':
        prefix.append('')

    updated_lines = [*prefix, *block_lines]
    if suffix:
        if updated_lines and updated_lines[-1] != '' and suffix[0] != '':
            updated_lines.append('')
        updated_lines.extend(suffix)
    return '\n'.join(updated_lines) + '\n'


def _emit_drift_report(
    current: Dict[str, Tuple[str, ...]],
    desired: Dict[str, Tuple[str, ...]],
    path_prefixes: Sequence[str],
) -> None:
    """Emit human-readable drift report for path allowlists."""
    emit_line('internal_imports policy path allowlists are out of date:')
    for path_prefix in path_prefixes:
        current_values = set(current.get(path_prefix, ()))
        desired_values = set(desired.get(path_prefix, ()))
        missing = sorted(desired_values - current_values)
        extra = sorted(current_values - desired_values)
        if not missing and not extra:
            continue
        emit_line(f'- {path_prefix}')
        if missing:
            emit_line(f'  missing packages: {", ".join(missing)}')
        if extra:
            emit_line(f'  stale packages: {", ".join(extra)}')


def _run(args: SimpleNamespace) -> int:
    """Execute sync/check flow for internal imports policy path allowlists."""
    root = repo_root()
    policy_path = root / INTERNAL_IMPORTS_POLICY_DEFAULT_PATH
    content = read_text(policy_path, encoding='utf-8')
    payload = tomllib.loads(content)
    path_prefixes = _extract_path_layers(payload)
    current = _extract_current_path_allowed_packages(payload)
    desired = _build_desired_path_allowed_packages(root, path_prefixes)

    if current == desired:
        emit_line('internal_imports policy path allowlists already up to date.')
        return 0

    if args.check:
        _emit_drift_report(current, desired, path_prefixes)
        emit_line('run scripts/sync/sync_internal_imports_policy.py to sync.')
        return 1

    updated = _render_updated_policy_text(content, path_prefixes, desired)
    write_text(policy_path, updated, encoding='utf-8', newline='\n')
    emit_line('updated internal_imports policy path allowlists.')
    return 0


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
