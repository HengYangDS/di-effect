"""Run an unattended auto-repair and evolution cycle."""

import json
import os
import subprocess
import sys
from datetime import datetime
from datetime import timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional

SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))

from scripts._shared._bootstrap import configure_pycache_prefix  # noqa: E402

configure_pycache_prefix(SCRIPT_ROOT)

from scripts._shared._config import CONFIG_OPTION  # noqa: E402
from scripts._shared._config import CONFIG_SECTION_OPTION  # noqa: E402
from scripts._shared._config import LOG_JSON_OPTION  # noqa: E402
from scripts._shared._config import apply_cli_options  # noqa: E402
from scripts._shared._evidence import EVIDENCE_DIR_OPTION  # noqa: E402
from scripts._shared._evidence import EVIDENCE_TAG_OPTION  # noqa: E402
from scripts._shared._evidence import EvidenceSession  # noqa: E402
from scripts._shared._evidence import record_assumption  # noqa: E402
from scripts._shared._evidence import validate_evidence_options  # noqa: E402
from scripts._shared._script_utils import apply_pythonpath  # noqa: E402
from scripts._shared._script_utils import repo_root  # noqa: E402
from scripts._shared._typer import run_app  # noqa: E402
from scripts._shared._typer import typer  # noqa: E402

# ============================================================================
# Configuration
# ============================================================================

PROFILE_DEFAULTS: Dict[str, Dict[str, object]] = {
    'daily': {
        'policy_mode': 'fast',
        'test_mode': 'none',
        'docs': False,
        'maintenance': False,
        'sync': True,
    },
    'weekly': {
        'policy_mode': 'full',
        'test_mode': 'fast',
        'docs': False,
        'maintenance': True,
        'sync': True,
    },
    'full': {
        'policy_mode': 'full',
        'test_mode': 'full',
        'docs': True,
        'maintenance': True,
        'sync': True,
    },
}


# ============================================================================
# Helpers
# ============================================================================


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def _utc_stamp() -> str:
    return datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')


def _safe_id(value: Optional[str]) -> str:
    if not value:
        return 'autonomous'
    cleaned = []
    for ch in value:
        if ch.isalnum() or ch in ('-', '_'):
            cleaned.append(ch)
        else:
            cleaned.append('_')
    candidate = ''.join(cleaned).strip('_')
    return candidate or 'autonomous'


def _git_status(root: Path) -> List[str]:
    try:
        result = subprocess.run(
            ['git', 'status', '--porcelain'],
            cwd=str(root),
            check=False,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            universal_newlines=True,
        )
    except OSError:
        return []
    if result.returncode != 0:
        return []
    return [line for line in result.stdout.splitlines() if line.strip()]


def _should_step(skip: bool, default: bool) -> bool:
    return default and not skip


def _profile_defaults(profile: str) -> Dict[str, object]:
    if profile not in PROFILE_DEFAULTS:
        raise typer.BadParameter('profile must be daily, weekly, or full.')
    return PROFILE_DEFAULTS[profile]


def _build_policy_command(mode: str) -> List[str]:
    command = [sys.executable, 'scripts/run/run_policy.py']
    if mode == 'fast':
        command.append('--fast')
    elif mode == 'changed':
        command.append('--changed-only')
    return command


def _build_test_command(mode: str) -> Optional[List[str]]:
    if mode == 'none':
        return None
    command = [sys.executable, 'scripts/run/run_tests.py']
    if mode == 'fast':
        command.append('--fast')
    return command


def _sync_steps() -> List[Dict[str, object]]:
    return [
        {
            'name': 'sync_cli_inventory',
            'command': [sys.executable, 'scripts/sync/sync_cli_inventory.py'],
        },
        {
            'name': 'sync_tooling_lists',
            'command': [sys.executable, 'scripts/sync/sync_tooling_lists.py'],
        },
        {
            'name': 'sync_package_metadata',
            'command': [sys.executable, 'scripts/sync/sync_package_metadata.py'],
        },
        {
            'name': 'sync_package_metadata_policy',
            'command': [sys.executable, 'scripts/sync/sync_package_metadata_policy.py'],
        },
        {
            'name': 'sync_package_build_targets',
            'command': [sys.executable, 'scripts/sync/sync_package_build_targets.py'],
        },
        {
            'name': 'generate_dev_requirements',
            'command': [sys.executable, 'scripts/generate/generate_dev_requirements.py'],
        },
        {
            'name': 'generate_optional_requirement_groups',
            'command': [sys.executable, 'scripts/generate/generate_optional_requirement_groups.py'],
        },
        {
            'name': 'generate_policy_appendix',
            'command': [sys.executable, 'scripts/generate/generate_policy_appendix.py'],
        },
        {
            'name': 'export_policy_registry_json',
            'command': [sys.executable, 'scripts/generate/export_policy_registry_json.py'],
        },
        {
            'name': 'update_design_doc_counts',
            'command': [sys.executable, 'scripts/sync/update_design_doc_counts.py'],
        },
    ]


