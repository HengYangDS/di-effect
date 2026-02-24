"""Validate SSOT metadata blocks include required fields."""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional

from di_effect_cli.output import emit_line
from di_effect_cli.runtime import run_app
from di_effect_cli.runtime import typer
from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.text.paths import iter_text_paths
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


KEY_RE = re.compile(r'^\s*-\s*\*\*([^*]+)\*\*:\s*')
SSOT_ADR_PARTS_MIN = 3

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Validate SSOT metadata blocks.', add_completion=False)

_PATHS_ARG = typer.Argument(
    None,
    help='Markdown files or directories to scan.',
)


@app.command()
def run(
    ctx: typer.Context,
    paths: List[Path] = _PATHS_ARG,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    args = SimpleNamespace(paths=paths)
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


def _skip_front_matter(lines: list) -> int:
    if lines and lines[0].strip() == '---':
        for idx in range(1, len(lines)):
            if lines[idx].strip() == '---':
                return idx + 1
        return len(lines)
    return 0


def _find_h1(lines: list, start: int) -> int:
    for idx in range(start, len(lines)):
        if lines[idx].startswith('# '):
            return idx
    return -1


def _collect_metadata(lines: list, start: int) -> list:
    idx = start
    while idx < len(lines) and not lines[idx].strip():
        idx += 1
    if idx >= len(lines):
        return []
    if not lines[idx].lstrip().startswith('- '):
        return []
    metadata = []
    while idx < len(lines):
        line = lines[idx]
        if not line.strip():
            break
        if not line.lstrip().startswith('- '):
            break
        metadata.append(line.strip())
        idx += 1
    return metadata


def _has_last_updated(fields: set, is_adr: bool) -> bool:
    return bool(
        'last updated' in fields
        or 'last update' in fields
        or 'date' in fields
        or (is_adr and 'updated' in fields)
    )


def _extract_fields(metadata: list) -> set:
    """Return extract fields."""
    fields = set()
    for line in metadata:
        match = KEY_RE.match(line)
        if match:
            fields.add(match.group(1).strip().lower())
    return fields


def _is_adr_path(rel_path: Path) -> bool:
    """Return whether adr path."""
    return (
        len(rel_path.parts) >= SSOT_ADR_PARTS_MIN
        and rel_path.parts[0] == 'docs'
        and rel_path.parts[1] == 'ssot'
        and rel_path.parts[2] == 'adr'
        and rel_path.name.startswith('ADR-')
    )


def _validate_fields(
    fields: set,
    *,
    rel_path: Path,
    h1_idx: int,
    is_adr: bool,
) -> list:
    """Validate fields."""
    issues = []
    if 'reference map' not in fields:
        issues.append(f'{rel_path}:{h1_idx + 1} metadata missing Reference map')
    if 'status' not in fields:
        issues.append(f'{rel_path}:{h1_idx + 1} metadata missing Status')
    if not _has_last_updated(fields, is_adr):
        issues.append(f'{rel_path}:{h1_idx + 1} metadata missing Last Updated/Date')
    return issues


def _scan_ssot_file(path: Path, root: Path) -> list:
    """Return scan ssot file."""
    if not path.is_file():
        return []
    rel_path = path.relative_to(root)
    text = read_text(path, encoding='utf-8-sig', errors='replace')
    lines = text.splitlines()
    start = _skip_front_matter(lines)
    h1_idx = _find_h1(lines, start)
    if h1_idx == -1:
        return []
    metadata = _collect_metadata(lines, h1_idx + 1)
    if not metadata:
        return [f'{rel_path}:{h1_idx + 1} missing metadata block']
    fields = _extract_fields(metadata)
    return _validate_fields(fields, rel_path=rel_path, h1_idx=h1_idx, is_adr=_is_adr_path(rel_path))


def _collect_ssot_files(root: Path, ssot_root: Path, raw_paths: list) -> list:
    candidates = iter_text_paths(root, raw_paths or [ssot_root], suffixes=('.md',))
    ssot_files = []
    for path in candidates:
        try:
            path.relative_to(ssot_root)
        except ValueError:
            continue
        ssot_files.append(path)
    return ssot_files


def _run(args) -> int:
    root = repo_root()
    ssot_root = root / 'docs' / 'ssot'
    errors = []

    ssot_files = _collect_ssot_files(root, ssot_root, args.paths)
    if not ssot_files:
        emit_line('No SSOT markdown files to check.')
        return 0

    for path in sorted(ssot_files):
        errors.extend(_scan_ssot_file(path, root))

    if errors:
        emit_line('SSOT metadata issues detected:')
        for item in errors:
            emit_line(f'- {item}')
        emit_line(
            'Add metadata bullets after the H1 with Status, Last Updated (or Date),'
            ' and Reference map.'
        )
        return 1

    emit_line('SSOT metadata check passed.')
    return 0


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
