"""Summarize assumption logs from evidence directories."""

# ============================================================================
# Imports
# ============================================================================

import json
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional

from di_effect_compat.pathlib import relative_to_or_none
from di_effect_stdlib.io.path_scan import iter_paths_by_glob
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.paths.formatting import normalize_path
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Summarize assumptions.json entries.', add_completion=False)

# Helpers


@app.command()
def run(
    ctx: typer.Context,
    path: str = typer.Option(
        'var/evidence', '--path', help='Evidence root or assumptions.json file.'
    ),
    limit: int = typer.Option(200, '--limit', help='Max files to scan (0 for no limit).'),
    output: Optional[str] = typer.Option(None, '--output', help='Write summary to file.'),
    fail_on_revisit: bool = typer.Option(
        False, '--fail-on-revisit', help='Exit non-zero if revisit entries exist.'
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the command."""
    args = SimpleNamespace(path=path, limit=limit, output=output, fail_on_revisit=fail_on_revisit)
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    root = repo_root()
    base = normalize_path(Path(args.path), root)
    files = _find_assumption_files(base, args.limit)
    lines: List[str] = []
    revisit_count = 0
    for file_path in files:
        entries = _load_assumptions(file_path)
        for entry in entries:
            decision = entry.get('decision', '')
            context = entry.get('context', '')
            revisit = entry.get('revisit', False)
            reason = entry.get('reason', '')
            if revisit:
                revisit_count += 1
            rel = relative_to_or_none(file_path, root)
            display_path = rel if rel is not None else file_path
            flag = 'revisit' if revisit else 'ok'
            lines.append(f'{flag} | {display_path} | {context} | {decision} | {reason}')

    output_lines = ['status | path | context | decision | reason']
    output_lines.extend(lines)
    output_text = '\n'.join(output_lines) + '\n'

    if args.output:
        out_path = normalize_path(Path(args.output), root)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        with out_path.open('w', encoding='utf-8', newline='\n') as handle:
            handle.write(output_text)
    else:
        sys.stdout.write(output_text)
    if args.fail_on_revisit and revisit_count:
        return 1
    return 0


# ============================================================================
# Helpers
# ============================================================================


def _load_assumptions(path: Path) -> List[dict]:
    """Load assumptions."""
    try:
        payload = json.loads(read_text(path, encoding='utf-8'))
    except (OSError, json.JSONDecodeError):
        return []
    return payload if isinstance(payload, list) else []


def _find_assumption_files(base: Path, limit: int) -> List[Path]:
    """Find assumption files."""
    if base.is_file():
        return [base]
    found: List[Path] = []
    for path in iter_paths_by_glob(base, ['assumptions.json']):
        found.append(path)
        if limit and len(found) >= limit:
            break
    return found


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
