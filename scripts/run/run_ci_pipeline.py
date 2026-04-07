# ruff: noqa: E402, I001

"""Run CI gates with Docker-gate enforcement for local execution."""

# ============================================================================
# Imports
# ============================================================================

import os
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional

_SCRIPT_BOOTSTRAP_ROOT = Path(__file__).resolve().parents[2]
_SCRIPT_BOOTSTRAP_ROOT_VALUE = str(_SCRIPT_BOOTSTRAP_ROOT)
if _SCRIPT_BOOTSTRAP_ROOT_VALUE not in sys.path:
    sys.path.insert(0, _SCRIPT_BOOTSTRAP_ROOT_VALUE)
import scripts  # noqa: F401

from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.pythonpath import apply_pythonpath
from di_effect_tooling.repo.tool_stack.defaults import AUTONOMY_CI_GATE_SERVICE
from di_effect_tooling.repo.tool_stack.defaults import AUTONOMY_COMPOSE_PROJECT_NAME
from di_effect_tooling.repo.tool_stack.defaults import AUTONOMY_COMPOSE_REL
from di_effect_tooling.workflow.steps import run_labeled_steps_with_records

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
from scripts.run.policy.constants import POLICY_SKIP_HOSTED_CI_ENV  # noqa: E402

VALID_MODES = {'full', 'fast'}
CROSS_PLATFORM_REPORT_PATH = 'var/reports/compliance/cross-platform-compat.json'
ALLOW_HOST_GATES_ENV = 'DI_EFFECT_ALLOW_HOST_GATES'
DOCKER_GATE_MARKER_ENV = 'DI_EFFECT_IN_DOCKER_GATE'
DOCKER_GATE_SERVICE = AUTONOMY_CI_GATE_SERVICE
DOCKER_GATE_PROJECT_NAME = AUTONOMY_COMPOSE_PROJECT_NAME
DOCKER_GATE_COMPOSE_FILE = AUTONOMY_COMPOSE_REL
UNIVERSAL_GATE_MIRROR_ENFORCE_ENV = 'DI_EFFECT_UNIVERSAL_GATE_MIRROR_ENFORCE'

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Run CI gates.', add_completion=False)


