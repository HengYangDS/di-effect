"""Audit background-process lifecycle governance across the repository."""

# ============================================================================
# Imports
# ============================================================================

import re
from datetime import datetime
from datetime import timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional
from typing import Sequence

from di_effect_stdlib.config.loaders.files import write_json_document
from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix
from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import prepare_cli_args
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.repo.autonomy_defaults import AUTONOMY_PROCESS_LIFECYCLE_AUDIT_JSON
from di_effect_tooling.repo.autonomy_defaults import AUTONOMY_PROCESS_LIFECYCLE_AUDIT_MARKDOWN
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.paths.resolution import resolve_repo_path
from di_effect_tooling.repo.root import repo_root
from scripts.maintenance.autonomy_service_registry import MANAGED_PROCESS_LIFECYCLE_ALLOWLIST

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
_DEFAULTS = SimpleNamespace(
    output_json_path=AUTONOMY_PROCESS_LIFECYCLE_AUDIT_JSON,
    output_markdown_path=AUTONOMY_PROCESS_LIFECYCLE_AUDIT_MARKDOWN,
    include_tests=True,
    strict=False,
)

_INCLUDE_PREFIXES: Sequence[str] = ('scripts/', 'packages/', 'tools/', 'examples/', 'tests/')
_SCAN_SUFFIXES: Sequence[str] = ('.py',)
_MAX_FINDINGS = 300
_REGEX_PATTERN_TYPE = type(re.compile(''))

_SIGNALS: Sequence[Dict[str, object]] = (
    {
        'signal': 'detached_spawn',
        'pattern': re.compile(r'\b(DETACHED_PROCESS|CREATE_NEW_PROCESS_GROUP|start_new_session)\b'),
        'severity': 'high',
        'description': 'Detached/background spawn primitive detected.',
    },
    {
        'signal': 'daemon_mode',
        'pattern': re.compile(r'--daemon\b|\bdaemon\s*=\s*', re.IGNORECASE),
        'severity': 'medium',
        'description': 'Daemon-mode flow detected; ensure explicit lifecycle control.',
    },
    {
        'signal': 'persistent_loop',
        'pattern': re.compile(r'\bwhile\s+True\s*:'),
        'severity': 'medium',
        'description': 'Potential long-running loop detected.',
    },
    {
        'signal': 'popen_call',
        'pattern': re.compile(r'\bsubprocess\.Popen\s*\('),
        'severity': 'low',
        'description': 'Direct subprocess.Popen call detected.',
    },
)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Audit process lifecycle governance.', add_completion=False)

PATHS_ARGUMENT = typer.Argument(
    None,
    help='Python files or directories to scan (defaults to governed repo roots).',
)


