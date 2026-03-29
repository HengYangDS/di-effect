"""Discover and optionally apply style/readability opportunities.

The command builds on the style SSOT in `.config/lint/toml/format-style.toml`
and existing formatters/lints, then offers a safe auto-fix loop:
1. Discover opportunities.
2. Apply deterministic fixes when `--apply` is enabled.
3. Re-scan and emit a machine-readable report.
"""

# ============================================================================
# Imports
# ============================================================================

import json
import re
import shutil
from datetime import datetime
from datetime import timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence
from typing import Set
from typing import Tuple

from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.process.commands import build_module_command
from di_effect_tooling.process.commands import run_command
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.collaboration_artifact_defaults import (
    MAINTENANCE_STYLE_OPPORTUNITIES_JSON,
)
from di_effect_tooling.repo.root import repo_root
from scripts.checks import check_config_layout
from scripts.maintenance import external_quality_tools

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
DEFAULT_SCOPE = ['.config/lint', '.github/workflows', 'scripts', 'tools']
DEFAULT_REPORT_JSON = Path(MAINTENANCE_STYLE_OPPORTUNITIES_JSON)
INLINE_ARRAY_ISSUE_RE = re.compile(
    r'^(?P<path>.+?\.toml):(?P<line>\d+)\s+inline arrays with >=\s*(?P<min>\d+)\s+items must be multiline$'
)
MDFORMAT_UNFORMATTED_RE = re.compile(r'^File "(?P<path>.+)" is not formatted\.$')
ACTIONLINT_DIAGNOSTIC_RE = re.compile(
    r'^(?P<path>.+?):(?P<line>\d+):(?P<column>\d+):\s*(?P<message>.+)$'
)
HADOLINT_DIAGNOSTIC_RE = re.compile(
    r'^(?P<path>.+?):(?P<line>\d+)(?::(?P<column>\d+))?\s+(?P<message>.+)$'
)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Discover style opportunities and optionally apply deterministic fixes.',
    add_completion=False,
)

SCOPE_OPTION = typer.Option(
    None,
    '--scope',
    help='Scope path (repeatable). Defaults to .config/lint.',
)
APPLY_OPTION = typer.Option(
    False,
    '--apply',
    help='Apply deterministic fixes for discovered opportunities.',
)
STRICT_OPTION = typer.Option(
    False,
    '--strict',
    help='Exit non-zero when unresolved opportunities remain after run.',
)
REPORT_JSON_OPTION = typer.Option(
    str(DEFAULT_REPORT_JSON),
    '--report-json',
    help='Output report path (JSON).',
)


