#!/usr/bin/env python
"""Diff compliance reports to highlight new format violations."""

# ============================================================================
# Imports
# ============================================================================

import json
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text
from di_effect_stdlib.logging.formatting import utc_now
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.paths.formatting import format_path
from di_effect_tooling.repo.paths.output import ensure_output_file
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
DEFAULT_CURRENT = SCRIPT_ROOT / 'var' / 'reports' / 'compliance' / 'format-compliance.json'
DEFAULT_OUTPUT = SCRIPT_ROOT / 'var' / 'reports' / 'compliance' / 'format-compliance-diff.json'

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Diff compliance reports.', add_completion=False)

_BASELINE_OPTION = typer.Option(..., '--baseline', help='Baseline report JSON.')
_CURRENT_OPTION = typer.Option(DEFAULT_CURRENT, '--current', help='Current report JSON.')
_OUTPUT_OPTION = typer.Option(DEFAULT_OUTPUT, '--output', help='Write diff JSON to path.')
_CHECK_OPTION = typer.Option(False, '--check', help='Check without writing output.')
_FAIL_ON_NEW_OPTION = typer.Option(
    False, '--fail-on-new', help='Exit non-zero if new violations exist.'
)


@app.command()
def run(
    ctx: typer.Context,
    baseline: Path = _BASELINE_OPTION,
    current: Path = _CURRENT_OPTION,
    output: Path = _OUTPUT_OPTION,
    check: bool = _CHECK_OPTION,
    fail_on_new: bool = _FAIL_ON_NEW_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the compliance diff report."""
    args = SimpleNamespace(
        baseline=baseline,
        current=current,
        output=output,
        check=check,
        fail_on_new=fail_on_new,
    )
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    root = repo_root()
    return _run(args, root=root)


# ============================================================================
# Helpers
# ============================================================================


def _load_report(path: Path) -> Dict[str, object]:
    """Load a compliance report JSON file."""
    if not path.exists():
        emit_line(f'Missing report at {path}', file=sys.stderr)
        raise SystemExit(1)
    try:
        payload = json.loads(read_text(path, encoding='utf-8'))
    except (OSError, json.JSONDecodeError) as exc:
        emit_line(f'Failed to read report {path}: {exc}', file=sys.stderr)
        raise SystemExit(1) from exc
    if not isinstance(payload, dict):
        emit_line(f'Invalid report payload at {path}', file=sys.stderr)
        raise SystemExit(1)
    return payload


def _as_list(value: object) -> List:
    """Coerce a value to a list if possible."""
    if isinstance(value, list):
        return value
    return []


def _extract_format_section(report: Dict[str, object]) -> Dict[str, object]:
    """Extract the format_selection section from a report."""
    section = report.get('format_selection')
    return section if isinstance(section, dict) else {}


def _extract_allowlist(fs: Dict[str, object]) -> List[str]:
    """Extract JSON allowlist violations from a report section."""
    allowlist = _as_list(fs.get('json_allowlist_violations'))
    return sorted({item for item in allowlist if isinstance(item, str)})


def _extract_extension_violations(fs: Dict[str, object]) -> List[Tuple[str, str]]:
    """Extract extension violations from a report section."""
    violations = _as_list(fs.get('extension_violations'))
    pairs: List[Tuple[str, str]] = []
    for item in violations:
        if not isinstance(item, dict):
            continue
        path = item.get('path')
        ext = item.get('extension')
        if isinstance(path, str) and isinstance(ext, str):
            pairs.append((path, ext))
    return sorted(set(pairs))


def _diff_sets(current: Sequence, baseline: Sequence) -> List:
    """Return items present in current but not in baseline."""
    return sorted(set(current) - set(baseline))


def _build_report(current: Path, baseline: Path) -> Dict[str, object]:
    """Build the compliance diff report payload."""
    current_payload = _load_report(current)
    baseline_payload = _load_report(baseline)

    current_fs = _extract_format_section(current_payload)
    baseline_fs = _extract_format_section(baseline_payload)

    current_allowlist = _extract_allowlist(current_fs)
    baseline_allowlist = _extract_allowlist(baseline_fs)
    current_ext = _extract_extension_violations(current_fs)
    baseline_ext = _extract_extension_violations(baseline_fs)

    added_allowlist = _diff_sets(current_allowlist, baseline_allowlist)
    added_ext = _diff_sets(current_ext, baseline_ext)
    added_ext_entries = [{'path': path, 'extension': ext} for path, ext in sorted(added_ext)]

    return {
        'generated_at': utc_now(),
        'baseline': str(baseline),
        'current': str(current),
        'added_json_allowlist_violations': added_allowlist,
        'added_extension_violations': added_ext_entries,
        'added_counts': {
            'json_allowlist_violations': len(added_allowlist),
            'extension_violations': len(added_ext_entries),
        },
        'ok': not added_allowlist and not added_ext_entries,
    }


def _write_report(report: Dict[str, object], output: Path, *, check: bool, root: Path) -> int:
    """Write or check the diff report output."""
    output = ensure_output_file(output)
    content = json.dumps(report, indent=2, sort_keys=True) + '\n'
    if check:
        if not output.exists():
            emit_line(f'Missing diff report at {format_path(output, root)}.', file=sys.stderr)
            return 1
        current = read_text(output, encoding='utf-8')
        if current != content:
            emit_line('Compliance diff report is out of date.', file=sys.stderr)
            return 1
        emit_line('Compliance diff report is up to date.')
        return 0
    write_text(output, content, encoding='utf-8', newline='\n')
    emit_line(f'Compliance diff report: {format_path(output, root)}')
    return 0


def _run(args, *, root: Path) -> int:
    """Execute the diff report workflow."""
    report = _build_report(args.current, args.baseline)
    exit_code = _write_report(report, args.output, check=args.check, root=root)
    if args.fail_on_new and not report.get('ok', False):
        return 1 if exit_code == 0 else exit_code
    return exit_code


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