def _maintenance_steps(
    clean_artifacts: bool, include_var: bool, include_tools: bool
) -> List[Dict[str, object]]:
    steps: List[Dict[str, object]] = [
        {
            'name': 'normalize_var_layout',
            'command': [sys.executable, 'scripts/maintenance/normalize_var_layout.py', '--apply'],
        },
        {
            'name': 'normalize_tools_state',
            'command': [sys.executable, 'scripts/maintenance/normalize_tools_state.py', '--apply'],
        },
    ]
    if clean_artifacts:
        command = [sys.executable, 'scripts/maintenance/clean_artifacts.py', '--apply']
        if include_var:
            command.append('--include-var')
        if include_tools:
            command.append('--include-tools')
        steps.append({'name': 'clean_artifacts', 'command': command})
    return steps


def _commit_changes(root: Path, message: str, evidence: EvidenceSession) -> int:
    status = _git_status(root)
    if not status:
        evidence.emit('No changes detected; skipping commit.')
        return 0
    evidence.emit('Creating commit for autonomous changes...')
    code = evidence.run_command(['git', 'add', '-A'], env=os.environ, cwd=root)
    if code != 0:
        return code
    return evidence.run_command(['git', 'commit', '-m', message], env=os.environ, cwd=root)


def _summarize_assumptions(root: Path, evidence: EvidenceSession, fail_on_revisit: bool) -> int:
    if not evidence.evidence_dir:
        return 0
    output_path = evidence.evidence_dir / 'assumptions-summary.txt'
    command = [
        sys.executable,
        'scripts/maintenance/summarize_assumptions.py',
        '--path',
        str(evidence.evidence_dir),
        '--output',
        str(output_path),
    ]
    if fail_on_revisit:
        command.append('--fail-on-revisit')
    return evidence.run_command(command, env=os.environ, cwd=root)


# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Run an unattended auto-repair and evolution cycle.', add_completion=False)