@app.command()
def run(
    ctx: typer.Context,
    mode: str = typer.Option(
        'full',
        '--mode',
        help='Pipeline mode: full or fast.',
    ),
    check_hosted_templates: bool = typer.Option(
        False,
        '--check-hosted-templates',
        help='Check hosted CI files against templates before running gates.',
    ),
    auto_optimize_docs: bool = typer.Option(
        False,
        '--auto-optimize-docs',
        help='Run docs opportunity scan (detect-only) before CI stages.',
    ),
    auto_fix_cross_platform: bool = typer.Option(
        False,
        '--auto-fix-cross-platform',
        help='Apply cross-platform safe fixes before CI stages.',
    ),
    auto_discover_refactor_opportunities: bool = typer.Option(
        False,
        '--auto-discover-refactor-opportunities',
        help='Run refactor opportunity discovery before CI stages.',
    ),
    auto_sync_refactor_tasks: bool = typer.Option(
        False,
        '--auto-sync-refactor-tasks',
        help='Sync refactor opportunity tasks after discovery.',
    ),
    auto_discover_skill_opportunities: bool = typer.Option(
        False,
        '--auto-discover-skill-opportunities',
        help='Run skill opportunity discovery before CI stages.',
    ),
    auto_sync_skill_tasks: bool = typer.Option(
        False,
        '--auto-sync-skill-tasks',
        help='Sync skill opportunity tasks after discovery.',
    ),
    hosted_templates_require_present: bool = typer.Option(
        False,
        '--hosted-templates-require-present',
        help='With --check-hosted-templates, fail when hosted CI files are missing.',
    ),
    skip_template_check: bool = typer.Option(
        False,
        '--skip-template-check',
        help='Skip hosted CI template check stage.',
    ),
    skip_docs_opportunity_scan: bool = typer.Option(
        False,
        '--skip-docs-opportunity-scan',
        help='Skip docs opportunity scan stage.',
    ),
    skip_cross_platform_autofix: bool = typer.Option(
        False,
        '--skip-cross-platform-autofix',
        help='Skip cross-platform autofix stage.',
    ),
    skip_refactor_opportunity_scan: bool = typer.Option(
        False,
        '--skip-refactor-opportunity-scan',
        help='Skip refactor opportunity scan stage.',
    ),
    skip_refactor_task_sync: bool = typer.Option(
        False,
        '--skip-refactor-task-sync',
        help='Skip refactor opportunity task sync stage.',
    ),
    skip_skill_opportunity_scan: bool = typer.Option(
        False,
        '--skip-skill-opportunity-scan',
        help='Skip skill opportunity scan stage.',
    ),
    skip_skill_task_sync: bool = typer.Option(
        False,
        '--skip-skill-task-sync',
        help='Skip skill opportunity task sync stage.',
    ),
    skip_hosted_ci_lint: bool = typer.Option(
        False,
        '--skip-hosted-ci-lint',
        '--skip-gitlab-ci-lint',
        help='Skip hosted CI validation stage and suppress the duplicate policy copy.',
    ),
    skip_pre_commit: bool = typer.Option(
        False,
        '--skip-pre-commit',
        help='Skip pre-commit stage.',
    ),
    skip_policy: bool = typer.Option(
        False,
        '--skip-policy',
        help='Skip policy stage.',
    ),
    skip_tests: bool = typer.Option(
        False,
        '--skip-tests',
        help='Skip tests stage.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run local CI stages."""
    args = SimpleNamespace(
        mode=mode,
        check_hosted_templates=check_hosted_templates,
        auto_optimize_docs=auto_optimize_docs,
        auto_fix_cross_platform=auto_fix_cross_platform,
        auto_discover_refactor_opportunities=auto_discover_refactor_opportunities,
        auto_sync_refactor_tasks=auto_sync_refactor_tasks,
        auto_discover_skill_opportunities=auto_discover_skill_opportunities,
        auto_sync_skill_tasks=auto_sync_skill_tasks,
        hosted_templates_require_present=hosted_templates_require_present,
        skip_template_check=skip_template_check,
        skip_docs_opportunity_scan=skip_docs_opportunity_scan,
        skip_cross_platform_autofix=skip_cross_platform_autofix,
        skip_refactor_opportunity_scan=skip_refactor_opportunity_scan,
        skip_refactor_task_sync=skip_refactor_task_sync,
        skip_skill_opportunity_scan=skip_skill_opportunity_scan,
        skip_skill_task_sync=skip_skill_task_sync,
        skip_hosted_ci_lint=skip_hosted_ci_lint,
        skip_pre_commit=skip_pre_commit,
        skip_policy=skip_policy,
        skip_tests=skip_tests,
    )
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    normalized_mode = args.mode.strip().lower()
    if normalized_mode not in VALID_MODES:
        valid = ', '.join(sorted(VALID_MODES))
        raise ValueError(f'Invalid --mode "{args.mode}". Expected one of: {valid}')
    _validate_options(args)
    _enforce_docker_gate_policy()

    steps = _select_steps(
        _build_steps(
            normalized_mode,
            check_hosted_templates=args.check_hosted_templates,
            auto_optimize_docs=args.auto_optimize_docs,
            auto_fix_cross_platform=args.auto_fix_cross_platform,
            auto_discover_refactor_opportunities=args.auto_discover_refactor_opportunities,
            auto_sync_refactor_tasks=args.auto_sync_refactor_tasks,
            auto_discover_skill_opportunities=args.auto_discover_skill_opportunities,
            auto_sync_skill_tasks=args.auto_sync_skill_tasks,
            hosted_templates_require_present=args.hosted_templates_require_present,
        ),
        skip_template_check=args.skip_template_check,
        skip_docs_opportunity_scan=args.skip_docs_opportunity_scan,
        skip_cross_platform_autofix=args.skip_cross_platform_autofix,
        skip_refactor_opportunity_scan=args.skip_refactor_opportunity_scan,
        skip_refactor_task_sync=args.skip_refactor_task_sync,
        skip_skill_opportunity_scan=args.skip_skill_opportunity_scan,
        skip_skill_task_sync=args.skip_skill_task_sync,
        skip_hosted_ci_lint=args.skip_hosted_ci_lint,
        skip_pre_commit=args.skip_pre_commit,
        skip_policy=args.skip_policy,
        skip_tests=args.skip_tests,
    )
    if not steps:
        emit_line('No CI stages selected.')
        return 0

    env = _apply_pipeline_env_overrides(apply_pythonpath())
    return _run_selected_steps(steps, env=env)


# ============================================================================
# Helpers
# ============================================================================


def _build_steps(
    mode: str,
    *,
    check_hosted_templates: bool = False,
    auto_optimize_docs: bool = False,
    auto_fix_cross_platform: bool = False,
    auto_discover_refactor_opportunities: bool = False,
    auto_sync_refactor_tasks: bool = False,
    auto_discover_skill_opportunities: bool = False,
    auto_sync_skill_tasks: bool = False,
    hosted_templates_require_present: bool = False,
) -> List[Dict[str, List[str]]]:
    """Build CI steps for a given mode."""
    steps: List[Dict[str, List[str]]] = [_build_universal_gate_step(mode)]
    if check_hosted_templates:
        template_check = [
            sys.executable,
            '-m',
            'scripts.sync.sync_ci_templates',
            '--target',
            'github,gitlab',
            '--check',
        ]
        if hosted_templates_require_present:
            template_check.append('--require-present')
        steps.append(
            {
                'name': 'template_check',
                'label': 'Checking hosted CI template sync',
                'command': template_check,
            }
        )
        steps.append(
            {
                'name': 'template_check',
                'label': 'Checking CI template logic consistency',
                'command': [
                    sys.executable,
                    '-m',
                    'scripts.checks.check_ci_template_consistency',
                ],
            }
        )

    if auto_optimize_docs:
        docs_scan = [
            sys.executable,
            '-m',
            'scripts.maintenance.auto_optimize_docs',
            '--detect-only',
            '--no-checks',
            '--fail-on-unfixed',
        ]
        if mode == 'full':
            docs_scan.append('--fallback-full-scope')
        steps.append(
            {
                'name': 'docs_opportunity_scan',
                'label': 'Scanning docs opportunities',
                'command': docs_scan,
            }
        )

    if auto_fix_cross_platform:
        steps.append(
            {
                'name': 'cross_platform_autofix',
                'label': 'Applying cross-platform safe fixes',
                'command': [
                    sys.executable,
                    '-m',
                    'scripts.checks.check_cross_platform_compat',
                    '--fix',
                    '--report-path',
                    CROSS_PLATFORM_REPORT_PATH,
                ],
            }
        )

    if auto_discover_refactor_opportunities:
        steps.append(
            {
                'name': 'refactor_opportunity_scan',
                'label': 'Discovering refactor opportunities',
                'command': [
                    sys.executable,
                    '-m',
                    'scripts.maintenance.discover_refactor_opportunities',
                ],
            }
        )

    if auto_sync_refactor_tasks:
        steps.append(
            {
                'name': 'refactor_task_sync',
                'label': 'Syncing refactor opportunity tasks',
                'command': [
                    sys.executable,
                    '-m',
                    'scripts.maintenance.sync_refactor_opportunity_tasks',
                    '--apply',
                ],
            }
        )

    if auto_discover_skill_opportunities:
        steps.append(
            {
                'name': 'skill_opportunity_scan',
                'label': 'Discovering skill opportunities',
                'command': [
                    sys.executable,
                    '-m',
                    'scripts.maintenance.discover_skill_opportunities',
                ],
            }
        )

    if auto_sync_skill_tasks:
        steps.append(
            {
                'name': 'skill_task_sync',
                'label': 'Syncing skill opportunity tasks',
                'command': [
                    sys.executable,
                    '-m',
                    'scripts.maintenance.sync_skill_evolution_tasks',
                    '--apply',
                ],
            }
        )

    steps.append(_build_hosted_ci_lint_step())

    pre_commit = [sys.executable, '-m', 'pre_commit', 'run']
    if mode == 'full':
        pre_commit.extend(['--all-files', '--hook-stage', 'manual', '--color', 'always'])

    policy_mode = 'local' if mode == 'fast' else mode
    policy = [sys.executable, '-m', 'scripts.run.run_policy', '--mode', policy_mode]
    if mode == 'fast':
        policy.append('--changed-only')
        tests = [
            sys.executable,
            '-m',
            'scripts.run.run_changed_tests',
            '--fast',
            '--fallback',
            'none',
        ]
    else:
        tests = [sys.executable, '-m', 'scripts.run.run_tests']

    steps.extend(
        [
            {'name': 'pre_commit', 'label': 'Running pre-commit', 'command': pre_commit},
            {'name': 'policy', 'label': f'Running policy ({mode})', 'command': policy},
            {'name': 'tests', 'label': f'Running tests ({mode})', 'command': tests},
        ]
    )
    return steps


def _build_hosted_ci_lint_step() -> Dict[str, object]:
    """Build hosted CI validation stage using shared provider validators."""
    return {
        'name': 'hosted_ci_lint',
        'label': 'Validating hosted CI definitions',
        'command': [
            sys.executable,
            '-m',
            'scripts.maintenance.hosted_ci_validation',
            '--gitlab-dry-run',
            '--gitlab-include-jobs',
        ],
    }


def _build_universal_gate_step(mode: str) -> Dict[str, object]:
    """Build observe-only universal gate step for the selected CI mode."""
    return {
        'name': 'universal_gate',
        'label': 'Compiling universal gate observe plan',
        'command': [
            sys.executable,
            '-m',
            'scripts.run.run_universal_gate',
            '--stage',
            _resolve_universal_gate_stage(mode),
            '--source',
            'ci_pipeline',
        ],
        'required': _universal_gate_enforced(),
    }


def _resolve_universal_gate_stage(mode: str) -> str:
    """Map CI mode to universal gate stage token."""
    return 'ci_fast' if mode == 'fast' else 'ci_full'


def _universal_gate_enforced() -> bool:
    """Return whether universal gate mirror should be blocking."""
    raw = str(os.environ.get(UNIVERSAL_GATE_MIRROR_ENFORCE_ENV, '') or '').strip().lower()
    return raw in {'1', 'true', 'yes', 'on'}


def _apply_pipeline_env_overrides(env: Dict[str, str]) -> Dict[str, str]:
    """Apply CI-pipeline env overrides for downstream orchestration steps."""
    effective = dict(env)
    # The pipeline owns hosted CI validation as a dedicated stage; skip the
    # duplicate run_policy copy to keep the governance surface single-execution.
    effective[POLICY_SKIP_HOSTED_CI_ENV] = '1'
    return effective


def _run_selected_steps(steps: List[Dict[str, object]], *, env: Dict[str, str]) -> int:
    """Run selected CI steps while preserving observe-only optional behavior."""
    records, failure_code = run_labeled_steps_with_records(
        steps,
        cwd=SCRIPT_ROOT,
        env=env,
        continue_on_failure=False,
    )
    _emit_optional_step_warnings(records)
    return failure_code


def _emit_optional_step_warnings(records: List[Dict[str, object]]) -> None:
    """Emit explicit warnings for optional step failures."""
    for record in records:
        if bool(record.get('required', True)):
            continue
        exit_code = int(record.get('exit_code', 0) or 0)
        if exit_code == 0:
            continue
        emit_line(
            'WARN: Optional step failed: {0} (exit code {1}); continuing.'.format(
                record.get('label', 'unknown step'),
                exit_code,
            )
        )


def _is_hosted_ci_environment() -> bool:
    """Return True when running in hosted CI providers."""
    return (
        os.environ.get('CI') == 'true'
        or os.environ.get('GITHUB_ACTIONS') == 'true'
        or os.environ.get('GITLAB_CI') == 'true'
    )


def _enforce_docker_gate_policy() -> None:
    """Enforce docker-gate execution for local developer invocations."""
    if os.environ.get(ALLOW_HOST_GATES_ENV) == '1':
        return
    if os.environ.get(DOCKER_GATE_MARKER_ENV) == '1':
        return
    if _is_hosted_ci_environment():
        return

    compose_hint = (
        'docker compose --project-name '
        f'{DOCKER_GATE_PROJECT_NAME} -f {DOCKER_GATE_COMPOSE_FILE} up -d {DOCKER_GATE_SERVICE}'
    )
    exec_hint = (
        'docker compose --project-name '
        f'{DOCKER_GATE_PROJECT_NAME} -f {DOCKER_GATE_COMPOSE_FILE} exec -T '
        f'{DOCKER_GATE_SERVICE} python -m scripts.run.run_ci_pipeline --mode fast'
    )
    raise RuntimeError(
        'Local CI pipeline must run inside Docker gate. '
        f'Start gate with: {compose_hint} ; then execute: {exec_hint} . '
        f'Break-glass: set {ALLOW_HOST_GATES_ENV}=1 for this invocation.'
    )


def _select_steps(
    steps: List[Dict[str, List[str]]],
    *,
    skip_template_check: bool,
    skip_docs_opportunity_scan: bool,
    skip_cross_platform_autofix: bool = False,
    skip_refactor_opportunity_scan: bool = False,
    skip_refactor_task_sync: bool = False,
    skip_skill_opportunity_scan: bool = False,
    skip_skill_task_sync: bool = False,
    skip_hosted_ci_lint: bool = False,
    skip_pre_commit: bool,
    skip_policy: bool,
    skip_tests: bool,
) -> List[Dict[str, List[str]]]:
    """Filter CI steps according to skip options."""
    skip_flags = {
        'template_check': skip_template_check,
        'docs_opportunity_scan': skip_docs_opportunity_scan,
        'cross_platform_autofix': skip_cross_platform_autofix,
        'refactor_opportunity_scan': skip_refactor_opportunity_scan,
        'refactor_task_sync': skip_refactor_task_sync,
        'skill_opportunity_scan': skip_skill_opportunity_scan,
        'skill_task_sync': skip_skill_task_sync,
        'hosted_ci_lint': skip_hosted_ci_lint,
        'pre_commit': skip_pre_commit,
        'policy': skip_policy,
        'tests': skip_tests,
    }
    return [step for step in steps if not skip_flags.get(str(step.get('name')), False)]


def _validate_options(args: SimpleNamespace) -> None:
    """Validate inter-dependent CLI options."""
    if args.hosted_templates_require_present and not args.check_hosted_templates:
        raise ValueError('--hosted-templates-require-present requires --check-hosted-templates')
    if args.auto_sync_refactor_tasks and not args.auto_discover_refactor_opportunities:
        raise ValueError(
            '--auto-sync-refactor-tasks requires --auto-discover-refactor-opportunities'
        )
    if args.auto_sync_skill_tasks and not args.auto_discover_skill_opportunities:
        raise ValueError('--auto-sync-skill-tasks requires --auto-discover-skill-opportunities')


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
