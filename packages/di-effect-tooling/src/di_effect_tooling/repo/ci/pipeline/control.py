"""Package-owned CI pipeline CLI and runtime.

Responsibility: expose the canonical CI pipeline CLI,
orchestrate local CI stage planning, docker-gate enforcement, and step execution.
Usage: invoke via `di-effect ci pipeline`
or call `run(args)` from package workflows/tests.
Boundary: CLI binding plus CI pipeline orchestration only.
"""

# ============================================================================
# Imports
# ============================================================================

import json

import di_effect_tooling.process.control_plane_env as control_plane_env
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime.command import run_local_prepared_command
from di_effect_tooling.cli.runtime.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime.contracts.options import false_option
from di_effect_tooling.cli.runtime.entrypoint import typer
from di_effect_tooling.cli.runtime.entrypoint import typer_app_main
from di_effect_tooling.repo.pre_commit.run import FULL_CONFIG_RELATIVE
from di_effect_tooling.repo.pre_commit.run import offline_cache_preflight
from di_effect_tooling.repo.runtime.paths.pythonpath import apply_pythonpath
from di_effect_tooling.repo.runtime.paths.root import repo_root

from .execution import apply_pipeline_env_overrides
from .execution import bind_fast_governance_scope
from .execution import enforce_docker_gate_policy
from .execution import run_selected_steps
from .steps import VALID_MODES
from .steps import BuildFlags
from .steps import SkipFlags
from .steps import build_steps
from .steps import select_steps
from .steps import validate_options

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Run CI gates.', add_completion=False)


@app.command('run')
# The CLI surface intentionally mirrors the tracked option contract.


def command(  # noqa: PLR0913
    ctx: typer.Context,
    mode: str = typer.Option(
        'full',
        '--mode',
        help='Pipeline mode: full or fast.',
    ),
    *,
    check_hosted_templates: bool = false_option(
        '--check-hosted-templates',
        help='Check hosted CI files against templates before running gates.',
    ),
    auto_optimize_docs: bool = false_option(
        '--auto-optimize-docs',
        help='Run docs opportunity scan (detect-only) before CI stages.',
    ),
    auto_fix_cross_platform: bool = false_option(
        '--auto-fix-cross-platform',
        help='Apply cross-platform safe fixes before CI stages.',
    ),
    hosted_templates_require_present: bool = false_option(
        '--hosted-templates-require-present',
        help='With --check-hosted-templates, fail when hosted CI files are missing.',
    ),
    skip_template_check: bool = false_option(
        '--skip-template-check',
        help='Skip hosted CI template check stage.',
    ),
    skip_docs_opportunity_scan: bool = false_option(
        '--skip-docs-opportunity-scan',
        help='Skip docs opportunity scan stage.',
    ),
    skip_cross_platform_autofix: bool = false_option(
        '--skip-cross-platform-autofix',
        help='Skip cross-platform autofix stage.',
    ),
    skip_hosted_ci_lint: bool = false_option(
        '--skip-hosted-ci-lint',
        help='Skip hosted CI validation stage and suppress the duplicate policy copy.',
    ),
    skip_pre_commit: bool = false_option(
        '--skip-pre-commit',
        help='Skip pre-commit stage.',
    ),
    skip_policy: bool = false_option(
        '--skip-policy',
        help='Skip policy stage.',
    ),
    skip_tests: bool = false_option(
        '--skip-tests',
        help='Skip tests stage.',
    ),
    offline: bool = false_option(
        '--offline',
        help='Require cached pre-commit repositories and block remote Git protocols.',
    ),
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run local CI stages."""
    return run_local_prepared_command(
        locals(),
        runner=run,
    )


# ============================================================================
# Public API
# ============================================================================


def run(args: object) -> int:
    """Execute the local CI pipeline."""
    mode_value = str(getattr(args, 'mode', 'full') or '').strip()
    normalized_mode = mode_value.lower()
    if normalized_mode not in VALID_MODES:
        valid = ', '.join(sorted(VALID_MODES))
        message = f'Invalid --mode "{mode_value}". Expected one of: {valid}'
        raise ValueError(message)
    validate_options(args)
    enforce_docker_gate_policy()

    skip_flags = SkipFlags.from_namespace(args)
    root = repo_root()
    offline = bool(getattr(args, 'offline', False))
    if offline:
        preflight = offline_cache_preflight(root / FULL_CONFIG_RELATIVE)
        if bool(preflight['blocking']):
            emit_line(json.dumps(preflight, sort_keys=True))
            return 2
    env = apply_pipeline_env_overrides(apply_pythonpath(root=root))
    if offline:
        env['GIT_ALLOW_PROTOCOL'] = 'file'
    governance_facts_manifest = ''
    if normalized_mode == 'fast' and not (skip_flags.skip_policy and skip_flags.skip_tests):
        env = bind_fast_governance_scope(env, root=root)
        governance_facts_manifest = control_plane_env.governance_facts_manifest_value(env)
    build_flags = BuildFlags.from_namespace(args)
    steps = select_steps(
        build_steps(
            normalized_mode,
            flags=build_flags,
            governance_facts_manifest=governance_facts_manifest,
        ),
        skip_flags=skip_flags,
    )
    if not steps:
        emit_line('No CI stages selected.')
        return 0
    return run_selected_steps(steps, env=env, cwd=root)


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