@app.command()
def run(  # noqa: C901, PLR0912, PLR0913, PLR0915
    ctx: typer.Context,
    profile: str = typer.Option('daily', '--profile', help='daily, weekly, or full.'),
    policy_mode: Optional[str] = typer.Option(
        None, '--policy-mode', help='full, fast, or changed.'
    ),
    test_mode: Optional[str] = typer.Option(None, '--test-mode', help='none, fast, or full.'),
    skip_sync: bool = typer.Option(False, '--skip-sync', help='Skip sync and generate steps.'),
    skip_maintenance: bool = typer.Option(
        False, '--skip-maintenance', help='Skip maintenance steps.'
    ),
    skip_policy: bool = typer.Option(False, '--skip-policy', help='Skip policy gates.'),
    skip_tests: bool = typer.Option(False, '--skip-tests', help='Skip test runs.'),
    skip_docs: bool = typer.Option(False, '--skip-docs', help='Skip docs build.'),
    clean_artifacts: bool = typer.Option(
        False, '--clean-artifacts', help='Clean legacy artifacts.'
    ),
    clean_var: bool = typer.Option(
        False, '--clean-var', help='Include var/ artifacts when cleaning.'
    ),
    clean_tools: bool = typer.Option(
        False, '--clean-tools', help='Include tools/ artifacts when cleaning.'
    ),
    fail_on_revisit: bool = typer.Option(
        False, '--fail-on-revisit', help='Fail if assumptions require revisit.'
    ),
    commit: bool = typer.Option(False, '--commit', help='Commit changes after the run.'),
    commit_message: str = typer.Option(
        'chore(autonomous): maintenance sync', '--commit-message', help='Commit message.'
    ),
    continue_on_failure: bool = typer.Option(
        True,
        '--continue-on-failure/--stop-on-failure',
        help='Continue running steps after failures.',
    ),
    verbose_output: bool = typer.Option(
        False, '--verbose-output', help='Print resolved profile settings.'
    ),
    evidence_dir: Optional[str] = EVIDENCE_DIR_OPTION,
    evidence_tag: Optional[str] = EVIDENCE_TAG_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    args = SimpleNamespace(
        profile=profile,
        policy_mode=policy_mode,
        test_mode=test_mode,
        skip_sync=skip_sync,
        skip_maintenance=skip_maintenance,
        skip_policy=skip_policy,
        skip_tests=skip_tests,
        skip_docs=skip_docs,
        clean_artifacts=clean_artifacts,
        clean_var=clean_var,
        clean_tools=clean_tools,
        fail_on_revisit=fail_on_revisit,
        commit=commit,
        commit_message=commit_message,
        continue_on_failure=continue_on_failure,
        verbose_output=verbose_output,
        evidence_dir=evidence_dir,
        evidence_tag=evidence_tag,
    )
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    validate_evidence_options(args.evidence_dir, args.evidence_tag)

    defaults = _profile_defaults(args.profile)
    policy_mode = args.policy_mode or defaults['policy_mode']  # type: ignore[assignment]
    test_mode = args.test_mode or defaults['test_mode']  # type: ignore[assignment]
    docs_enabled = bool(defaults['docs']) and not args.skip_docs
    maintenance_enabled = bool(defaults['maintenance']) and not args.skip_maintenance
    sync_enabled = bool(defaults['sync']) and not args.skip_sync
    if args.skip_tests:
        test_mode = 'none'
    if args.skip_policy:
        policy_mode = 'none'

    root = repo_root()
    evidence = EvidenceSession.from_args(
        root=root,
        args=args,
        log_name='autonomous-evolve.log',
        metadata={
            'tool': 'autonomous_evolve',
            'profile': args.profile,
            'policy_mode': policy_mode,
            'test_mode': test_mode,
            'docs': docs_enabled,
            'maintenance': maintenance_enabled,
            'sync': sync_enabled,
            'commit': args.commit,
        },
    )

    run_id = _safe_id(args.evidence_tag or _utc_stamp())
    if args.evidence_tag is None and evidence.evidence_dir:
        record_assumption(
            evidence.evidence_dir,
            context='evidence tag not provided',
            decision='use auto-generated timestamp tag',
            alternatives=['explicit --evidence-tag'],
            reason='ensure evidence is grouped without user input',
        )
    if args.verbose_output:
        evidence.emit(f'profile={args.profile}')
        evidence.emit(f'policy_mode={policy_mode}')
        evidence.emit(f'test_mode={test_mode}')
        evidence.emit(f'docs_enabled={docs_enabled}')
        evidence.emit(f'maintenance_enabled={maintenance_enabled}')
        evidence.emit(f'sync_enabled={sync_enabled}')
        evidence.emit(f'run_id={run_id}')

    env = apply_pythonpath()
    env.setdefault('PYTHONDONTWRITEBYTECODE', '1')

    steps: List[Dict[str, object]] = []
    started_at = _utc_now()
    exit_code = 0

    def run_step(name: str, command: List[str]) -> int:
        step_start = _utc_now()
        evidence.emit(f'Running {name}...')
        code = evidence.run_command(command, env=env, cwd=root)
        step_end = _utc_now()
        steps.append(
            {
                'name': name,
                'command': list(command),
                'started_at': step_start,
                'finished_at': step_end,
                'exit_code': code,
            }
        )
        return code

    git_before = _git_status(root)
    try:
        if sync_enabled:
            for step in _sync_steps():
                code = run_step(step['name'], step['command'])  # type: ignore[arg-type]
                if code != 0:
                    exit_code = code
                    if not args.continue_on_failure:
                        return exit_code

        if maintenance_enabled:
            for step in _maintenance_steps(args.clean_artifacts, args.clean_var, args.clean_tools):
                code = run_step(step['name'], step['command'])  # type: ignore[arg-type]
                if code != 0:
                    exit_code = code
                    if not args.continue_on_failure:
                        return exit_code

        if policy_mode != 'none':
            code = run_step('policy_gates', _build_policy_command(str(policy_mode)))
            if code != 0:
                exit_code = code
                if not args.continue_on_failure:
                    return exit_code

        test_command = _build_test_command(str(test_mode))
        if test_command:
            code = run_step('tests', test_command)
            if code != 0:
                exit_code = code
                if not args.continue_on_failure:
                    return exit_code

        if docs_enabled:
            code = run_step('docs', [sys.executable, 'scripts/run/run_docs.py'])
            if code != 0:
                exit_code = code
                if not args.continue_on_failure:
                    return exit_code

        if args.commit:
            code = _commit_changes(root, args.commit_message, evidence)
            if code != 0:
                exit_code = code
        summary_code = _summarize_assumptions(root, evidence, args.fail_on_revisit)
        if summary_code != 0:
            exit_code = summary_code
        return exit_code
    finally:
        finished_at = _utc_now()
        git_after = _git_status(root)
        summary_path = None
        if evidence.evidence_dir:
            summary_path = evidence.evidence_dir / 'autonomous-evolve.json'
            payload = {
                'run_id': run_id,
                'profile': args.profile,
                'policy_mode': policy_mode,
                'test_mode': test_mode,
                'docs_enabled': docs_enabled,
                'maintenance_enabled': maintenance_enabled,
                'sync_enabled': sync_enabled,
                'started_at': started_at,
                'finished_at': finished_at,
                'steps': steps,
                'git_status_before': git_before,
                'git_status_after': git_after,
            }
            with summary_path.open('w', encoding='utf-8', newline='\n') as handle:
                handle.write(
                    json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=True) + '\n'
                )
        status = 'success' if exit_code == 0 else 'failed'
        evidence.record_latest(
            'autonomous_evolve',
            extra={
                'status': status,
                'exit_code': exit_code,
                'profile': args.profile,
                'summary': str(summary_path) if summary_path else None,
            },
        )
        evidence.close(status=status, exit_code=exit_code)


def main() -> int:
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