@app.command()
def run(
    ctx: typer.Context,
    paths: Optional[List[Path]] = PATHS_ARGUMENT,
    output_json_path: str = typer.Option(
        _DEFAULTS.output_json_path,
        '--output-json-path',
        help='JSON audit report path.',
    ),
    output_markdown_path: str = typer.Option(
        _DEFAULTS.output_markdown_path,
        '--output-markdown-path',
        help='Markdown audit report path.',
    ),
    include_tests: bool = typer.Option(
        _DEFAULTS.include_tests,
        '--include-tests',
        help='Include tests/ paths in audit scope.',
    ),
    strict: bool = typer.Option(
        _DEFAULTS.strict,
        '--strict',
        help='Return non-zero when unmanaged high-severity findings exist.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run lifecycle audit and emit JSON/Markdown reports."""
    args = prepare_cli_args(
        ctx,
        paths=paths,
        output_json_path=output_json_path,
        output_markdown_path=output_markdown_path,
        include_tests=include_tests,
        strict=strict,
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
    """Execute audit flow."""
    root = repo_root()
    findings = _scan_repo(
        root=root,
        include_tests=bool(args.include_tests),
        paths=list(args.paths or []),
    )
    metrics = _summarize_findings(findings)
    payload = {
        'generated_at': _utc_now(),
        'root': str(root),
        'include_tests': bool(args.include_tests),
        'strict': bool(args.strict),
        'metrics': metrics,
        'findings': findings,
    }
    output_json = resolve_repo_path(root, str(args.output_json_path))
    output_md = resolve_repo_path(root, str(args.output_markdown_path))
    output_json.parent.mkdir(parents=True, exist_ok=True)
    output_md.parent.mkdir(parents=True, exist_ok=True)
    write_json_document(
        output_json,
        payload,
        indent=2,
        ensure_ascii=True,
        encoding='utf-8',
    )
    write_text(output_md, _render_markdown(payload), encoding='utf-8')
    emit_line(
        'Process lifecycle audit: findings={0} unmanaged_high={1} report={2}'.format(
            int(metrics['total_findings']),
            int(metrics['unmanaged_high']),
            output_json,
        )
    )
    if bool(args.strict) and int(metrics['unmanaged_high']) > 0:
        return 1
    return 0


def _should_scan_rel_path(rel: str, *, include_tests: bool) -> bool:
    """Return whether a relative path belongs to the audit scope."""
    if not rel.startswith(tuple(_INCLUDE_PREFIXES)):
        return False
    if rel.startswith('var/'):
        return False
    return include_tests or not rel.startswith('tests/')


def _iter_scan_paths(*, root: Path, include_tests: bool) -> Iterable[Path]:
    """Iterate default audit scope paths."""
    for path in iter_repo_paths_by_suffix(root, suffixes=tuple(_SCAN_SUFFIXES)):
        rel = _to_rel(root, path)
        if not rel or not _should_scan_rel_path(rel, include_tests=include_tests):
            continue
        yield path


def _iter_explicit_paths(*, paths: List[Path], root: Path, include_tests: bool) -> Iterable[Path]:
    """Iterate explicitly requested audit scope paths."""
    seen = set()
    for item in paths:
        path = item if item.is_absolute() else (root / item)
        candidates = path.rglob('*.py') if path.is_dir() else [path]
        for candidate in candidates:
            if candidate.suffix.lower() not in _SCAN_SUFFIXES:
                continue
            rel = _to_rel(root, candidate)
            if not rel or not _should_scan_rel_path(rel, include_tests=include_tests):
                continue
            if rel in seen:
                continue
            seen.add(rel)
            yield candidate


def _scan_repo(
    *,
    root: Path,
    include_tests: bool,
    paths: Optional[List[Path]] = None,
) -> List[Dict[str, object]]:
    """Scan repository paths for lifecycle governance signals."""
    findings: List[Dict[str, object]] = []
    candidates = (
        _iter_explicit_paths(paths=paths, root=root, include_tests=include_tests)
        if paths
        else _iter_scan_paths(root=root, include_tests=include_tests)
    )
    for path in candidates:
        rel = _to_rel(root, path)
        if not rel:
            continue
        try:
            text = read_text(path, encoding='utf-8')
        except OSError:
            continue
        file_findings = _scan_file(rel_path=rel, text=text)
        findings.extend(file_findings)
        if len(findings) >= _MAX_FINDINGS:
            break
    findings = _deduplicate_findings(findings)
    findings.sort(
        key=lambda row: (
            _severity_rank(str(row.get('severity') or 'low')),
            str(row.get('path') or ''),
            int(row.get('line') or 0),
            str(row.get('signal') or ''),
        )
    )
    return findings[:_MAX_FINDINGS]


def _scan_file(*, rel_path: str, text: str) -> List[Dict[str, object]]:
    """Scan one file text and return lifecycle findings."""
    lines = text.splitlines()
    out: List[Dict[str, object]] = []
    managed = rel_path in MANAGED_PROCESS_LIFECYCLE_ALLOWLIST
    has_sleep = 'time.sleep(' in text
    for idx, line in enumerate(lines, 1):
        line_findings = _scan_line(rel_path=rel_path, line_no=idx, line=line, managed=managed)
        out.extend(line_findings)
    if has_sleep:
        for idx, line in enumerate(lines, 1):
            if not re.search(r'\bwhile\s+True\s*:', line):
                continue
            out.append(
                _finding(
                    path=rel_path,
                    line=idx,
                    signal='persistent_loop',
                    severity='medium',
                    managed=managed,
                    description='Potential long-running loop detected.',
                )
            )
            break
    return out


def _scan_line(
    *,
    rel_path: str,
    line_no: int,
    line: str,
    managed: bool,
) -> List[Dict[str, object]]:
    """Scan one line against signal patterns."""
    out: List[Dict[str, object]] = []
    for spec in _SIGNALS:
        signal = str(spec['signal'])
        pattern = spec['pattern']
        if not isinstance(pattern, _REGEX_PATTERN_TYPE):
            continue
        if not pattern.search(line):
            continue
        severity = _resolve_severity(
            rel_path=rel_path,
            signal=signal,
            managed=managed,
            default=str(spec['severity']),
        )
        out.append(
            _finding(
                path=rel_path,
                line=line_no,
                signal=signal,
                severity=severity,
                managed=managed,
                description=str(spec['description']),
            )
        )
    return out


def _resolve_severity(*, rel_path: str, signal: str, managed: bool, default: str) -> str:
    """Resolve effective severity for one matched signal."""
    if signal == 'detached_spawn' and managed:
        return 'info'
    if signal == 'detached_spawn' and rel_path.startswith('tests/'):
        # Tests frequently include fixture literals for dangerous primitives.
        return 'medium'
    return str(default)


def _finding(
    *,
    path: str,
    line: int,
    signal: str,
    severity: str,
    managed: bool,
    description: str,
) -> Dict[str, object]:
    """Create one normalized finding row."""
    return {
        'path': path,
        'line': line,
        'signal': signal,
        'severity': severity,
        'managed': managed,
        'description': description,
        'recommendation': _recommendation(signal=signal, managed=managed),
    }


def _recommendation(*, signal: str, managed: bool) -> str:
    """Return remediation recommendation for a finding."""
    if signal == 'detached_spawn' and not managed:
        return 'Introduce explicit lifecycle manager (start/stop/status) with lock + heartbeat.'
    if signal in {'daemon_mode', 'persistent_loop'} and not managed:
        return 'Register this runtime under the autonomy service control-plane and expose health state.'
    return 'Keep lifecycle metadata (lock/pid/heartbeat/report) consistent and observable.'


def _summarize_findings(findings: Sequence[Dict[str, object]]) -> Dict[str, int]:
    """Build aggregate metrics from findings."""
    counts = {
        'total_findings': 0,
        'high': 0,
        'medium': 0,
        'low': 0,
        'info': 0,
        'managed': 0,
        'unmanaged': 0,
        'unmanaged_high': 0,
    }
    for item in findings:
        counts['total_findings'] += 1
        severity = str(item.get('severity') or 'low')
        if severity in counts:
            counts[severity] += 1
        managed = bool(item.get('managed'))
        if managed:
            counts['managed'] += 1
        else:
            counts['unmanaged'] += 1
            if severity == 'high':
                counts['unmanaged_high'] += 1
    return counts


def _render_markdown(payload: Dict[str, object]) -> str:
    """Render audit payload as Markdown."""
    metrics = payload.get('metrics')
    if not isinstance(metrics, dict):
        metrics = {}
    findings = payload.get('findings')
    if not isinstance(findings, list):
        findings = []
    lines = [
        '# Process Lifecycle Audit',
        '',
        '- Generated at: {0}'.format(payload.get('generated_at', '')),
        '- Total findings: {0}'.format(metrics.get('total_findings', 0)),
        '- Unmanaged high: {0}'.format(metrics.get('unmanaged_high', 0)),
        '',
    ]
    if not findings:
        lines.append('- No findings.')
        lines.append('')
        return '\n'.join(lines)
    for item in findings:
        if not isinstance(item, dict):
            continue
        lines.append(
            '- {0}:{1} | {2} | {3} | managed={4}'.format(
                item.get('path', ''),
                item.get('line', 0),
                item.get('signal', ''),
                item.get('severity', ''),
                item.get('managed', False),
            )
        )
        lines.append('  - note: {0}'.format(item.get('description', '')))
        lines.append('  - recommendation: {0}'.format(item.get('recommendation', '')))
    lines.append('')
    return '\n'.join(lines)


def _severity_rank(value: str) -> int:
    """Sort helper for severity order."""
    order = {'high': 0, 'medium': 1, 'low': 2, 'info': 3}
    return order.get(str(value).lower(), 4)


def _deduplicate_findings(findings: Sequence[Dict[str, object]]) -> List[Dict[str, object]]:
    """Drop duplicate findings emitted from overlapping signal heuristics."""
    unique: Dict[tuple, Dict[str, object]] = {}
    for row in findings:
        if not isinstance(row, dict):
            continue
        key = (
            str(row.get('path') or ''),
            int(row.get('line') or 0),
            str(row.get('signal') or ''),
        )
        existing = unique.get(key)
        if existing is None:
            unique[key] = row
            continue
        if _severity_rank(str(row.get('severity') or 'low')) < _severity_rank(
            str(existing.get('severity') or 'low')
        ):
            unique[key] = row
    return list(unique.values())


def _to_rel(root: Path, path: Path) -> str:
    """Return normalized repo-relative path or empty string."""
    try:
        rel = path.resolve().relative_to(root.resolve())
    except ValueError:
        return ''
    return rel.as_posix()


def _utc_now() -> str:
    """Return UTC timestamp."""
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
