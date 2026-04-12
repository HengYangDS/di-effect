"""Generate archive proposals for long-deprecated documents.

Scans all Markdown files for front-matter ``status: deprecated`` (or
``status: archived``), checks their last-modified date via git, and proposes
archival for any that have been deprecated for more than *threshold* days.

Usage::

    python scripts/docs/generate_deprecated_proposals.py
    python scripts/docs/generate_deprecated_proposals.py --threshold 90
"""

# ============================================================================
# Imports
# ============================================================================

import re
import subprocess
from datetime import date
from datetime import datetime
from datetime import timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from typing import Dict
from typing import List
from typing import Optional

from di_effect_compat.datetime import date_fromisoformat
from di_effect_stdlib.config.loaders.files import load_json_mapping
from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import prepare_cli_args
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.repo.bootstrap import bootstrap_script

# ============================================================================
# Types and Constants
# ============================================================================

_DEFAULT_CATALOG = Path('docs/_meta/catalog.json')
_DEFAULT_OUTPUT = Path('docs/_meta/deprecated_proposals.md')
_DEFAULT_THRESHOLD = 90
_STATUS_RE = re.compile(r'^status:\s*(deprecated|archived)', re.MULTILINE)

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Generate archive proposals for long-deprecated documents.', add_completion=False
)

CATALOG_OPTION = typer.Option(_DEFAULT_CATALOG.as_posix(), '--catalog', help='Path to catalog.json')
OUTPUT_OPTION = typer.Option(
    _DEFAULT_OUTPUT.as_posix(), '--output', help='Output path for proposals report'
)
THRESHOLD_OPTION = typer.Option(
    _DEFAULT_THRESHOLD, '--threshold', help='Archive proposal threshold in days'
)


@app.command()
def run(
    ctx: typer.Context,
    catalog: str = CATALOG_OPTION,
    output: str = OUTPUT_OPTION,
    threshold: int = THRESHOLD_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the deprecated document archive proposal generator."""
    args = prepare_cli_args(
        ctx,
        catalog=catalog,
        output=output,
        threshold=threshold,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return _run(args)


# ============================================================================
# Public API
# ============================================================================


def _generate_deprecated_proposals(
    catalog_path: Path = _DEFAULT_CATALOG,
    output_path: Path = _DEFAULT_OUTPUT,
    root: Path = Path('.'),
    threshold_days: int = _DEFAULT_THRESHOLD,
    today: Optional[date] = None,
) -> Dict[str, Any]:
    """Generate deprecated proposals report.

    Returns summary dict.
    """
    if today is None:
        today = datetime.now(timezone.utc).date()

    catalog = load_json_mapping(catalog_path, encoding='utf-8')
    entries = catalog.get('entries', [])
    proposals: List[Dict[str, Any]] = []

    for entry in entries:
        if not entry.get('exists', False):
            continue
        epath = entry.get('path', '')
        full = root / epath
        if not full.is_file():
            continue

        status = _read_status(full)
        if status not in ('deprecated', 'archived'):
            continue

        last_mod = _git_last_modified(epath, root)
        if last_mod is None:
            continue

        days_since = (today - last_mod).days
        if days_since >= threshold_days:
            proposals.append(
                {
                    'path': epath,
                    'zone': entry.get('zone', ''),
                    'status': status,
                    'last_modified': last_mod.isoformat(),
                    'days_since': days_since,
                    'action': 'archive' if status == 'deprecated' else 'review-for-removal',
                }
            )

    proposals.sort(key=lambda proposal: -proposal['days_since'])

    lines = [
        '# DocOS Deprecated Document Archive Proposals',
        '',
        f'Generated: {today.isoformat()}',
        f'Threshold: {threshold_days} days',
        '',
        '| Metric | Value |',
        '|--------|-------|',
        f'| Proposals | {len(proposals)} |',
        '',
    ]

    if not proposals:
        lines.append(
            '**No archive proposals.** All deprecated documents are within the threshold window.'
        )
    else:
        lines.append('| Path | Zone | Status | Last Modified | Days | Action |')
        lines.append('|------|------|--------|---------------|------|--------|')
        for proposal in proposals:
            lines.append(
                f'| `{proposal["path"]}` | {proposal["zone"]} | {proposal["status"]} '
                f'| {proposal["last_modified"]} | {proposal["days_since"]} '
                f'| {proposal["action"]} |'
            )
        lines.append('')

    output_path.parent.mkdir(parents=True, exist_ok=True)
    write_text(output_path, '\n'.join(lines) + '\n', encoding='utf-8')
    emit_line(f'Deprecated proposals: {len(proposals)} proposals, saved to {output_path}')

    return {'proposal_count': len(proposals), 'proposals': proposals}


# ============================================================================
# Helpers
# ============================================================================


def _git_last_modified(path: str, root: Path) -> Optional[date]:
    """Get last commit date for a file via git log."""
    try:
        result = subprocess.run(
            ['git', 'log', '-1', '--format=%aI', '--', path],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
            universal_newlines=True,
            cwd=str(root),
            timeout=10,
        )
        if result.returncode == 0 and result.stdout.strip():
            return date_fromisoformat(result.stdout.strip()[:10])
    except (subprocess.TimeoutExpired, FileNotFoundError, ValueError):
        pass
    return None


def _read_status(path: Path) -> Optional[str]:
    """Extract status from front-matter if present."""
    try:
        text = read_text(path, encoding='utf-8')[:2000]
        m = _STATUS_RE.search(text)
        if m:
            return m.group(1)
    except OSError:
        pass
    return None


def _run(args: SimpleNamespace) -> int:
    """Execute deprecated document archive proposal generation."""
    _generate_deprecated_proposals(
        catalog_path=Path(args.catalog),
        output_path=Path(args.output),
        threshold_days=args.threshold,
    )
    return 0


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
