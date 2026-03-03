"""Normalize Mermaid flowchart spacing overrides in Markdown files."""

# ============================================================================
# Imports
# ============================================================================

import json
import re
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.docs.paths import resolve_doc_paths
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.paths.formatting import normalize_path
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

FENCE_START_RE = re.compile(r'^\s*([`~]{3,})\s*mermaid(?:\s+.*)?$')
FENCE_END_RE = re.compile(r'^\s*([`~]{3,})\s*$')
INIT_RE = re.compile(r'^\s*%%\{init:\s*(\{.*\})\s*}%%\s*$')

DEFAULT_MERMAID_CONFIG = '.config/lint/markdown/mermaid.json'
DEFAULT_SPACING = {
    'nodeSpacing': 36.0,
    'rankSpacing': 44.0,
    'padding': 8.0,
}

# ============================================================================
# CLI
# ============================================================================

PATHS_ARGUMENT = typer.Argument(
    None,
    help='Markdown files or directories to normalize.',
)

app = typer.Typer(
    help='Normalize Mermaid flowchart spacing overrides to modern baseline.',
    add_completion=False,
)


@app.command()
def run(
    ctx: typer.Context,
    check: bool = typer.Option(False, '--check', help='Check only; no files are modified.'),
    mermaid_config: str = typer.Option(
        DEFAULT_MERMAID_CONFIG,
        '--mermaid-config',
        help='Mermaid global config path used for baseline spacing values.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
    paths: List[Path] = PATHS_ARGUMENT,
) -> int:
    """Normalize Mermaid flowchart spacing overrides."""
    args = SimpleNamespace(
        check=check,
        mermaid_config=mermaid_config,
        paths=paths,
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


def _run(args: SimpleNamespace) -> int:
    """Run normalization across selected markdown files."""
    root = repo_root()
    baseline = _resolve_spacing_baseline(
        config_path=normalize_path(Path(args.mermaid_config), root),
    )
    candidates = resolve_doc_paths(root, paths=args.paths or [root], repo_root=root)
    if not candidates:
        emit_line('No markdown files to normalize.')
        return 0

    changed_files = 0
    updated_blocks = 0
    for path in candidates:
        try:
            text = read_text(path, encoding='utf-8-sig', errors='replace')
        except OSError:
            continue
        lines = text.splitlines()
        normalized, changed, blocks = _normalize_lines(lines, baseline=baseline)
        if not changed:
            continue
        changed_files += 1
        updated_blocks += blocks
        rel = path.relative_to(root)
        emit_line(f'{rel}: normalized {blocks} Mermaid spacing override block(s)')
        if not args.check:
            write_text(path, '\n'.join(normalized) + '\n', encoding='utf-8', newline='\n')

    if changed_files == 0:
        emit_line('No Mermaid compact spacing overrides detected.')
        return 0
    emit_line(
        'Files changed: {0}; Mermaid spacing blocks normalized: {1}'.format(
            changed_files,
            updated_blocks,
        )
    )
    if args.check:
        return 1
    return 0


def _resolve_spacing_baseline(*, config_path: Path) -> Dict[str, float]:
    """Resolve spacing baseline from Mermaid config, fallback to defaults."""
    baseline = dict(DEFAULT_SPACING)
    if not config_path.is_file():
        return baseline
    try:
        payload = json.loads(config_path.read_text(encoding='utf-8'))
    except (json.JSONDecodeError, OSError):
        return baseline
    if not isinstance(payload, dict):
        return baseline
    flowchart = payload.get('flowchart')
    if not isinstance(flowchart, dict):
        return baseline
    for key in baseline:
        value = flowchart.get(key)
        if isinstance(value, (int, float)):
            baseline[key] = float(value)
    return baseline


def _normalize_lines(
    lines: List[str],
    *,
    baseline: Dict[str, float],
) -> Tuple[List[str], bool, int]:
    """Normalize compact Mermaid spacing overrides in init lines."""
    normalized: List[str] = []
    changed = False
    updated_blocks = 0
    in_mermaid = False
    fence_char = ''
    fence_len = 0

    for line in lines:
        stripped = line.strip()
        if not in_mermaid:
            start = FENCE_START_RE.match(stripped)
            if start:
                in_mermaid = True
                fence_char = start.group(1)[0]
                fence_len = len(start.group(1))
            normalized.append(line)
            continue

        end = FENCE_END_RE.match(stripped)
        if end and end.group(1)[0] == fence_char and len(end.group(1)) >= fence_len:
            in_mermaid = False
            fence_char = ''
            fence_len = 0
            normalized.append(line)
            continue

        updated_line, line_changed = _normalize_init_line(line, baseline=baseline)
        if line_changed:
            changed = True
            updated_blocks += 1
        normalized.append(updated_line)
    return normalized, changed, updated_blocks


def _normalize_init_line(line: str, *, baseline: Dict[str, float]) -> Tuple[str, bool]:
    """Normalize a Mermaid init line spacing values if below baseline."""
    match = INIT_RE.match(line.strip())
    if not match:
        return line, False
    try:
        payload = json.loads(match.group(1))
    except json.JSONDecodeError:
        return line, False
    if not isinstance(payload, dict):
        return line, False
    flowchart = payload.get('flowchart')
    if not isinstance(flowchart, dict):
        return line, False

    changed = False
    for key, min_value in baseline.items():
        current = flowchart.get(key)
        if isinstance(current, (int, float)) and float(current) < float(min_value):
            flowchart[key] = _coerce_spacing_type(min_value, current)
            changed = True
    if not changed:
        return line, False
    return _format_init_line(payload), True


def _coerce_spacing_type(value: float, sample: object) -> object:
    """Coerce spacing to integer when possible, preserving simple JSON style."""
    if isinstance(sample, int):
        return round(value)
    if abs(value - round(value)) < 1e-9:
        return round(value)
    return float(value)


def _format_init_line(payload: Dict[str, object]) -> str:
    """Format Mermaid init line in deterministic JSON order."""
    return '%%{init: ' + json.dumps(payload, sort_keys=True, ensure_ascii=True) + '}%%'


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
