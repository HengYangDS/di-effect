"""Normalize redundant Mermaid inline renderer overrides in Markdown files."""

# ruff: noqa: I001

# ============================================================================
# Imports
# ============================================================================

import json
import re
from pathlib import Path
from typing import List
from typing import Optional
from typing import Tuple
from di_effect_compat.typing.dynamic import DynamicValue
from di_effect_stdlib.config.loaders.formats.json.load import load_optional_json_mapping
from di_effect_stdlib.io.paths import normalize_path
from di_effect_stdlib.io.text import read_lines
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.docs.runtime.paths import resolve_doc_paths
from di_effect_tooling.runtime.shape import mapping_or_empty
from di_effect_tooling.repo.runtime.artifacts.writing.text import write_text_path
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.cli.runtime_support.contracts.surface import check_option

# ============================================================================
# Types and Constants
# ============================================================================

FENCE_START_RE = re.compile(r'^\s*([`~]{3,})\s*mermaid(?:\s+.*)?$')
FENCE_END_RE = re.compile(r'^\s*([`~]{3,})\s*$')
INIT_RE = re.compile(r'^\s*%%\{init:\s*(\{.*\})\s*}%%\s*$')
DEFAULT_MERMAID_CONFIG = '.config/lint/markdown/mermaid.json'
VALID_RENDERERS = {'dagre', 'elk'}

# ============================================================================
# CLI
# ============================================================================

PATHS_ARGUMENT = typer.Argument(
    None,
    help='Markdown files or directories to normalize.',
)

app = typer.Typer(
    help='Normalize Mermaid redundant inline renderer overrides.',
    add_completion=False,
)


@app.command()
def run(
    ctx: typer.Context,
    check: bool = check_option(help_text='Check only; no files are modified.'),
    mermaid_config: str = typer.Option(
        DEFAULT_MERMAID_CONFIG,
        '--mermaid-config',
        help='Global Mermaid config path used to resolve the canonical renderer.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
    paths: List[Path] = PATHS_ARGUMENT,
) -> int:
    """Normalize redundant Mermaid inline renderer overrides."""
    return run_local_prepared_command(
        locals(),
        runner=_run,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _run(args: DynamicValue) -> int:
    root = repo_root()
    renderer = _read_global_renderer(
        config_path=normalize_path(Path(args.mermaid_config), root),
    )
    if renderer is None:
        emit_line('Unable to resolve Mermaid global renderer; skipping normalization.')
        return 0

    candidates = resolve_doc_paths(root, paths=args.paths or [root], repo_root=root)
    if not candidates:
        emit_line('No markdown files to normalize.')
        return 0

    changed_files = 0
    removed_overrides = 0
    for path in candidates:
        try:
            lines = read_lines(path, encoding='utf-8')
        except OSError:
            continue
        normalized, changed, removed = _normalize_lines(lines, global_renderer=renderer)
        if not changed:
            continue
        changed_files += 1
        removed_overrides += removed
        rel = path.relative_to(root)
        emit_line(f'{rel}: removed {removed} redundant inline renderer override(s)')
        if not args.check:
            write_text_path(path, '\n'.join(normalized) + '\n', encoding='utf-8', newline='\n')

    if changed_files == 0:
        emit_line('No redundant Mermaid inline renderer overrides detected.')
        return 0
    emit_line(f'Files changed: {changed_files}; overrides removed: {removed_overrides}')
    if args.check:
        return 1
    return 0


def _read_global_renderer(*, config_path: Path) -> Optional[str]:
    if not config_path.is_file():
        return None
    try:
        payload = load_optional_json_mapping(config_path)
    except (OSError, TypeError, UnicodeDecodeError, ValueError):
        return None
    flowchart = mapping_or_empty(payload.get('flowchart'))
    if not flowchart:
        return None
    renderer = flowchart.get('defaultRenderer')
    if isinstance(renderer, str) and renderer in VALID_RENDERERS:
        return renderer
    return None


def _normalize_lines(lines: List[str], *, global_renderer: str) -> Tuple[List[str], bool, int]:
    normalized: List[str] = []
    changed = False
    removed = 0
    in_mermaid = False
    fence_char = ''
    fence_len = 0

    for line in lines:
        stripped = line.strip()
        if not in_mermaid:
            match = FENCE_START_RE.match(stripped)
            if match:
                in_mermaid = True
                fence_char = match.group(1)[0]
                fence_len = len(match.group(1))
            normalized.append(line)
            continue

        end_match = FENCE_END_RE.match(stripped)
        if (
            end_match
            and end_match.group(1)[0] == fence_char
            and len(end_match.group(1)) >= fence_len
        ):
            in_mermaid = False
            fence_char = ''
            fence_len = 0
            normalized.append(line)
            continue

        updated, line_changed, line_removed = _normalize_init_line(
            line,
            global_renderer=global_renderer,
        )
        if line_changed:
            changed = True
            removed += line_removed
        if updated is not None:
            normalized.append(updated)
    return normalized, changed, removed


def _normalize_init_line(
    line: str,
    *,
    global_renderer: str,
) -> Tuple[Optional[str], bool, int]:
    match = INIT_RE.match(line.strip())
    if not match:
        return line, False, 0
    try:
        payload = json.loads(match.group(1))
    except json.JSONDecodeError:
        return line, False, 0
    if not isinstance(payload, dict):
        return line, False, 0

    flowchart = payload.get('flowchart')
    if not isinstance(flowchart, dict):
        return line, False, 0
    if flowchart.get('defaultRenderer') != global_renderer:
        return line, False, 0

    flowchart.pop('defaultRenderer', None)
    if not flowchart:
        payload.pop('flowchart', None)
    if not payload:
        return None, True, 1
    return _format_init_line(payload), True, 1


def _format_init_line(payload: dict) -> str:
    return '%%{init: ' + json.dumps(payload, sort_keys=True, ensure_ascii=True) + '}%%'


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
