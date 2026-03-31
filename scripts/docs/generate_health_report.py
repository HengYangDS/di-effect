"""Generate DocOS quarterly health report.

Reads catalog.json and agent_manifest.json, computes key health metrics,
and writes a Markdown report to docs/_meta/health-report.md.

Usage::

    python -m scripts.docs.generate_health_report
    python -m scripts.docs.generate_health_report --output docs/_meta/health-report.md
"""

# ============================================================================
# Imports
# ============================================================================

import json
from collections import Counter
from datetime import datetime
from datetime import timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence

from di_effect_stdlib.io.text import write_text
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
_DEFAULT_MANIFEST = Path('docs/_meta/agent_manifest.json')
_DEFAULT_OUTPUT = Path('docs/_meta/health-report.md')

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Generate DocOS quarterly health report.', add_completion=False)

CATALOG_OPTION = typer.Option(_DEFAULT_CATALOG.as_posix(), '--catalog', help='Path to catalog.json')
MANIFEST_OPTION = typer.Option(
    _DEFAULT_MANIFEST.as_posix(),
    '--manifest',
    help='Path to agent_manifest.json',
)
OUTPUT_OPTION = typer.Option(_DEFAULT_OUTPUT.as_posix(), '--output', help='Output report path')


@app.command()
def run(
    ctx: typer.Context,
    catalog: str = CATALOG_OPTION,
    manifest: str = MANIFEST_OPTION,
    output: str = OUTPUT_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the DocOS health report generator."""
    args = SimpleNamespace(catalog=catalog, manifest=manifest, output=output)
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


def _generate_health_report(
    catalog_path: Path = _DEFAULT_CATALOG,
    manifest_path: Path = _DEFAULT_MANIFEST,
    output_path: Path = _DEFAULT_OUTPUT,
) -> Path:
    """Build health report and write it.

    Returns the output path.
    """
    catalog = _load_json(catalog_path)
    manifest = _load_json(manifest_path)

    entries: List[Dict[str, Any]] = catalog.get('entries', [])
    total = catalog.get('entry_count', len(entries))
    exists_count = sum(1 for entry in entries if entry.get('exists'))
    missing = [entry for entry in entries if not entry.get('exists')]
    exists_rate = (exists_count / total * 100) if total else 0

    # Extended field coverage
    extended_count = sum(1 for entry in entries if 'knowledge_class' in entry)
    extended_rate = (extended_count / total * 100) if total else 0

    # Zone distribution
    zones = Counter(entry.get('zone', '?') for entry in entries)

    # Authority distribution
    authorities = Counter(entry.get('authority', 'unset') for entry in entries)

    # Knowledge class distribution
    kclasses = Counter(entry.get('knowledge_class', 'unset') for entry in entries)

    # Machine vs human
    machine_entries = [
        entry for entry in entries if str(entry.get('type', '')).startswith('machine')
    ]
    human_entries = [
        entry for entry in entries if not str(entry.get('type', '')).startswith('machine')
    ]

    # Stable paths
    stable_paths = manifest.get('stable_paths', [])
    sp_total = manifest.get('stable_path_count', len(stable_paths))
    sp_exists = sum(1 for stable_path in stable_paths if stable_path.get('exists'))
    sp_rate = (sp_exists / sp_total * 100) if sp_total else 0

    # Machine docs from manifest
    md_count = manifest.get('machine_doc_count', 0)

    # Collections
    collections = catalog.get('collections', [])

    now = datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')

    lines = [
        '# DocOS Health Report',
        '',
        '- **Last Updated**: {0}'.format(datetime.now(timezone.utc).date().isoformat()),
        f'- **Generated**: {now}',
        f'- **Catalog source**: `{catalog_path}`',
        f'- **Manifest source**: `{manifest_path}`',
        '',
        '---',
        '',
        '## Summary',
        '',
        *_render_table(
            ['Metric', 'Value'],
            [
                ['Total documents', str(total)],
                ['Exists on disk', '{0} ({1:.1f}%)'.format(exists_count, exists_rate)],
                ['Missing', str(total - exists_count)],
                [
                    'Extended fields complete',
                    '{0} ({1:.1f}%)'.format(extended_count, extended_rate),
                ],
                ['Human documents', str(len(human_entries))],
                ['Machine documents', str(len(machine_entries))],
                ['Stable paths', '{0} ({1} exist, {2:.0f}%)'.format(sp_total, sp_exists, sp_rate)],
                ['Machine docs (manifest)', str(md_count)],
                ['Collections', str(len(collections))],
            ],
        ),
        '',
        '---',
        '',
        '## Zone Distribution',
        '',
    ]
    lines.extend(
        _render_table(
            ['Zone', 'Count'],
            [[str(zone), str(count)] for zone, count in zones.most_common()],
        )
    )

    lines += [
        '',
        '---',
        '',
        '## Authority Distribution',
        '',
    ]
    lines.extend(
        _render_table(
            ['Authority', 'Count'],
            [[str(authority), str(count)] for authority, count in authorities.most_common()],
        )
    )

    lines += [
        '',
        '---',
        '',
        '## Knowledge Class Distribution',
        '',
    ]
    lines.extend(
        _render_table(
            ['Class', 'Count'],
            [[str(kclass), str(count)] for kclass, count in kclasses.most_common()],
        )
    )

    if missing:
        lines += [
            '',
            '---',
            '',
            '## Missing Documents',
            '',
        ]
        lines.extend(
            _render_table(
                ['Path', 'Zone'],
                [
                    [
                        '`{0}`'.format(str(entry['path'])),
                        str(entry.get('zone', '?')),
                    ]
                    for entry in missing
                ],
            )
        )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    write_text(output_path, '\n'.join(lines) + '\n', encoding='utf-8', newline='\n')
    return output_path


# ============================================================================
# Helpers
# ============================================================================


def _load_json(path: Path) -> Dict[str, Any]:
    """Load one JSON document from disk."""
    return json.loads(path.read_text('utf-8'))


def _render_table(headers: Sequence[str], rows: Sequence[Sequence[str]]) -> List[str]:
    """Render one canonical Markdown table."""
    widths = [len(header) for header in headers]
    for row in rows:
        for index, cell in enumerate(row):
            widths[index] = max(widths[index], len(cell))
    return [
        _format_table_row(headers, widths),
        _format_table_separator(widths),
        *[_format_table_row(row, widths) for row in rows],
    ]


def _format_table_row(cells: Sequence[str], widths: Sequence[int]) -> str:
    """Format one table row with stable padding."""
    padded = [str(cells[index]).ljust(widths[index]) for index in range(len(widths))]
    return '| {0} |'.format(' | '.join(padded))


def _format_table_separator(widths: Sequence[int]) -> str:
    """Format one Markdown separator row."""
    return '| {0} |'.format(' | '.join('-' * width for width in widths))


def _run(args: SimpleNamespace) -> int:
    """Execute DocOS health report generation."""
    out = _generate_health_report(
        Path(args.catalog),
        Path(args.manifest),
        Path(args.output),
    )
    emit_line(f'Health report written to {out}')
    return 0


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