@app.command()
def run(  # noqa: PLR0913
    ctx: typer.Context,
    scope: Optional[List[str]] = SCOPE_OPTION,
    apply_fixes: bool = APPLY_OPTION,
    strict: bool = STRICT_OPTION,
    report_json: str = REPORT_JSON_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run style opportunity discovery and optional auto-fix."""
    args = SimpleNamespace(
        scope=scope or list(DEFAULT_SCOPE),
        apply_fixes=apply_fixes,
        strict=strict,
        report_json=report_json,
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


# Additional helper group: discovery/parsing.


def _run(args: SimpleNamespace) -> int:
    """Execute discovery/apply loop and write report."""
    root = repo_root()
    scope_paths = _resolve_scope_paths(root, args.scope)

    initial = _discover(root, scope_paths)
    apply_steps: List[Dict[str, object]] = []
    final = initial

    if args.apply_fixes:
        apply_steps = _apply(root, initial)
        final = _discover(root, scope_paths)

    payload = {
        'generated_at': _utc_now(),
        'scope': [str(path.relative_to(root).as_posix()) for path in scope_paths],
        'apply': bool(args.apply_fixes),
        'initial': initial,
        'apply_steps': apply_steps,
        'final': final,
    }
    report_path = root / args.report_json
    _write_json(report_path, payload)

    initial_count = len(initial['opportunities']) + len(initial['blockers'])
    final_count = len(final['opportunities']) + len(final['blockers'])
    emit_line(
        'Style opportunities: initial={0}, final={1}, report={2}'.format(
            initial_count,
            final_count,
            report_path,
        )
    )

    apply_failed = any(step.get('status') == 'failed' for step in apply_steps)
    if apply_failed:
        return 1
    if args.strict and final_count > 0:
        return 1
    return 0


def _discover(root: Path, scope_paths: Sequence[Path]) -> Dict[str, object]:
    """Discover opportunities and unresolved blockers in the current workspace."""
    opportunities: List[Dict[str, object]] = []
    blockers: List[Dict[str, object]] = []
    tooling: List[Dict[str, object]] = []

    config_issues = check_config_layout._check_format_style_consistency(root)  # noqa: SLF001
    inline_opps, config_blockers = _classify_config_issues(config_issues, scope_paths)
    opportunities.extend(inline_opps)
    blockers.extend(config_blockers)

    markdown_scope_args = [str(path.relative_to(root).as_posix()) for path in scope_paths]
    md_command = build_module_command(
        'scripts.run.run_markdown_format', '--check', *markdown_scope_args
    )
    md_result = run_command(md_command, cwd=root, capture_output=True)
    markdown_opps = _parse_mdformat_unformatted_files(
        md_result.stdout or '',
        md_result.stderr or '',
        root=root,
        scope_paths=scope_paths,
    )
    opportunities.extend(markdown_opps)
    if md_result.returncode not in (0, 1):
        blockers.append(
            {
                'kind': 'markdown-format-check-error',
                'message': 'run_markdown_format --check failed unexpectedly',
                'returncode': md_result.returncode,
            }
        )
    shell_opps, shell_blockers, shell_tooling = _discover_shell_format_opportunities(
        root,
        scope_paths,
    )
    opportunities.extend(shell_opps)
    blockers.extend(shell_blockers)
    tooling.append(shell_tooling)
    workflow_opps, workflow_blockers, workflow_tooling = _discover_actionlint_opportunities(
        root,
        scope_paths,
    )
    opportunities.extend(workflow_opps)
    blockers.extend(workflow_blockers)
    tooling.append(workflow_tooling)
    docker_opps, docker_blockers, docker_tooling = _discover_hadolint_opportunities(
        root,
        scope_paths,
    )
    opportunities.extend(docker_opps)
    blockers.extend(docker_blockers)
    tooling.append(docker_tooling)

    return {
        'opportunities': opportunities,
        'blockers': blockers,
        'tooling': tooling,
        'summary': _build_summary(opportunities, blockers),
    }


def _apply(root: Path, discovery: Dict[str, object]) -> List[Dict[str, object]]:
    """Apply deterministic fixes for supported opportunity kinds."""
    steps: List[Dict[str, object]] = []
    opportunities = discovery.get('opportunities')
    if not isinstance(opportunities, list):
        return steps

    toml_files = sorted(
        {
            str(item.get('path'))
            for item in opportunities
            if isinstance(item, dict) and item.get('kind') == 'lint-toml-inline-array'
        }
    )
    markdown_files = sorted(
        {
            str(item.get('path'))
            for item in opportunities
            if isinstance(item, dict) and item.get('kind') == 'markdown-not-formatted'
        }
    )
    shell_files = sorted(
        {
            str(item.get('path'))
            for item in opportunities
            if isinstance(item, dict) and item.get('kind') == 'shell-not-formatted'
        }
    )

    if toml_files:
        command = build_module_command('pre_commit', 'run', 'taplo-format', '--files', *toml_files)
        result = run_command(command, cwd=root, capture_output=True)
        # pre-commit returns 1 when files were modified by formatter; treat as success.
        status = 'ok' if result.returncode in (0, 1) else 'failed'
        steps.append(
            {
                'name': 'taplo-format',
                'status': status,
                'returncode': result.returncode,
                'targets': toml_files,
            }
        )

    if markdown_files:
        command = build_module_command('scripts.run.run_markdown_format', *markdown_files)
        result = run_command(command, cwd=root, capture_output=True)
        steps.append(
            {
                'name': 'markdown-format',
                'status': 'ok' if result.returncode == 0 else 'failed',
                'returncode': result.returncode,
                'targets': markdown_files,
            }
        )

    if shell_files and shutil.which('shfmt'):
        command = ['shfmt', '-w', *[str(root / Path(path)) for path in shell_files]]
        result = run_command(command, cwd=root, capture_output=True)
        steps.append(
            {
                'name': 'shfmt',
                'status': 'ok' if result.returncode == 0 else 'failed',
                'returncode': result.returncode,
                'targets': shell_files,
            }
        )

    return steps


# ============================================================================
# Helpers
# ============================================================================


def _discover_shell_format_opportunities(
    root: Path,
    scope_paths: Sequence[Path],
) -> Tuple[List[Dict[str, object]], List[Dict[str, object]], Dict[str, object]]:
    """Discover shell formatting opportunities via shfmt when available."""
    targets = [
        rel for rel in _list_shell_style_targets(root) if _path_in_scope(root, rel, scope_paths)
    ]
    available = shutil.which('shfmt') is not None
    tooling = {
        'tool': 'shfmt',
        'available': available,
        'scanned_targets': len(targets),
        'auto_fix': True,
    }
    if not available or not targets:
        tooling['skipped_reason'] = 'tool_unavailable' if not available else 'no_targets'
        return [], [], tooling
    command = ['shfmt', '-l', *[str(root / rel) for rel in targets]]
    result = run_command(command, cwd=root, capture_output=True)
    opportunities = _parse_path_listing_output(
        result.stdout or '',
        root=root,
        scope_paths=scope_paths,
        kind='shell-not-formatted',
        auto_fix='shfmt',
    )
    tooling['findings'] = len(opportunities)
    tooling['returncode'] = result.returncode
    blockers: List[Dict[str, object]] = []
    if result.returncode not in (0, 1):
        blockers.append(
            {
                'kind': 'shell-format-check-error',
                'message': 'shfmt -l failed unexpectedly',
                'returncode': result.returncode,
            }
        )
    return opportunities, blockers, tooling


def _discover_actionlint_opportunities(
    root: Path,
    scope_paths: Sequence[Path],
) -> Tuple[List[Dict[str, object]], List[Dict[str, object]], Dict[str, object]]:
    """Discover GitHub workflow lint opportunities via actionlint when available."""
    targets = [
        rel for rel in _list_workflow_style_targets(root) if _path_in_scope(root, rel, scope_paths)
    ]
    available = shutil.which('actionlint') is not None
    tooling = {
        'tool': 'actionlint',
        'available': available,
        'scanned_targets': len(targets),
        'auto_fix': False,
    }
    if not available or not targets:
        tooling['skipped_reason'] = 'tool_unavailable' if not available else 'no_targets'
        return [], [], tooling
    command = ['actionlint', *[str(root / rel) for rel in targets]]
    result = run_command(command, cwd=root, capture_output=True)
    opportunities = _parse_diagnostic_output(
        result.stdout or '',
        result.stderr or '',
        root=root,
        scope_paths=scope_paths,
        regex=ACTIONLINT_DIAGNOSTIC_RE,
        kind='github-workflow-lint',
        tool='actionlint',
        auto_fix=None,
    )
    tooling['findings'] = len(opportunities)
    tooling['returncode'] = result.returncode
    blockers: List[Dict[str, object]] = []
    if result.returncode not in (0, 1):
        blockers.append(
            {
                'kind': 'github-workflow-lint-error',
                'message': 'actionlint failed unexpectedly',
                'returncode': result.returncode,
            }
        )
    return opportunities, blockers, tooling


def _discover_hadolint_opportunities(
    root: Path,
    scope_paths: Sequence[Path],
) -> Tuple[List[Dict[str, object]], List[Dict[str, object]], Dict[str, object]]:
    """Discover Dockerfile lint opportunities via hadolint when available."""
    targets = [
        rel
        for rel in _list_dockerfile_style_targets(root)
        if _path_in_scope(root, rel, scope_paths)
    ]
    available = shutil.which('hadolint') is not None
    tooling = {
        'tool': 'hadolint',
        'available': available,
        'scanned_targets': len(targets),
        'auto_fix': False,
    }
    if not available or not targets:
        tooling['skipped_reason'] = 'tool_unavailable' if not available else 'no_targets'
        return [], [], tooling
    opportunities: List[Dict[str, object]] = []
    blockers: List[Dict[str, object]] = []
    hadolint_failures = 0
    for rel in targets:
        command = ['hadolint', str(root / rel)]
        result = run_command(command, cwd=root, capture_output=True)
        opportunities.extend(
            _parse_diagnostic_output(
                result.stdout or '',
                result.stderr or '',
                root=root,
                scope_paths=scope_paths,
                regex=HADOLINT_DIAGNOSTIC_RE,
                kind='dockerfile-lint',
                tool='hadolint',
                auto_fix=None,
            )
        )
        if result.returncode not in (0, 1):
            hadolint_failures += 1
            blockers.append(
                {
                    'kind': 'dockerfile-lint-error',
                    'message': 'hadolint failed unexpectedly for {0}'.format(rel.as_posix()),
                    'returncode': result.returncode,
                }
            )
    tooling['findings'] = len(opportunities)
    tooling['returncode'] = 1 if opportunities else 0
    tooling['command_failures'] = hadolint_failures
    return opportunities, blockers, tooling


def _parse_path_listing_output(
    output: str,
    *,
    root: Path,
    scope_paths: Sequence[Path],
    kind: str,
    auto_fix: Optional[str],
) -> List[Dict[str, object]]:
    """Parse file-per-line output from tools like shfmt -l."""
    opportunities: List[Dict[str, object]] = []
    seen: Set[str] = set()
    for line in output.splitlines():
        rel_path = _to_rel_path(line.strip(), root)
        if rel_path is None:
            continue
        rel_text = rel_path.as_posix()
        if rel_text in seen:
            continue
        if not _path_in_scope(root, rel_path, scope_paths):
            continue
        seen.add(rel_text)
        opportunities.append(
            {
                'kind': kind,
                'path': rel_text,
                'message': line.strip(),
                'auto_fix': auto_fix,
            }
        )
    return opportunities


def _parse_diagnostic_output(
    stdout: str,
    stderr: str,
    *,
    root: Path,
    scope_paths: Sequence[Path],
    regex: re.Pattern,
    kind: str,
    tool: str,
    auto_fix: Optional[str],
) -> List[Dict[str, object]]:
    """Parse line-oriented diagnostics from external quality tools."""
    opportunities: List[Dict[str, object]] = []
    seen: Set[str] = set()
    for line in '\n'.join([stdout, stderr]).splitlines():
        match = regex.match(line.strip())
        if not match:
            continue
        rel_path = _to_rel_path(match.group('path'), root)
        if rel_path is None or not _path_in_scope(root, rel_path, scope_paths):
            continue
        rel_text = rel_path.as_posix()
        issue_key = '{0}:{1}:{2}:{3}'.format(
            rel_text,
            match.groupdict().get('line') or '',
            match.groupdict().get('column') or '',
            match.groupdict().get('message') or '',
        )
        if issue_key in seen:
            continue
        seen.add(issue_key)
        row = {
            'kind': kind,
            'path': rel_text,
            'message': match.group('message').strip(),
            'auto_fix': auto_fix,
            'tool': tool,
        }
        if match.groupdict().get('line'):
            row['line'] = int(match.group('line'))
        if match.groupdict().get('column'):
            row['column'] = int(match.group('column'))
        opportunities.append(row)
    return opportunities


def _list_workflow_style_targets(root: Path) -> List[Path]:
    """List repo-relative GitHub workflow files for style/audit checks."""
    return external_quality_tools._list_workflow_style_targets(root)


def _list_shell_style_targets(root: Path) -> List[Path]:
    """List repo-relative shell-script targets for style/audit checks."""
    return external_quality_tools._list_shell_style_targets(root)


def _list_dockerfile_style_targets(root: Path) -> List[Path]:
    """List repo-relative Dockerfile targets for style/audit checks."""
    return external_quality_tools._list_dockerfile_style_targets(root)


def _classify_config_issues(
    issues: Sequence[str],
    scope_paths: Sequence[Path],
) -> Tuple[List[Dict[str, object]], List[Dict[str, object]]]:
    """Split config issues into auto-fixable opportunities and blockers."""
    opportunities: List[Dict[str, object]] = []
    blockers: List[Dict[str, object]] = []
    root = repo_root()
    for issue in issues:
        inline_match = INLINE_ARRAY_ISSUE_RE.match(issue)
        if inline_match:
            rel = Path(inline_match.group('path')).as_posix()
            if _path_in_scope(root, Path(rel), scope_paths):
                opportunities.append(
                    {
                        'kind': 'lint-toml-inline-array',
                        'path': rel,
                        'line': int(inline_match.group('line')),
                        'message': issue,
                        'auto_fix': 'taplo-format',
                    }
                )
            continue
        blockers.append(
            {
                'kind': 'config-style-drift',
                'message': issue,
                'auto_fix': None,
            }
        )
    return opportunities, blockers


def _parse_mdformat_unformatted_files(
    stdout: str,
    stderr: str,
    *,
    root: Path,
    scope_paths: Sequence[Path],
) -> List[Dict[str, object]]:
    """Parse `run_markdown_format --check` output for unformatted files."""
    opportunities: List[Dict[str, object]] = []
    combined = '\n'.join([stdout, stderr]).splitlines()
    seen: Set[str] = set()
    for line in combined:
        match = MDFORMAT_UNFORMATTED_RE.match(line.strip())
        if not match:
            continue
        rel_path = _to_rel_path(match.group('path'), root)
        if rel_path is None:
            continue
        rel_text = rel_path.as_posix()
        if rel_text in seen:
            continue
        if not _path_in_scope(root, rel_path, scope_paths):
            continue
        seen.add(rel_text)
        opportunities.append(
            {
                'kind': 'markdown-not-formatted',
                'path': rel_text,
                'message': line.strip(),
                'auto_fix': 'run_markdown_format',
            }
        )
    return opportunities


def _to_rel_path(raw_path: str, root: Path) -> Optional[Path]:
    """Convert absolute/relative path text to a repo-relative path."""
    path = Path(raw_path)
    candidate = (root / path).resolve() if not path.is_absolute() else path.resolve()
    try:
        return candidate.relative_to(root)
    except ValueError:
        return None


def _resolve_scope_paths(root: Path, raw_scopes: Sequence[str]) -> List[Path]:
    """Resolve and normalize scope paths relative to repository root."""
    resolved: List[Path] = []
    seen: Set[str] = set()
    for raw in raw_scopes:
        candidate = Path(raw)
        absolute = candidate if candidate.is_absolute() else (root / candidate)
        normalized = absolute.resolve()
        try:
            rel_text = normalized.relative_to(root).as_posix()
        except ValueError:
            continue
        if rel_text in seen:
            continue
        seen.add(rel_text)
        resolved.append(normalized)
    if not resolved:
        return [root / '.config/lint']
    return sorted(resolved)


def _path_in_scope(root: Path, rel_path: Path, scope_paths: Sequence[Path]) -> bool:
    """Return whether a repository-relative path is under any configured scope."""
    for scope in scope_paths:
        try:
            rel_abs = (root / rel_path).resolve()
            rel_abs.relative_to(scope)
            return True
        except ValueError:
            continue
    return False


def _build_summary(
    opportunities: Sequence[Dict[str, object]], blockers: Sequence[Dict[str, object]]
) -> Dict[str, int]:
    """Build summary counters by opportunity kind."""
    summary: Dict[str, int] = {}
    for item in opportunities:
        kind = str(item.get('kind') or 'unknown')
        summary[kind] = summary.get(kind, 0) + 1
    if blockers:
        summary['blockers'] = len(blockers)
    return summary


# Additional helper group: report/serialization.


def _write_json(path: Path, payload: Dict[str, object]) -> None:
    """Write JSON payload to path."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=True) + '\n',
        encoding='utf-8',
    )


def _utc_now() -> str:
    """Return current UTC timestamp string."""
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
