"""Generate ty baseline remediation wave plans.

Responsibility: convert ty baseline diagnostics into deterministic remediation waves.
Usage: python -m scripts.maintenance.plan_ty_debt_waves [--check]
Boundary: reads ty baseline artifact and writes planning reports only.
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
# Config
# ============================================================================

DEFAULT_BASELINE = Path('rules/lint/baselines/ty-baseline.json')
DEFAULT_OUTPUT_JSON = Path('var/reports/quality/ty-baseline-wave-plan.json')
DEFAULT_OUTPUT_MD = Path('var/reports/quality/ty-baseline-wave-plan.md')
DEFAULT_WAVE_TARGET = 120
DEFAULT_MAX_WAVES = 6
TOP_LIMIT = 20

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Generate ty debt remediation wave plans.', add_completion=False)


@app.command()
def run(
    ctx: typer.Context,
    baseline: str = typer.Option(
        str(DEFAULT_BASELINE),
        '--baseline',
        help='Ty baseline JSON path.',
    ),
    output_json: str = typer.Option(
        str(DEFAULT_OUTPUT_JSON),
        '--output-json',
        help='JSON wave-plan path.',
    ),
    output_md: str = typer.Option(
        str(DEFAULT_OUTPUT_MD),
        '--output-md',
        help='Markdown wave-plan path.',
    ),
    wave_target: int = typer.Option(
        DEFAULT_WAVE_TARGET,
        '--wave-target',
        help='Target diagnostics to address in each wave.',
    ),
    max_waves: int = typer.Option(
        DEFAULT_MAX_WAVES,
        '--max-waves',
        help='Maximum planned waves before overflow bucket.',
    ),
    check: bool = typer.Option(False, '--check', help='Fail if artifacts are out of date.'),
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
    """Generate or check ty debt wave-plan artifacts."""
    args = SimpleNamespace(
        baseline=baseline,
        output_json=output_json,
        output_md=output_md,
        wave_target=wave_target,
        max_waves=max_waves,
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
    return _run(args)


# ============================================================================
# Helpers
# ============================================================================


def _run(args: SimpleNamespace) -> int:
    """Execute wave-plan generation/check workflow."""
    if int(args.wave_target) < 1:
        emit_line('--wave-target must be >= 1')
        return 1
    if int(args.max_waves) < 1:
        emit_line('--max-waves must be >= 1')
        return 1

    root = repo_root()
    baseline_path = _resolve_path(root, str(args.baseline))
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
        emit_line('Ty baseline unchanged; skipping wave-plan generation.')
        return 0

    diagnostics = _load_diagnostics(baseline_path)
    if diagnostics is None:
        return 1

    report = _build_wave_plan(
        diagnostics,
        baseline_path=baseline_path,
        root=root,
        wave_target=int(args.wave_target),
        max_waves=int(args.max_waves),
    )
    rendered_json = json.dumps(report, indent=2, ensure_ascii=False) + '\n'
    rendered_md = _render_markdown(report)

    json_path = _resolve_path(root, str(args.output_json))
    md_path = _resolve_path(root, str(args.output_md))
    if args.check:
        return _check_outputs(
            json_path=json_path,
            expected_json=rendered_json,
            md_path=md_path,
            expected_md=rendered_md,
        )

    json_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(rendered_json, encoding='utf-8')
    md_path.write_text(rendered_md, encoding='utf-8')
    emit_line(f'Ty baseline wave plan JSON: {json_path.as_posix()}')
    emit_line(f'Ty baseline wave plan MD: {md_path.as_posix()}')
    return 0


def _resolve_path(root: Path, raw: str) -> Path:
    """Resolve path against repository root."""
    candidate = Path(raw)
    return candidate if candidate.is_absolute() else (root / candidate).resolve()


def _load_diagnostics(path: Path) -> Optional[List[Dict[str, Any]]]:
    """Load baseline diagnostics entries."""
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

    rows: List[Dict[str, Any]] = []
    for item in diagnostics:
        if not isinstance(item, dict):
            continue
        rows.append(
            {
                'path': str(item.get('path', '')),
                'line': _to_int(item.get('line')),
                'column': _to_int(item.get('column')),
                'severity': str(item.get('severity', 'unknown')),
                'rule': str(item.get('rule', 'unknown')),
            }
        )
    return rows


def _to_int(value: object) -> int:
    """Parse integer-like value safely."""
    try:
        return int(value)
    except (TypeError, ValueError):
        return 0


def _build_wave_plan(  # noqa: PLR0914
    diagnostics: Sequence[Dict[str, Any]],
    *,
    baseline_path: Path,
    root: Path,
    wave_target: int,
    max_waves: int,
) -> Dict[str, object]:
    """Build deterministic wave plan from diagnostics."""
    severity_counts = Counter(str(item['severity']) for item in diagnostics)
    package_counts = Counter(_package_name(str(item['path'])) for item in diagnostics)
    rule_counts = Counter(str(item['rule']) for item in diagnostics)
    package_rule_counts: Counter[Tuple[str, str]] = Counter(
        (_package_name(str(item['path'])), str(item['rule'])) for item in diagnostics
    )
    ranked_pairs = sorted(
        package_rule_counts.items(),
        key=lambda item: (-item[1], item[0][0], item[0][1]),
    )

    waves: List[Dict[str, object]] = []
    index = 0
    for wave_number in range(1, max_waves + 1):
        if index >= len(ranked_pairs):
            break
        focus: List[Dict[str, object]] = []
        estimated = 0
        while index < len(ranked_pairs) and (estimated < wave_target or not focus):
            (package_name, rule_name), count = ranked_pairs[index]
            focus.append({'package': package_name, 'rule': rule_name, 'count': int(count)})
            estimated += int(count)
            index += 1
        waves.append(
            {
                'wave': wave_number,
                'estimated_diagnostics': estimated,
                'target_diagnostics': wave_target,
                'focus': focus,
                'focus_packages': sorted({str(item['package']) for item in focus}),
                'focus_rules': sorted({str(item['rule']) for item in focus}),
            }
        )

    if index < len(ranked_pairs):
        focus = []
        estimated = 0
        while index < len(ranked_pairs):
            (package_name, rule_name), count = ranked_pairs[index]
            focus.append({'package': package_name, 'rule': rule_name, 'count': int(count)})
            estimated += int(count)
            index += 1
        waves.append(
            {
                'wave': len(waves) + 1,
                'estimated_diagnostics': estimated,
                'target_diagnostics': wave_target,
                'overflow': True,
                'focus': focus,
                'focus_packages': sorted({str(item['package']) for item in focus}),
                'focus_rules': sorted({str(item['rule']) for item in focus}),
            }
        )

    return {
        'baseline_path': baseline_path.relative_to(root).as_posix(),
        'total_diagnostics': len(diagnostics),
        'wave_target_diagnostics': wave_target,
        'max_waves': max_waves,
        'recommended_waves': len(waves),
        'severity_counts': dict(_sorted_counter(severity_counts)),
        'top_packages': _to_ranked_list(package_counts, limit=TOP_LIMIT),
        'top_rules': _to_ranked_list(rule_counts, limit=TOP_LIMIT),
        'waves': waves,
    }


def _sorted_counter(counter: Counter[str]) -> List[Tuple[str, int]]:
    """Return deterministic counter rows."""
    return sorted(counter.items(), key=lambda item: item[0])


def _to_ranked_list(counter: Counter[str], *, limit: int) -> List[Dict[str, object]]:
    """Convert ranked counter rows into JSON-friendly objects."""
    rows: List[Dict[str, object]] = []
    for name, count in counter.most_common(limit):
        rows.append({'name': name, 'count': int(count)})
    return rows


def _package_name(path: str) -> str:
    """Extract package root from a file path."""
    normalized = path.replace('\\', '/')
    if not normalized.startswith('packages/'):
        return '<non-packages>'
    parts = normalized.split('/')
    if len(parts) < 2:
        return '<non-packages>'
    return parts[1]


def _render_markdown(report: Dict[str, object]) -> str:  # noqa: PLR0912
    """Render report as markdown."""
    lines: List[str] = []
    lines.append('# Ty Baseline Debt Wave Plan')
    lines.append('')
    lines.append(f'- Baseline: `{report["baseline_path"]}`')
    lines.append(f'- Total diagnostics: `{report["total_diagnostics"]}`')
    lines.append(f'- Wave target diagnostics: `{report["wave_target_diagnostics"]}`')
    lines.append(f'- Recommended waves: `{report["recommended_waves"]}`')
    lines.append('')
    lines.append('## Top Packages')
    lines.append('')
    lines.extend(_render_ranked_section(report.get('top_packages') or []))
    lines.append('')
    lines.append('## Top Rules')
    lines.append('')
    lines.extend(_render_ranked_section(report.get('top_rules') or []))
    lines.append('')
    lines.append('## Waves')
    lines.append('')
    for item in report.get('waves') or []:
        if not isinstance(item, dict):
            continue
        wave = int(item.get('wave', 0))
        estimated = int(item.get('estimated_diagnostics', 0))
        suffix = ' (overflow)' if bool(item.get('overflow', False)) else ''
        lines.append(f'### Wave {wave}{suffix}')
        lines.append('')
        lines.append(f'- Estimated diagnostics: `{estimated}`')
        lines.append(f'- Focus packages: `{", ".join(item.get("focus_packages", []))}`')
        lines.append(f'- Focus rules: `{", ".join(item.get("focus_rules", []))}`')
        lines.append('')
        lines.append('| Package | Rule | Count |')
        lines.append('| --- | --- | --- |')
        for focus in item.get('focus') or []:
            if not isinstance(focus, dict):
                continue
            lines.append(
                '| `{0}` | `{1}` | {2} |'.format(
                    str(focus.get('package', '')),
                    str(focus.get('rule', '')),
                    int(focus.get('count', 0)),
                )
            )
        lines.append('')
    return '\n'.join(lines)


def _render_ranked_section(rows: Sequence[object]) -> List[str]:
    """Render ranked section bullet rows."""
    output: List[str] = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        output.append('- `{0}`: {1}'.format(str(row.get('name', '')), int(row.get('count', 0))))
    return output


def _check_outputs(
    *,
    json_path: Path,
    expected_json: str,
    md_path: Path,
    expected_md: str,
) -> int:
    """Check generated artifacts are up to date."""
    issues: List[str] = []
    if not json_path.exists():
        issues.append(f'missing {json_path.as_posix()}')
    elif json_path.read_text(encoding='utf-8') != expected_json:
        issues.append(f'outdated {json_path.as_posix()}')
    if not md_path.exists():
        issues.append(f'missing {md_path.as_posix()}')
    elif md_path.read_text(encoding='utf-8') != expected_md:
        issues.append(f'outdated {md_path.as_posix()}')
    if not issues:
        emit_line('Ty baseline wave plan artifacts are up to date.')
        return 0
    emit_line('Ty baseline wave plan check failed:')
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
