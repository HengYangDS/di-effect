"""Discover and apply collaboration hardening opportunities."""

# ============================================================================
# Imports
# ============================================================================

import json
import os
import re
import sys
from datetime import datetime
from datetime import timezone
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.process.commands import run_command
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.collaboration_artifact_defaults import (
    COMPLIANCE_COLLABORATION_HARDENING_JSON,
)
from di_effect_tooling.repo.collaboration_artifact_defaults import (
    COMPLIANCE_COLLABORATION_HARDENING_MARKDOWN,
)
from di_effect_tooling.repo.pythonpath import apply_pythonpath
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

HOSTED_CI_IGNORE_LINES = [
    '/.github/workflows/ci.yml',
    '/.gitlab-ci.yml',
]
HOSTED_CI_IGNORE_HEADER = [
    '# ==============================================================================',
    '# Optional Hosted CI Outputs (generated from .config/ci/*.template)',
    '# ==============================================================================',
]

DEFAULT_OUTPUT_JSON = COMPLIANCE_COLLABORATION_HARDENING_JSON
DEFAULT_OUTPUT_MARKDOWN = COMPLIANCE_COLLABORATION_HARDENING_MARKDOWN
OPPORTUNITY_ENGINE_TARGETS = (
    'scripts/maintenance/opportunity_engine.py',
    'scripts/maintenance/auto_optimize_docs.py',
)
OPPORTUNITY_ENGINE_REWRITE_PROBES = (
    (
        'sync_cli_inventory_check',
        [sys.executable, '-m', 'scripts.sync.sync_cli_inventory', '--check', '--no-cache'],
    ),
    (
        'generate_completions_check',
        [sys.executable, '-m', 'scripts.generate.generate_completions', '--check'],
    ),
    (
        'discover_refactor_opportunities',
        [sys.executable, '-m', 'scripts.maintenance.discover_refactor_opportunities'],
    ),
    (
        'sync_refactor_opportunity_tasks_dry',
        [sys.executable, '-m', 'scripts.maintenance.sync_refactor_opportunity_tasks'],
    ),
)

PRE_PUSH_HOOK_RELATIVE = Path('.githooks/pre-push')
PRE_PUSH_HOOK_REQUIRED_MARKERS = (
    (
        'guard lock path',
        "PRE_PUSH_GUARD_RELATIVE = Path('var/tools/autonomous/locks/pre-push.lock')",
    ),
    (
        'step planner delegation',
        'from _pre_push_flow import _build_pre_push_steps as _build_pre_push_steps_impl',
    ),
    (
        'serial step delegation',
        'from _pre_push_execution import _run_named_step as _run_named_step_impl',
    ),
    (
        'parallel step delegation',
        'from _pre_push_execution import _run_parallel_named_steps as _run_parallel_named_steps_impl',
    ),
    (
        'docker gate decision',
        'needs_docker_gate = _steps_require_docker_gate(plan_steps, host_mode=host_mode)',
    ),
    (
        'host-safe skip notice',
        'all runnable steps are host-safe; skipping docker gate startup.',
    ),
    (
        'strict template marker',
        "PRE_PUSH_STRICT_TEMPLATE_MARKER = '--check-hosted-templates'",
    ),
)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Discover and apply collaboration hardening opportunities.', add_completion=False
)


