"""Generate a stale document report based on ownership review cadence.

Compares each document's last-modified date (from git or filesystem) against
the review_cadence_days from ownership.toml, and outputs a Markdown report
listing overdue documents grouped by owner.

Usage::

    python scripts/docs/generate_stale_report.py
    python scripts/docs/generate_stale_report.py --output docs/_meta/stale_report.md
"""

# ============================================================================
# Imports
# ============================================================================

import json
import subprocess
from collections import defaultdict
from datetime import date
from datetime import datetime
from datetime import timedelta
from datetime import timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from typing import Dict
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_compat.datetime import date_fromisoformat
from di_effect_compat.toml import tomllib
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.repo.bootstrap import bootstrap_script

# ============================================================================
# Types and Constants
# ============================================================================

_DEFAULT_CATALOG = Path('docs/_meta/catalog.json')
_DEFAULT_OWNERSHIP = Path('docs/_meta/ownership.toml')
_DEFAULT_OUTPUT = Path('docs/_meta/stale_report.md')

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Generate a stale document report based on ownership review cadence.', add_completion=False
)

CATALOG_OPTION = typer.Option(
    _DEFAULT_CATALOG.as_posix(),
    '--catalog',
    help='Path to catalog.json',
)
OWNERSHIP_OPTION = typer.Option(
    _DEFAULT_OWNERSHIP.as_posix(),
    '--ownership',
    help='Path to ownership.toml',
)
OUTPUT_OPTION = typer.Option(
    _DEFAULT_OUTPUT.as_posix(),
    '--output',
    help='Output path for stale report',
)


@app.command()
def run(
    ctx: typer.Context,
    catalog: str = CATALOG_OPTION,
    ownership: str = OWNERSHIP_OPTION,
    output: str = OUTPUT_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the stale document report generator."""
    args = SimpleNamespace(catalog=catalog, ownership=ownership, output=output)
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
# Public API
# ============================================================================


def _generate_stale_report(
    catalog_path: Path = _DEFAULT_CATALOG,
    ownership_path: Path = _DEFAULT_OWNERSHIP,
    output_path: Path = _DEFAULT_OUTPUT,
    root: Path = Path('.'),
    today: Optional[date] = None,
) -> Dict[str, Any]:
    """Generate stale report and write to output_path.

    Returns summary dict.
    """
    if today is None:
        today = datetime.now(timezone.utc).date()

    catalog = _load_json(catalog_path)
    ownership = _load_toml(ownership_path)

    entries = catalog.get('entries', [])
    stale_by_owner: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    total_checked = 0
    total_stale = 0

    for entry in entries:
        if not entry.get('exists', False):
            continue
        epath = entry.get('path', '')
        zone = entry.get('zone', '')
        cadence_days, owner = _resolve_cadence(epath, zone, ownership)

        last_mod = _git_last_modified(epath, root)
        if last_mod is None:
            continue

        total_checked += 1
        deadline = last_mod + timedelta(days=cadence_days)
        if today > deadline:
            days_overdue = (today - deadline).days
            total_stale += 1
            stale_by_owner[owner].append(
                {
                    'path': epath,
                    'zone': zone,
                    'last_modified': last_mod.isoformat(),
                    'cadence_days': cadence_days,
                    'days_overdue': days_overdue,
                }
            )

    lines = [
        '# DocOS Stale Document Report',
        '',
        f'Generated: {today.isoformat()}',
        '',
        '| Metric | Value |',
        '|--------|-------|',
        f'| Total checked | {total_checked} |',
        f'| Total stale | {total_stale} |',
        f'| Stale rate | {total_stale / max(total_checked, 1) * 100:.1f}% |',
        '',
    ]

    if total_stale == 0:
        lines.append('**No stale documents found.** All documents are within their review cadence.')
    else:
        for owner in sorted(stale_by_owner.keys()):
            docs = sorted(stale_by_owner[owner], key=lambda document: -document['days_overdue'])
            lines.append(f'## Owner: {owner}')
            lines.append('')
            lines.append('| Path | Zone | Last Modified | Cadence | Overdue |')
            lines.append('|------|------|---------------|---------|---------|')
            for document in docs:
                lines.append(
                    f'| `{document["path"]}` | {document["zone"]} '
                    f'| {document["last_modified"]} | {document["cadence_days"]}d '
                    f'| **{document["days_overdue"]}d** |'
                )
            lines.append('')

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text('\n'.join(lines) + '\n', encoding='utf-8')
    emit_line(f'Stale report: {total_stale}/{total_checked} stale, saved to {output_path}')

    return {
        'total_checked': total_checked,
        'total_stale': total_stale,
        'stale_by_owner': dict(stale_by_owner),
    }


# ============================================================================
# Helpers
# ============================================================================


def _load_json(path: Path) -> Dict[str, Any]:
    """Load one JSON document from disk."""
    return json.loads(path.read_text('utf-8'))


def _load_toml(path: Path) -> Dict[str, Any]:
    """Load one TOML document from disk."""
    return tomllib.loads(path.read_text('utf-8'))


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
            date_str = result.stdout.strip()[:10]
            return date_fromisoformat(date_str)
    except (subprocess.TimeoutExpired, FileNotFoundError, ValueError):
        pass
    return None


def _resolve_cadence(
    entry_path: str,
    entry_zone: str,
    ownership: Dict[str, Any],
) -> Tuple[int, str]:
    """Return (review_cadence_days, owner) for a document path."""
    # Priority: path > collection > zone > defaults
    path_overrides = ownership.get('path', {})
    if entry_path in path_overrides:
        po = path_overrides[entry_path]
        return (
            po.get('review_cadence_days', 90),
            po.get('owner', 'architecture-committee'),
        )

    zone_overrides = ownership.get('zone', {})
    zone_key = entry_zone.lower() if entry_zone else ''
    if zone_key in zone_overrides:
        zo = zone_overrides[zone_key]
        return (
            zo.get('review_cadence_days', 90),
            zo.get('owner', 'architecture-committee'),
        )

    defaults = ownership.get('defaults', {})
    return (
        defaults.get('review_cadence_days', 90),
        defaults.get('owner', 'architecture-committee'),
    )


def _run(args: SimpleNamespace) -> int:
    """Execute stale document report generation."""
    _generate_stale_report(
        catalog_path=Path(args.catalog),
        ownership_path=Path(args.ownership),
        output_path=Path(args.output),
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
