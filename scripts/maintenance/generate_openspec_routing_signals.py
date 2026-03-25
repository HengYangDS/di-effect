#!/usr/bin/env python
"""Generate advisory OpenSpec routing-signal reports from tracked changes."""

# ============================================================================
# Imports
# ============================================================================

import json
from datetime import datetime
from datetime import timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Optional

from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.openspec_artifact_defaults import OPENSPEC_ROUTING_SIGNALS_REPORT_JSON
from di_effect_tooling.repo.openspec_artifact_defaults import OPENSPEC_ROUTING_SIGNALS_REPORT_MD
from di_effect_tooling.repo.openspec_change_routing import build_routing_signal_snapshot
from di_effect_tooling.repo.openspec_change_routing import render_routing_signal_markdown
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
REPORT_SCHEMA_VERSION = 4

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Generate OpenSpec routing-signal evidence.', add_completion=False)


@app.command()
def run(
    ctx: typer.Context,
    output_json: str = typer.Option(
        OPENSPEC_ROUTING_SIGNALS_REPORT_JSON,
        '--output-json',
        help='Machine-readable report path.',
    ),
    output_markdown: str = typer.Option(
        OPENSPEC_ROUTING_SIGNALS_REPORT_MD,
        '--output-markdown',
        help='Markdown summary report path.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """CLI entrypoint."""
    args = SimpleNamespace(
        output_json=output_json,
        output_markdown=output_markdown,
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
    """Generate the routing-signal reports."""
    root = repo_root()
    snapshot = build_routing_signal_snapshot(root)
    payload = {
        'schema_version': REPORT_SCHEMA_VERSION,
        'generated_at': _utc_now(),
        **snapshot,
    }
    json_path = root / str(args.output_json)
    markdown_path = root / str(args.output_markdown)
    json_path.parent.mkdir(parents=True, exist_ok=True)
    markdown_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(payload, indent=2, ensure_ascii=True) + '\n', encoding='utf-8')
    markdown_path.write_text(render_routing_signal_markdown(payload), encoding='utf-8')
    summary = payload.get('summary', {}) if isinstance(payload, dict) else {}
    emit_line(
        'Generated OpenSpec routing signals: resolved={0} unresolved={1} json={2} markdown={3}'.format(
            int(summary.get('resolved_entries', 0)) if isinstance(summary, dict) else 0,
            int(summary.get('unresolved_routes', 0)) if isinstance(summary, dict) else 0,
            json_path,
            markdown_path,
        )
    )
    return 0


def _utc_now() -> str:
    """Return the current UTC timestamp in ISO-8601 format."""
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace('+00:00', 'Z')


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Module entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