@app.command()
def run(
    ctx: typer.Context,
    apply: bool = typer.Option(
        False,
        '--apply',
        help='Apply safe fixes for detected opportunities.',
    ),
    refresh_cli_metadata: bool = typer.Option(
        True,
        '--refresh-cli-metadata/--no-refresh-cli-metadata',
        help='Check/fix CLI inventory and completion artifacts.',
    ),
    fail_on_open: bool = typer.Option(
        False,
        '--fail-on-open',
        help='Exit non-zero when open opportunities remain.',
    ),
    output_json: str = typer.Option(
        DEFAULT_OUTPUT_JSON,
        '--output-json',
        help='Path for machine-readable hardening report.',
    ),
    output_markdown: str = typer.Option(
        DEFAULT_OUTPUT_MARKDOWN,
        '--output-markdown',
        help='Path for markdown hardening report.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run collaboration hardening discovery and optional fixes."""
    args = SimpleNamespace(
        apply=apply,
        refresh_cli_metadata=refresh_cli_metadata,
        fail_on_open=fail_on_open,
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
    root = repo_root()
    findings = _run_checks(
        root=root, apply=args.apply, refresh_cli_metadata=args.refresh_cli_metadata
    )
    payload = _build_payload(findings=findings, apply=args.apply, root=root)
    _write_reports(
        payload=payload,
        json_path=root / args.output_json,
        markdown_path=root / args.output_markdown,
    )
    _emit_summary(payload)
    if args.fail_on_open and int(payload['summary']['open']) > 0:
        return 1
    return 0


# ============================================================================
# Helpers
# ============================================================================


def _utc_now() -> str:
    """Return UTC timestamp."""
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def _run_checks(*, root: Path, apply: bool, refresh_cli_metadata: bool) -> List[Dict[str, object]]:
    """Run hardening checks."""
    findings = []
    findings.append(
        _check_text_contains(
            rule_id='spectral_pinned',
            title='Pre-commit Spectral command is version-pinned',
            path=root / '.pre-commit-config.yaml',
            required=['@stoplight/spectral-cli@'],
        )
    )
    findings.append(
        _check_text_contains(
            rule_id='dev_install_lock_first',
            title='justfile dev-install uses lockfile-first fallback',
            path=root / 'justfile',
            required=['requirements-dev.lock', 'requirements-dev.txt'],
        )
    )
    findings.append(
        _check_text_contains(
            rule_id='env_bootstrap_lock_first',
            title='bootstrap_env includes lockfile-first install commands',
            path=root / 'scripts' / 'env' / 'bootstrap_env.py',
            required=['requirements-dev.lock', 'requirements-dev.txt'],
        )
    )
    findings.append(
        _check_text_contains(
            rule_id='getting_started_present',
            title='One-page onboarding exists and uses lockfiles',
            path=root / 'docs' / 'onboarding/getting-started.md',
            required=['requirements-dev.lock', 'requirements-optional-pydantic1.lock'],
        )
    )
    findings.append(
        _check_exists(
            rule_id='node_version_present',
            title='Node version pin file exists',
            path=root / '.node-version',
        )
    )
    findings.append(
        _check_text_contains(
            rule_id='gitlab_template_uses_node_version',
            title='GitLab CI template installs Node from .node-version',
            path=root / '.config' / 'ci' / 'gitlab-ci.yml.template',
            required=['NODE_MAJOR="$(cat .node-version)"'],
        )
    )
    findings.append(
        _check_text_contains(
            rule_id='local_ci_entrypoint',
            title='justfile CI targets use cross-platform run_ci_pipeline entrypoint',
            path=root / 'justfile',
            required=[
                'scripts.run.run_ci_pipeline --mode full',
                'scripts.run.run_ci_pipeline --mode fast',
            ],
        )
    )
    findings.append(_ensure_hosted_ci_ignores(root=root, apply=apply))
    findings.append(_ensure_pre_push_hook(root=root, apply=apply))
    findings.append(_ensure_opportunity_engine_contract(root=root, apply=apply))
    findings.append(_probe_opportunity_engine_rewrites(root=root, apply=apply))
    if refresh_cli_metadata:
        findings.append(
            _check_command_drift(
                root=root,
                rule_id='cli_inventory_freshness',
                title='CLI inventory is in sync',
                check_command=[
                    sys.executable,
                    '-m',
                    'scripts.sync.sync_cli_inventory',
                    '--check',
                    '--no-cache',
                ],
                fix_command=[sys.executable, '-m', 'scripts.sync.sync_cli_inventory', '--no-cache'],
                apply=apply,
            )
        )
        findings.append(
            _check_command_drift(
                root=root,
                rule_id='cli_completions_freshness',
                title='CLI completion artifacts are up to date',
                check_command=[
                    sys.executable,
                    '-m',
                    'scripts.generate.generate_completions',
                    '--check',
                ],
                fix_command=[sys.executable, '-m', 'scripts.generate.generate_completions'],
                apply=apply,
            )
        )
    return findings


def _status_counts(findings: List[Dict[str, object]]) -> Dict[str, int]:
    """Aggregate finding counts by status."""
    summary = {'pass': 0, 'fixed': 0, 'open': 0, 'error': 0}
    for item in findings:
        status = str(item.get('status', 'error'))
        if status not in summary:
            summary['error'] += 1
            continue
        summary[status] += 1
    return summary


def _build_payload(
    *, findings: List[Dict[str, object]], apply: bool, root: Path
) -> Dict[str, object]:
    """Build report payload."""
    return {
        'generated_at': _utc_now(),
        'root': str(root),
        'apply': apply,
        'summary': _status_counts(findings),
        'findings': findings,
    }


def _write_reports(*, payload: Dict[str, object], json_path: Path, markdown_path: Path) -> None:
    """Write JSON and markdown reports."""
    json_path.parent.mkdir(parents=True, exist_ok=True)
    markdown_path.parent.mkdir(parents=True, exist_ok=True)
    write_text(
        json_path,
        json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=True) + '\n',
        encoding='utf-8',
        newline='\n',
    )
    write_text(
        markdown_path,
        _render_markdown(payload),
        encoding='utf-8',
        newline='\n',
    )


def _render_markdown(payload: Dict[str, object]) -> str:
    """Render markdown report."""
    summary = payload.get('summary', {})
    findings = payload.get('findings', [])
    lines = [
        '# Collaboration Hardening Report',
        '',
        f'- Generated at: {payload.get("generated_at", "")}',
        f'- Root: `{payload.get("root", "")}`',
        f'- Apply mode: `{payload.get("apply", False)}`',
        '',
        '## Summary',
        '',
        '| Status | Count |',
        '| ------ | ----- |',
        f'| pass | {summary.get("pass", 0)} |',
        f'| fixed | {summary.get("fixed", 0)} |',
        f'| open | {summary.get("open", 0)} |',
        f'| error | {summary.get("error", 0)} |',
        '',
        '## Findings',
        '',
        '| Rule | Status | Fixable | Details |',
        '| ---- | ------ | ------- | ------- |',
    ]
    for item in findings:
        rule_id = str(item.get('id', 'unknown'))
        status = str(item.get('status', 'error'))
        fixable = bool(item.get('fixable', False))
        details = str(item.get('details', '')).replace('|', '\\|')
        lines.append(f'| `{rule_id}` | {status} | {fixable} | {details} |')
    lines.append('')
    return '\n'.join(lines)


def _emit_summary(payload: Dict[str, object]) -> None:
    """Emit terminal summary."""
    summary = payload.get('summary', {})
    emit_line('Collaboration hardening summary:')
    emit_line(f'- pass={summary.get("pass", 0)}')
    emit_line(f'- fixed={summary.get("fixed", 0)}')
    emit_line(f'- open={summary.get("open", 0)}')
    emit_line(f'- error={summary.get("error", 0)}')


def _check_exists(*, rule_id: str, title: str, path: Path) -> Dict[str, object]:
    """Check file presence."""
    if path.exists():
        return _finding(rule_id=rule_id, title=title, status='pass', details=str(path))
    return _finding(
        rule_id=rule_id,
        title=title,
        status='open',
        fixable=False,
        details=f'missing path: {path}',
    )


def _check_text_contains(
    *,
    rule_id: str,
    title: str,
    path: Path,
    required: Sequence[str],
) -> Dict[str, object]:
    """Check text file for required substrings."""
    if not path.exists():
        return _finding(
            rule_id=rule_id,
            title=title,
            status='open',
            fixable=False,
            details=f'missing path: {path}',
        )
    text = read_text(path, encoding='utf-8-sig')
    missing = [item for item in required if item not in text]
    if not missing:
        return _finding(
            rule_id=rule_id, title=title, status='pass', details='all required patterns found'
        )
    return _finding(
        rule_id=rule_id,
        title=title,
        status='open',
        fixable=False,
        details='missing patterns: {0}'.format(', '.join(missing)),
    )


def _ensure_hosted_ci_ignores(*, root: Path, apply: bool) -> Dict[str, object]:
    """Ensure optional hosted CI outputs are ignored."""
    gitignore = root / '.gitignore'
    if not gitignore.exists():
        return _finding(
            rule_id='hosted_ci_outputs_ignored',
            title='Optional hosted CI outputs are ignored',
            status='open',
            fixable=True,
            details='missing .gitignore',
        )
    text = read_text(gitignore, encoding='utf-8-sig')
    present = {line.strip() for line in text.splitlines()}
    missing = [line for line in HOSTED_CI_IGNORE_LINES if line not in present]
    if not missing:
        return _finding(
            rule_id='hosted_ci_outputs_ignored',
            title='Optional hosted CI outputs are ignored',
            status='pass',
            details='ignore entries already present',
        )
    if not apply:
        return _finding(
            rule_id='hosted_ci_outputs_ignored',
            title='Optional hosted CI outputs are ignored',
            status='open',
            fixable=True,
            details='missing ignore entries: {0}'.format(', '.join(missing)),
        )
    _append_gitignore_entries(path=gitignore, missing_entries=missing)
    return _finding(
        rule_id='hosted_ci_outputs_ignored',
        title='Optional hosted CI outputs are ignored',
        status='fixed',
        fixable=True,
        details='added ignore entries: {0}'.format(', '.join(missing)),
    )


def _missing_pre_push_contract_markers(text: str) -> List[str]:
    """Return missing architectural markers for the thin pre-push entrypoint."""
    return [label for label, marker in PRE_PUSH_HOOK_REQUIRED_MARKERS if marker not in text]


def _load_canonical_pre_push_hook_payload(*, target_hook_path: Path) -> Tuple[str, str]:
    """Load the canonical pre-push hook payload from working tree or VCS."""
    source_path = SCRIPT_ROOT / PRE_PUSH_HOOK_RELATIVE
    if source_path.is_file() and source_path != target_hook_path:
        payload = read_text(source_path, encoding='utf-8-sig')
        return payload, str(source_path)
    code, stdout, stderr = _run_repo_command(
        root=SCRIPT_ROOT,
        command=['git', 'show', 'HEAD:{0}'.format(PRE_PUSH_HOOK_RELATIVE.as_posix())],
    )
    if code == 0 and stdout.strip():
        return stdout, 'git:HEAD:{0}'.format(PRE_PUSH_HOOK_RELATIVE.as_posix())
    details = _compact_process_output(stdout, stderr)
    message = 'unable to load canonical pre-push hook source: {0}'.format(
        details or 'git show failed'
    )
    raise RuntimeError(message)


def _ensure_pre_push_hook(*, root: Path, apply: bool) -> Dict[str, object]:
    """Ensure local pre-push hook exists for proactive hardening."""
    hook_path = root / PRE_PUSH_HOOK_RELATIVE
    if hook_path.exists():
        text = read_text(hook_path, encoding='utf-8-sig')
        missing = _missing_pre_push_contract_markers(text)
        if not missing:
            return _finding(
                rule_id='pre_push_local_gate',
                title='Pre-push local gate is configured',
                status='pass',
                details=str(hook_path),
            )
        if not apply:
            return _finding(
                rule_id='pre_push_local_gate',
                title='Pre-push local gate is configured',
                status='open',
                fixable=True,
                details='hook missing contract markers: {0}'.format(', '.join(missing)),
            )
    if not apply:
        return _finding(
            rule_id='pre_push_local_gate',
            title='Pre-push local gate is configured',
            status='open',
            fixable=True,
            details='missing hook: {0}'.format(hook_path),
        )
    try:
        payload, source_detail = _load_canonical_pre_push_hook_payload(target_hook_path=hook_path)
    except RuntimeError as exc:
        return _finding(
            rule_id='pre_push_local_gate',
            title='Pre-push local gate is configured',
            status='error',
            fixable=False,
            details=str(exc),
        )
    missing = _missing_pre_push_contract_markers(payload)
    if missing:
        return _finding(
            rule_id='pre_push_local_gate',
            title='Pre-push local gate is configured',
            status='error',
            fixable=False,
            details='canonical hook missing contract markers: {0}'.format(', '.join(missing)),
        )
    hook_path.parent.mkdir(parents=True, exist_ok=True)
    write_text(hook_path, payload, encoding='utf-8', newline='\n')
    return _finding(
        rule_id='pre_push_local_gate',
        title='Pre-push local gate is configured',
        status='fixed',
        fixable=True,
        details='synchronized hook from canonical source: {0}'.format(source_detail),
    )


def _ensure_opportunity_engine_contract(*, root: Path, apply: bool) -> Dict[str, object]:
    """Ensure docs opportunity engine stays on the public contract surface."""
    engine_path = root / 'scripts' / 'maintenance' / 'opportunity_engine.py'
    docs_path = root / 'scripts' / 'maintenance' / 'auto_optimize_docs.py'
    missing_paths = [str(path) for path in (engine_path, docs_path) if not path.exists()]
    if missing_paths:
        return _finding(
            rule_id='opportunity_engine_contract',
            title='Opportunity engine public contract is enforced',
            status='open',
            fixable=False,
            details='missing path(s): {0}'.format(', '.join(missing_paths)),
        )
    engine_text = read_text(engine_path, encoding='utf-8-sig')
    docs_text = read_text(docs_path, encoding='utf-8-sig')
    issues = _opportunity_engine_contract_issues(engine_text=engine_text, docs_text=docs_text)
    if not issues:
        return _finding(
            rule_id='opportunity_engine_contract',
            title='Opportunity engine public contract is enforced',
            status='pass',
            details='public contract is intact',
        )
    if not apply:
        return _finding(
            rule_id='opportunity_engine_contract',
            title='Opportunity engine public contract is enforced',
            status='open',
            fixable=True,
            details='; '.join(issues),
        )
    updated_engine = re.sub(
        r'^(\s*)def run_command_specs\(',
        r'\1def _run_command_specs(',
        engine_text,
        flags=re.MULTILINE,
    )
    updated_engine = re.sub(
        r'^(\s*)def execute_opportunity_cycle\(',
        r'\1def _execute_opportunity_cycle(',
        updated_engine,
        flags=re.MULTILINE,
    )
    updated_engine = re.sub(
        r'(?<!_)run_command_specs\(',
        '_run_command_specs(',
        updated_engine,
    )
    updated_engine = re.sub(
        r'(?<!_)execute_opportunity_cycle\(',
        '_execute_opportunity_cycle(',
        updated_engine,
    )
    updated_engine = re.sub(
        r'^\s*run_command_specs\s*=.*$',
        'run_command_specs = _run_command_specs',
        updated_engine,
        flags=re.MULTILINE,
    )
    updated_engine = re.sub(
        r'^\s*execute_opportunity_cycle\s*=.*$',
        'execute_opportunity_cycle = _execute_opportunity_cycle',
        updated_engine,
        flags=re.MULTILINE,
    )
    if not re.search(
        r'^\s*run_command_specs\s*=\s*_run_command_specs\s*$',
        updated_engine,
        flags=re.MULTILINE,
    ) or not re.search(
        r'^\s*execute_opportunity_cycle\s*=\s*_execute_opportunity_cycle\s*$',
        updated_engine,
        flags=re.MULTILINE,
    ):
        updated_engine = (
            updated_engine.rstrip()
            + '\n\n'
            + 'run_command_specs = _run_command_specs\n'
            + 'execute_opportunity_cycle = _execute_opportunity_cycle\n'
        )
    updated_docs = re.sub(
        r'^\s*from scripts\._internal\.opportunity_engine import _?execute_opportunity_cycle\s*$',
        'from scripts.maintenance.opportunity_engine import execute_opportunity_cycle',
        docs_text,
        flags=re.MULTILINE,
    )
    updated_docs = re.sub(
        r'^\s*from scripts\.maintenance\.opportunity_engine import _execute_opportunity_cycle\s*$',
        'from scripts.maintenance.opportunity_engine import execute_opportunity_cycle',
        updated_docs,
        flags=re.MULTILINE,
    )
    updated_docs = re.sub(
        r'\b_execute_opportunity_cycle\(',
        'execute_opportunity_cycle(',
        updated_docs,
    )
    if updated_engine != engine_text:
        write_text(engine_path, updated_engine, encoding='utf-8', newline='\n')
    if updated_docs != docs_text:
        write_text(docs_path, updated_docs, encoding='utf-8', newline='\n')
    final_engine = read_text(engine_path, encoding='utf-8-sig')
    final_docs = read_text(docs_path, encoding='utf-8-sig')
    final_issues = _opportunity_engine_contract_issues(
        engine_text=final_engine,
        docs_text=final_docs,
    )
    if final_issues:
        return _finding(
            rule_id='opportunity_engine_contract',
            title='Opportunity engine public contract is enforced',
            status='error',
            fixable=True,
            details='; '.join(final_issues),
        )
    return _finding(
        rule_id='opportunity_engine_contract',
        title='Opportunity engine public contract is enforced',
        status='fixed',
        fixable=True,
        details='rewrote opportunity engine/doc consumer to public aliases over private implementations',
    )


def _opportunity_engine_contract_issues(*, engine_text: str, docs_text: str) -> List[str]:
    """Collect public-contract drift issues for opportunity engine integration."""
    issues: List[str] = []
    if re.search(r'^\s*def run_command_specs\(', engine_text, flags=re.MULTILINE):
        issues.append('public def run_command_specs() detected')
    if re.search(r'^\s*def execute_opportunity_cycle\(', engine_text, flags=re.MULTILINE):
        issues.append('public def execute_opportunity_cycle() detected')
    if not re.search(r'^\s*def _run_command_specs\(', engine_text, flags=re.MULTILINE):
        issues.append('missing private def _run_command_specs()')
    if not re.search(r'^\s*def _execute_opportunity_cycle\(', engine_text, flags=re.MULTILINE):
        issues.append('missing private def _execute_opportunity_cycle()')
    if not re.search(
        r'^\s*run_command_specs\s*=\s*_run_command_specs\s*$',
        engine_text,
        flags=re.MULTILINE,
    ):
        issues.append('missing public alias run_command_specs = _run_command_specs')
    if not re.search(
        r'^\s*execute_opportunity_cycle\s*=\s*_execute_opportunity_cycle\s*$',
        engine_text,
        flags=re.MULTILINE,
    ):
        issues.append('missing public alias execute_opportunity_cycle = _execute_opportunity_cycle')
    if re.search(
        r'^\s*from scripts\._internal\.opportunity_engine import _?execute_opportunity_cycle\s*$',
        docs_text,
        flags=re.MULTILINE,
    ):
        issues.append('auto_optimize_docs imports internal opportunity_engine')
    if re.search(
        r'^\s*from scripts\.maintenance\.opportunity_engine import _execute_opportunity_cycle\s*$',
        docs_text,
        flags=re.MULTILINE,
    ):
        issues.append('auto_optimize_docs imports private _execute_opportunity_cycle')
    if not re.search(
        r'^\s*from scripts\.maintenance\.opportunity_engine import execute_opportunity_cycle\s*$',
        docs_text,
        flags=re.MULTILINE,
    ):
        issues.append('auto_optimize_docs missing execute_opportunity_cycle import')
    if re.search(r'\b_execute_opportunity_cycle\(', docs_text):
        issues.append('auto_optimize_docs calls private _execute_opportunity_cycle()')
    return issues


def _probe_opportunity_engine_rewrites(*, root: Path, apply: bool) -> Dict[str, object]:
    """Probe suspected commands and report if they rewrite opportunity engine targets."""
    before_hashes, missing = _collect_target_hashes(root=root, targets=OPPORTUNITY_ENGINE_TARGETS)
    if missing:
        return _finding(
            rule_id='opportunity_engine_rewrite_probe',
            title='Opportunity engine rewrite probes show no drift',
            status='open',
            fixable=False,
            details='missing target path(s): {0}'.format(', '.join(missing)),
        )
    probe_records = []
    drift_records = []
    for label, command in OPPORTUNITY_ENGINE_REWRITE_PROBES:
        code, _, _ = _run_repo_command(root=root, command=command)
        after_hashes, _ = _collect_target_hashes(root=root, targets=OPPORTUNITY_ENGINE_TARGETS)
        changed = _changed_target_paths(before=before_hashes, after=after_hashes)
        record = {
            'label': label,
            'exit_code': code,
            'changed': changed,
        }
        probe_records.append(record)
        if changed:
            drift_records.append(record)
        before_hashes = after_hashes

    if not drift_records:
        return _finding(
            rule_id='opportunity_engine_rewrite_probe',
            title='Opportunity engine rewrite probes show no drift',
            status='pass',
            details='; '.join(_render_probe_records(probe_records)),
        )

    drift_details = _format_drift_records(drift_records)
    engine_path = root / OPPORTUNITY_ENGINE_TARGETS[0]
    docs_path = root / OPPORTUNITY_ENGINE_TARGETS[1]
    engine_text = read_text(engine_path, encoding='utf-8-sig')
    docs_text = read_text(docs_path, encoding='utf-8-sig')
    issues = _opportunity_engine_contract_issues(engine_text=engine_text, docs_text=docs_text)
    if not apply:
        return _finding(
            rule_id='opportunity_engine_rewrite_probe',
            title='Opportunity engine rewrite probes show no drift',
            status='open',
            fixable=bool(issues),
            details=drift_details
            if not issues
            else '{0}; {1}'.format(drift_details, '; '.join(issues)),
        )
    if not issues:
        return _finding(
            rule_id='opportunity_engine_rewrite_probe',
            title='Opportunity engine rewrite probes show no drift',
            status='open',
            fixable=False,
            details='{0}; drift does not match known contract issues'.format(drift_details),
        )
    repaired = _ensure_opportunity_engine_contract(root=root, apply=True)
    final_engine = read_text(engine_path, encoding='utf-8-sig')
    final_docs = read_text(docs_path, encoding='utf-8-sig')
    final_issues = _opportunity_engine_contract_issues(
        engine_text=final_engine,
        docs_text=final_docs,
    )
    if final_issues:
        return _finding(
            rule_id='opportunity_engine_rewrite_probe',
            title='Opportunity engine rewrite probes show no drift',
            status='error',
            fixable=True,
            details='{0}; {1}'.format(drift_details, '; '.join(final_issues)),
        )
    repair_status = str(repaired.get('status', 'fixed'))
    return _finding(
        rule_id='opportunity_engine_rewrite_probe',
        title='Opportunity engine rewrite probes show no drift',
        status='fixed' if repair_status in {'fixed', 'pass'} else 'error',
        fixable=True,
        details='{0}; auto-repaired via opportunity_engine_contract'.format(drift_details),
    )


def _collect_target_hashes(
    *, root: Path, targets: Sequence[str]
) -> Tuple[Dict[str, str], List[str]]:
    """Collect sha256 hashes for target files."""
    hashes: Dict[str, str] = {}
    missing: List[str] = []
    for relative in targets:
        path = root / relative
        if not path.exists():
            missing.append(relative)
            continue
        hashes[relative] = sha256(path.read_bytes()).hexdigest()
    return hashes, missing


def _changed_target_paths(*, before: Dict[str, str], after: Dict[str, str]) -> List[str]:
    """Return changed paths between two hash snapshots."""
    keys = sorted(set(before).intersection(after))
    return [path for path in keys if before.get(path) != after.get(path)]


def _render_probe_records(records: Sequence[Dict[str, object]]) -> List[str]:
    """Render compact probe records."""
    rendered: List[str] = []
    for record in records:
        label = str(record.get('label', 'probe'))
        exit_code = int(record.get('exit_code', 0))
        changed = record.get('changed')
        changed_paths = changed if isinstance(changed, list) else []
        marker = ','.join(str(path) for path in changed_paths) if changed_paths else '-'
        rendered.append('{0}(exit={1},changed={2})'.format(label, exit_code, marker))
    return rendered


def _format_drift_records(records: Sequence[Dict[str, object]]) -> str:
    """Render drift probe records for finding details."""
    parts = _render_probe_records(records)
    return 'drift detected: {0}'.format('; '.join(parts))


def _append_gitignore_entries(*, path: Path, missing_entries: Sequence[str]) -> None:
    """Append ignore entries in a deterministic block."""
    text = read_text(path, encoding='utf-8-sig')
    lines = text.splitlines()
    out = list(lines)
    if out and out[-1].strip():
        out.append('')
    header_present = all(header in lines for header in HOSTED_CI_IGNORE_HEADER)
    if not header_present:
        out.extend(HOSTED_CI_IGNORE_HEADER)
    out.extend(list(missing_entries))
    write_text(path, '\n'.join(out) + '\n', encoding='utf-8', newline='\n')


def _check_command_drift(  # noqa: PLR0913
    *,
    root: Path,
    rule_id: str,
    title: str,
    check_command: Sequence[str],
    fix_command: Sequence[str],
    apply: bool,
) -> Dict[str, object]:
    """Check command drift and optionally run a fix command."""
    check_code, check_stdout, check_stderr = _run_repo_command(root=root, command=check_command)
    if check_code == 0:
        return _finding(rule_id=rule_id, title=title, status='pass', details='check passed')
    if not apply:
        details = _compact_process_output(check_stdout, check_stderr)
        return _finding(
            rule_id=rule_id,
            title=title,
            status='open',
            fixable=True,
            details=details or 'check failed; run with --apply',
        )
    fix_code, fix_stdout, fix_stderr = _run_repo_command(root=root, command=fix_command)
    if fix_code != 0:
        details = _compact_process_output(fix_stdout, fix_stderr)
        return _finding(
            rule_id=rule_id,
            title=title,
            status='error',
            fixable=True,
            details=details or 'fix command failed',
        )
    post_code, post_stdout, post_stderr = _run_repo_command(root=root, command=check_command)
    if post_code == 0:
        return _finding(
            rule_id=rule_id,
            title=title,
            status='fixed',
            fixable=True,
            details='fixed via sync command',
        )
    details = _compact_process_output(post_stdout, post_stderr)
    return _finding(
        rule_id=rule_id,
        title=title,
        status='error',
        fixable=True,
        details=details or 'still failing after fix command',
    )


def _run_repo_command(*, root: Path, command: Sequence[str]) -> Tuple[int, str, str]:
    """Run command in repo root with PYTHONPATH bootstrap env."""
    env = apply_pythonpath()
    env = dict(os.environ, **env)
    result = run_command(command, cwd=root, env=env, capture_output=True)
    return result.returncode, result.stdout or '', result.stderr or ''


def _compact_process_output(stdout: str, stderr: str) -> str:
    """Render compact command output for finding details."""
    payload = (stdout.strip() + '\n' + stderr.strip()).strip()
    if not payload:
        return ''
    lines = [line.strip() for line in payload.splitlines() if line.strip()]
    if not lines:
        return ''
    preview = lines[-1]
    return preview[:240]


def _finding(  # noqa: PLR0913
    *,
    rule_id: str,
    title: str,
    status: str,
    fixable: bool = False,
    details: str = '',
) -> Dict[str, object]:
    """Build a finding payload."""
    return {
        'id': rule_id,
        'title': title,
        'status': status,
        'fixable': fixable,
        'details': details,
    }


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
