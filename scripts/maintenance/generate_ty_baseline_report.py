"""Generate ty baseline analytics report.

Responsibility: summarize ty baseline distribution for wave planning.
Usage: python -m scripts.maintenance.generate_ty_baseline_report [--check]
Boundary: reads baseline artifact and writes report artifacts only.
"""

# ============================================================================
# Imports
# ============================================================================

import json
from collections import Counter
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.git.commands import git_changed_files
from di_effect_tooling.git.commands import resolve_diff_base
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Constants
# ============================================================================

DEFAULT_BASELINE = Path('rules/lint/baselines/ty-baseline.json')
DEFAULT_JSON = Path('var/reports/quality/ty-baseline-report.json')
DEFAULT_MD = Path('var/reports/quality/ty-baseline-report.md')
TOP_LIMIT = 20

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Generate ty baseline analytics report.', add_completion=False)


@app.command()
def run(
    ctx: typer.Context,
    baseline: str = typer.Option(
        str(DEFAULT_BASELINE), '--baseline', help='Ty baseline JSON path.'
    ),
    output_json: str = typer.Option(str(DEFAULT_JSON), '--output-json', help='JSON report path.'),
    output_md: str = typer.Option(str(DEFAULT_MD), '--output-md', help='Markdown report path.'),
    check: bool = typer.Option(False, '--check', help='Fail if report artifacts are out of date.'),
    changed_only: bool = typer.Option(
        False,
        '--changed-only',
        help='Only run when ty baseline changed in git diff scope.',
    ),
    base: Optional[str] = typer.Option(
        None,
        '--base',
        help='Git base ref used for changed-only mode.',
    ),
    head: Optional[str] = typer.Option(
        None,
        '--head',
        help='Git head ref used for changed-only mode.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Generate or check ty baseline report artifacts."""
    args = SimpleNamespace(
        baseline=baseline,
        output_json=output_json,
        output_md=output_md,
        check=check,
        changed_only=changed_only,
        base=base,
        head=head,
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
    baseline_path = (
        (root / str(args.baseline)).resolve()
        if not Path(str(args.baseline)).is_absolute()
        else Path(str(args.baseline))
    )
    if not baseline_path.exists():
        emit_line(f'Ty baseline not found: {baseline_path.as_posix()}')
        return 1
    baseline_rel = baseline_path.relative_to(root).as_posix()
    if args.changed_only and not _is_baseline_changed(
        root,
        baseline_rel=baseline_rel,
        base=args.base,
        head=args.head,
    ):
        emit_line('Ty baseline unchanged; skipping report generation.')
        return 0
    diagnostics = _load_diagnostics(baseline_path)
    if diagnostics is None:
        return 1

    report = _build_report(diagnostics, baseline_path=baseline_path, root=root)
    rendered_json = json.dumps(report, indent=2, ensure_ascii=False) + '\n'
    rendered_md = _render_markdown(report)

    json_path = (
        (root / str(args.output_json)).resolve()
        if not Path(str(args.output_json)).is_absolute()
        else Path(str(args.output_json))
    )
    md_path = (
        (root / str(args.output_md)).resolve()
        if not Path(str(args.output_md)).is_absolute()
        else Path(str(args.output_md))
    )
    if args.check:
        return _check_outputs(json_path, rendered_json, md_path, rendered_md)

    json_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(rendered_json, encoding='utf-8')
    md_path.write_text(rendered_md, encoding='utf-8')
    emit_line(f'Ty baseline report JSON: {json_path.as_posix()}')
    emit_line(f'Ty baseline report MD: {md_path.as_posix()}')
    return 0


# ============================================================================
# Helpers
# ============================================================================


def _load_diagnostics(path: Path) -> Optional[List[Dict[str, Any]]]:
    """Load diagnostics list from ty baseline payload."""
    try:
        payload = json.loads(path.read_text(encoding='utf-8'))
    except OSError as exc:
        emit_line(f'Unable to read {path.as_posix()}: {exc}')
        return None
    except ValueError as exc:
        emit_line(f'Unable to parse JSON {path.as_posix()}: {exc}')
        return None
    if not isinstance(payload, dict):
        emit_line(f'Ty baseline must be a JSON object: {path.as_posix()}')
        return None
    diagnostics = payload.get('diagnostics')
    if not isinstance(diagnostics, list):
        emit_line(f'Ty baseline missing diagnostics list: {path.as_posix()}')
        return None
    entries: List[Dict[str, Any]] = []
    for item in diagnostics:
        if not isinstance(item, dict):
            continue
        path_value = str(item.get('path', ''))
        line_value = int(item.get('line', 0))
        column_value = int(item.get('column', 0))
        severity_value = str(item.get('severity', 'unknown'))
        rule_value = str(item.get('rule', 'unknown'))
        message_value = str(item.get('message', ''))
        entries.append(
            {
                'path': path_value,
                'line': line_value,
                'column': column_value,
                'severity': severity_value,
                'rule': rule_value,
                'message': message_value,
            }
        )
    return entries


def _build_report(
    diagnostics: Sequence[Dict[str, Any]],
    *,
    baseline_path: Path,
    root: Path,
) -> Dict[str, object]:
    """Build report payload from diagnostics."""
    severity_counts = Counter(item['severity'] for item in diagnostics)
    rule_counts = Counter(item['rule'] for item in diagnostics)
    package_counts = Counter(_package_name(str(item['path'])) for item in diagnostics)
    file_counts = Counter(str(item['path']) for item in diagnostics)
    return {
        'baseline_path': str(baseline_path.relative_to(root).as_posix()),
        'total_diagnostics': len(diagnostics),
        'severity_counts': dict(_sorted_counter(severity_counts)),
        'top_rules': _to_ranked_list(rule_counts, limit=TOP_LIMIT),
        'top_packages': _to_ranked_list(package_counts, limit=TOP_LIMIT),
        'top_files': _to_ranked_list(file_counts, limit=TOP_LIMIT),
    }


def _sorted_counter(counter: Counter) -> List[Tuple[str, int]]:
    """Return deterministic counter entries."""
    return sorted(counter.items(), key=lambda item: item[0])


def _to_ranked_list(counter: Counter, *, limit: int) -> List[Dict[str, object]]:
    """Return descending ranked rows."""
    rows: List[Dict[str, object]] = []
    for name, count in counter.most_common(limit):
        rows.append({'name': name, 'count': int(count)})
    return rows


def _package_name(path: str) -> str:
    """Extract package root from path."""
    normalized = path.replace('\\', '/')
    if not normalized.startswith('packages/'):
        return '<non-packages>'
    parts = normalized.split('/')
    if len(parts) < 2:
        return '<non-packages>'
    return parts[1]


def _render_markdown(report: Dict[str, object]) -> str:
    """Render report as markdown."""
    lines: List[str] = []
    lines.append('# Ty Baseline Report')
    lines.append('')
    lines.append(f'- Baseline: `{report["baseline_path"]}`')
    lines.append(f'- Total diagnostics: `{report["total_diagnostics"]}`')
    lines.append('')
    lines.append('## Severity Counts')
    lines.append('')
    for name, count in (report.get('severity_counts') or {}).items():
        lines.append(f'- `{name}`: {count}')
    lines.append('')
    lines.append('## Top Rules')
    lines.append('')
    lines.extend(_render_ranked_section(report.get('top_rules') or []))
    lines.append('')
    lines.append('## Top Packages')
    lines.append('')
    lines.extend(_render_ranked_section(report.get('top_packages') or []))
    lines.append('')
    lines.append('## Top Files')
    lines.append('')
    lines.extend(_render_ranked_section(report.get('top_files') or []))
    lines.append('')
    return '\n'.join(lines)


def _render_ranked_section(rows: Sequence[object]) -> List[str]:
    """Render ranked rows as markdown bullets."""
    output: List[str] = []
    for item in rows:
        if not isinstance(item, dict):
            continue
        output.append(f'- `{item.get("name", "")}`: {item.get("count", 0)}')
    return output


def _check_outputs(
    json_path: Path,
    expected_json: str,
    md_path: Path,
    expected_md: str,
) -> int:
    """Check report artifacts are up to date."""
    issues: List[str] = []
    if not json_path.exists():
        issues.append(f'missing {json_path.as_posix()}')
    else:
        current = json_path.read_text(encoding='utf-8')
        if current != expected_json:
            issues.append(f'outdated {json_path.as_posix()}')
    if not md_path.exists():
        issues.append(f'missing {md_path.as_posix()}')
    else:
        current = md_path.read_text(encoding='utf-8')
        if current != expected_md:
            issues.append(f'outdated {md_path.as_posix()}')
    if not issues:
        emit_line('Ty baseline report artifacts are up to date.')
        return 0
    emit_line('Ty baseline report check failed:')
    for issue in issues:
        emit_line(f'- {issue}')
    return 1


def _is_baseline_changed(
    root: Path,
    *,
    baseline_rel: str,
    base: Optional[str],
    head: Optional[str],
) -> bool:
    """Return True when baseline is in changed files."""
    resolved_base = resolve_diff_base(root, base)
    changed = git_changed_files(root, base=resolved_base, head=head)
    if changed is None:
        return False
    normalized = {str(item).replace('\\', '/') for item in changed}
    return baseline_rel in normalized


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
