"""Run policy gates for SSOT alignment and dependency hygiene."""

import json
import os
import sys
from pathlib import Path
from types import SimpleNamespace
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
from scripts._shared._git_utils import git_changed_files  # noqa: E402
from scripts._shared._script_utils import apply_pythonpath  # noqa: E402
from scripts._shared._script_utils import repo_root  # noqa: E402
from scripts._shared._typer import run_app  # noqa: E402
from scripts._shared._typer import typer  # noqa: E402

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Run di-effect policy gates.', add_completion=False)


# ============================================================================
# Helpers
# ============================================================================


def run_command(command: List[str], env: dict, cwd: Path, evidence: EvidenceSession) -> int:
    return evidence.run_command(command, env=env, cwd=cwd)


def _normalize_changed(paths: List[str]) -> List[str]:
    return [path.replace('\\', '/') for path in paths]


def _has_prefix(paths: List[str], prefixes: List[str]) -> bool:
    return any(path.startswith(prefix) for path in paths for prefix in prefixes)


def _has_suffix(paths: List[str], suffixes: List[str]) -> bool:
    return any(path.endswith(suffix) for path in paths for suffix in suffixes)


def _build_change_flags(paths: List[str]) -> dict:
    normalized = _normalize_changed(paths)
    flags = {
        'packages': _has_prefix(normalized, ['packages/']),
        'core': _has_prefix(normalized, ['packages/di-effect-core/']),
        'compat': _has_prefix(normalized, ['packages/di-effect-compat/']),
        'data': _has_prefix(normalized, ['packages/di-effect-data/']),
        'cli': _has_prefix(normalized, ['scripts/', 'tools/', 'packages/di-effect-cli/']),
        'examples': _has_prefix(normalized, ['examples/']),
        'docs': _has_prefix(normalized, ['docs/']),
        'docs_ssot': _has_prefix(normalized, ['docs/ssot/']),
        'planning': _has_prefix(normalized, ['docs/ssot/planning/']),
        'idea': _has_prefix(normalized, ['.idea/']) or _has_suffix(normalized, ['.iml']),
        'requirements': _has_prefix(normalized, ['requirements'])
        or _has_suffix(normalized, ['.lock']),
        'pyproject': _has_suffix(normalized, ['pyproject.toml']),
        'python': _has_suffix(normalized, ['.py']),
        'markdown': _has_suffix(normalized, ['.md']),
        'toml': _has_suffix(normalized, ['.toml']),
    }
    flags['policy'] = flags['data']
    return flags


def _ruff_default_paths() -> List[str]:
    return [
        'packages',
        'scripts',
        'tests',
        'examples',
        'tools',
        'benchmarks',
        'docs',
        'conftest.py',
        'sitecustomize.py',
    ]


def _collect_ruff_targets(
    root: Path,
    changed_files: Optional[List[str]],
    flags: Optional[dict],
) -> List[str]:
    if not changed_files:
        return _ruff_default_paths()
    normalized = _normalize_changed(changed_files)
    targets: List[str] = []
    for path in normalized:
        if not path.endswith(('.py', '.pyi')):
            continue
        full_path = (root / Path(path)).resolve()
        if full_path.is_file():
            targets.append(path)
    if targets:
        return targets
    if flags and flags.get('pyproject'):
        return _ruff_default_paths()
    return []


def _make_step(label: str, command: List[str], requires: Optional[List[str]] = None) -> dict:
    return {'label': label, 'command': command, 'requires': list(requires or [])}


def _should_run_step(
    step: dict, *, changed_only: bool, flags: dict, changed_files: Optional[List[str]]
) -> bool:
    if not changed_only or changed_files is None:
        return True
    requires = step.get('requires') or []
    if not requires:
        return True
    return any(flags.get(requirement, False) for requirement in requires)


def _policy_steps(
    changed_only: bool,
    base: Optional[str],
    head: Optional[str],
    root: Path,
    changed_files: Optional[List[str]],
    flags: dict,
) -> List[dict]:
    appendix_command = [sys.executable, 'scripts/generate/generate_policy_appendix.py']
    module_layout_command = [sys.executable, 'scripts/checks/check_module_layout.py']
    full_module_layout = os.getenv('DI_EFFECT_MODULE_LAYOUT_FULL', '').strip().lower() in (
        '1',
        'true',
        'yes',
    )
    if changed_only or not full_module_layout:
        module_layout_command.append('--changed-only')
        if base:
            module_layout_command.extend(['--base', base])
        if head:
            module_layout_command.extend(['--head', head])
    steps = [
        _make_step(
            'Validate policy registry',
            [sys.executable, 'scripts/checks/validate_policy_registry.py'],
            requires=['policy'],
        ),
        _make_step(
            'Export policy registry JSON',
            [sys.executable, 'scripts/generate/export_policy_registry_json.py'],
            requires=['policy'],
        ),
        _make_step(
            'Generate policy appendix',
            appendix_command,
            requires=['policy', 'docs_ssot'],
        ),
        _make_step(
            'Check optional requirement groups',
            [sys.executable, 'scripts/generate/generate_optional_requirement_groups.py', '--check'],
            requires=['packages', 'pyproject', 'requirements'],
        ),
        _make_step(
            'Check package metadata policy tables',
            [sys.executable, 'scripts/sync/sync_package_metadata_policy.py', '--check'],
            requires=['packages', 'docs_ssot'],
        ),
        _make_step(
            'Check dev requirements',
            [sys.executable, 'scripts/generate/generate_dev_requirements.py', '--check'],
            requires=['packages', 'requirements'],
        ),
        _make_step(
            'Check tooling lists',
            [sys.executable, 'scripts/sync/sync_tooling_lists.py', '--check'],
            requires=['packages', 'pyproject'],
        ),
        _make_step(
            'Check optional dependency usage',
            [sys.executable, 'scripts/checks/check_optional_dependencies.py'],
            requires=['packages'],
        ),
        _make_step(
            'Check optional extras',
            [sys.executable, 'scripts/checks/check_optional_extras.py'],
            requires=['packages'],
        ),
        _make_step(
            'Check pyproject layout',
            [sys.executable, 'scripts/checks/check_pyproject_layout.py'],
            requires=['packages', 'pyproject'],
        ),
        _make_step(
            'Check dependency consistency',
            [sys.executable, 'scripts/checks/check_dependency_consistency.py'],
            requires=['packages', 'pyproject'],
        ),
        _make_step(
            'Check dependency floors',
            [sys.executable, 'scripts/checks/check_dependency_floor.py'],
            requires=['requirements'],
        ),
        _make_step(
            'Check package metadata',
            [sys.executable, 'scripts/checks/check_package_metadata.py'],
            requires=['packages', 'pyproject'],
        ),
        _make_step(
            'Check package build targets',
            [sys.executable, 'scripts/checks/check_package_build_targets.py'],
            requires=['packages', 'pyproject'],
        ),
        _make_step(
            'Check Python 3.6 compatibility',
            [sys.executable, 'scripts/checks/check_py36_compat.py'],
            requires=['python'],
        ),
        _make_step(
            'Check CLI framework',
            [sys.executable, 'scripts/checks/check_cli_framework.py'],
            requires=['cli'],
        ),
        _make_step(
            'Check CLI config wiring',
            [sys.executable, 'scripts/checks/check_cli_config.py'],
            requires=['cli'],
        ),
        _make_step(
            'Check CLI smoke',
            [sys.executable, 'scripts/checks/check_cli_smoke.py'],
            requires=['cli'],
        ),
        _make_step(
            'Check CLI inventory',
            [sys.executable, 'scripts/sync/sync_cli_inventory.py', '--check'],
            requires=['cli', 'docs_ssot'],
        ),
        _make_step(
            'Check IDE settings',
            [
                sys.executable,
                'scripts/sync/sync_ide_settings.py',
                '--check',
                '--ide-dir',
                '.config/ide/pycharm',
            ],
            requires=[],
        ),
        _make_step(
            'Check CLI plugins',
            [sys.executable, '-m', 'di_effect_cli.doctor', 'doctor', 'plugins', '--check'],
            requires=['cli'],
        ),
        _make_step(
            'Check plugin manifest schema',
            [sys.executable, 'scripts/checks/check_plugin_manifest_schema.py'],
            requires=['core'],
        ),
        _make_step(
            'Check CLI completions',
            [sys.executable, 'scripts/checks/check_cli_completions.py'],
            requires=['cli'],
        ),
        _make_step(
            'Check TypeVar imports',
            [
                sys.executable,
                'scripts/checks/check_typevar_imports.py',
                'packages/di-effect-core/src/di_effect_core',
            ],
            requires=['core'],
        ),
        _make_step(
            'Check compat imports',
            [sys.executable, 'scripts/checks/check_compat_imports.py'],
            requires=['packages'],
        ),
        _make_step(
            'Check compat public exports',
            [sys.executable, 'scripts/checks/check_compat_public_api.py'],
            requires=['packages'],
        ),
        _make_step(
            'Check tier dependencies',
            [sys.executable, 'scripts/checks/check_tier_dependencies.py'],
            requires=['packages', 'planning'],
        ),
        _make_step(
            'Check internal imports',
            [sys.executable, 'scripts/checks/check_internal_imports.py'],
            requires=['packages'],
        ),
        _make_step(
            'Check BOM markers and line endings',
            [sys.executable, 'scripts/checks/check_bom.py'],
            requires=[],
        ),
        _make_step(
            'Check doc naming',
            [sys.executable, 'scripts/checks/check_doc_naming.py'],
            requires=['docs_ssot'],
        ),
        _make_step(
            'Check root artifacts', [sys.executable, 'scripts/checks/check_root_artifacts.py']
        ),
        _make_step('Check var layout', [sys.executable, 'scripts/checks/check_var_layout.py']),
        _make_step('Check tools state', [sys.executable, 'scripts/checks/check_tools_state.py']),
        _make_step('Check test layout', [sys.executable, 'scripts/checks/check_test_layout.py']),
        _make_step(
            'Check module layout',
            module_layout_command,
            requires=['python'],
        ),
        _make_step(
            'Check legacy artifact paths',
            [sys.executable, 'scripts/checks/check_legacy_artifact_paths.py'],
        ),
        _make_step(
            'Check Mermaid label length',
            [sys.executable, 'scripts/checks/check_mermaid_label_len.py', '--root', 'docs/ssot'],
            requires=['docs_ssot'],
        ),
        _make_step(
            'Check doc anchors',
            [sys.executable, 'scripts/checks/check_doc_anchors.py'],
            requires=['docs_ssot'],
        ),
        _make_step(
            'Check doc registry',
            [sys.executable, 'scripts/checks/check_doc_registry.py'],
            requires=['docs_ssot'],
        ),
        _make_step(
            'Check ADR metadata',
            [sys.executable, 'scripts/checks/check_adr_metadata.py'],
            requires=['docs_ssot'],
        ),
        _make_step(
            'Check superseded ADR references',
            [sys.executable, 'scripts/checks/check_superseded_adr_refs.py'],
            requires=['docs_ssot'],
        ),
        _make_step(
            'Check markdown line breaks',
            [sys.executable, 'scripts/checks/check_markdown_line_breaks.py'],
            requires=['markdown'],
        ),
        _make_step(
            'Check markdown format',
            [sys.executable, 'scripts/checks/check_markdown_format.py'],
            requires=['markdown'],
        ),
        _make_step(
            'Check markdown structure',
            [sys.executable, 'scripts/checks/check_markdown_structure.py'],
            requires=['markdown'],
        ),
        _make_step(
            'Check SSOT metadata',
            [sys.executable, 'scripts/checks/check_ssot_metadata.py'],
            requires=['docs_ssot'],
        ),
        _make_step(
            'Check pipeline specs',
            [sys.executable, 'scripts/checks/check_pipeline_specs.py'],
            requires=['packages', 'examples'],
        ),
        _make_step(
            'Check version history',
            [sys.executable, 'scripts/checks/check_version_history.py'],
            requires=['docs_ssot'],
        ),
        _make_step(
            'Check CJK in SSOT docs',
            [sys.executable, 'scripts/checks/check_no_cjk.py'],
            requires=['docs_ssot'],
        ),
        _make_step(
            'Check design doc counts',
            [sys.executable, 'scripts/sync/update_design_doc_counts.py', '--check'],
            requires=['docs_ssot'],
        ),
    ]
    ruff_targets = _collect_ruff_targets(root, changed_files, flags)
    if sys.version_info >= (3, 7) and ruff_targets:
        steps.extend(
            [
                _make_step(
                    'Check ruff format',
                    [sys.executable, '-m', 'ruff', 'format', '--check', *ruff_targets],
                    requires=['python', 'pyproject'],
                ),
                _make_step(
                    'Check ruff lint',
                    [sys.executable, '-m', 'ruff', 'check', *ruff_targets],
                    requires=['python', 'pyproject'],
                ),
            ]
        )
    steps.append(
        _make_step(
            'Check mypy',
            [sys.executable, 'scripts/run/run_mypy.py'],
            requires=['python', 'pyproject'],
        )
    )
    return steps


def _print_steps(
    steps: List[dict], *, changed_only: bool, flags: dict, changed_files: Optional[List[str]]
) -> None:
    print('Policy gates:')
    if changed_only:
        if changed_files is None:
            print('changed_only=true (diff unavailable, showing all gates)')
        else:
            print('changed_only=true (changed_files={0})'.format(len(changed_files)))
    for step in steps:
        should_run = _should_run_step(
            step, changed_only=changed_only, flags=flags, changed_files=changed_files
        )
        status = 'run' if should_run else 'skip'
        requires = step.get('requires') or []
        requires_label = ','.join(requires) if requires else '-'
        print('[{0}] {1} (requires: {2})'.format(status, step['label'], requires_label))
        print('  {0}'.format(' '.join(step['command'])))


def _list_steps_payload(
    steps: List[dict],
    *,
    changed_only: bool,
    flags: dict,
    changed_files: Optional[List[str]],
) -> dict:
    payload = {
        'changed_only': changed_only,
        'changed_files': len(changed_files) if changed_files is not None else None,
        'steps': [],
    }
    for step in steps:
        payload['steps'].append(
            {
                'label': step['label'],
                'command': list(step['command']),
                'requires': list(step.get('requires') or []),
                'will_run': _should_run_step(
                    step,
                    changed_only=changed_only,
                    flags=flags,
                    changed_files=changed_files,
                ),
            }
        )
    return payload


# ============================================================================
# Commands
# ============================================================================


@app.command()
def run(  # noqa: C901, PLR0912, PLR0913, PLR0915
    ctx: typer.Context,
    verbose_output: bool = typer.Option(False, '--verbose-output', help='Print PYTHONPATH.'),
    evidence_dir: Optional[str] = EVIDENCE_DIR_OPTION,
    evidence_tag: Optional[str] = EVIDENCE_TAG_OPTION,
    list_gates: bool = typer.Option(False, '--list', help='List policy gates and exit.'),
    list_json: bool = typer.Option(
        False,
        '--json',
        help='Emit gate list as JSON (requires --list).',
    ),
    fast: bool = typer.Option(False, '--fast', help='Skip unaffected gates based on git changes.'),
    changed_only: bool = typer.Option(
        False, '--changed-only', help='Only run gates for changed files.'
    ),
    base: Optional[str] = typer.Option(None, '--base', help='Git base ref for diff.'),
    head: Optional[str] = typer.Option(None, '--head', help='Git head ref for diff.'),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    args = SimpleNamespace(
        verbose_output=verbose_output,
        evidence_dir=evidence_dir,
        evidence_tag=evidence_tag,
        list_gates=list_gates,
        list_json=list_json,
        fast=fast,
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
    if args.list_json and not args.list_gates:
        raise typer.BadParameter('--json requires --list.')
    validate_evidence_options(args.evidence_dir, args.evidence_tag)
    if args.fast:
        args.changed_only = True
    if args.base is None:
        args.base = os.getenv('DI_EFFECT_DIFF_BASE')
    root = repo_root()
    changed_files: Optional[List[str]] = None
    change_flags: dict = {}
    if args.changed_only:
        changed_files = git_changed_files(root, args.base, args.head)
        if changed_files is not None:
            change_flags = _build_change_flags(changed_files)
    steps = _policy_steps(
        args.changed_only, args.base, args.head, root, changed_files, change_flags
    )
    if args.list_gates:
        if args.list_json:
            payload = _list_steps_payload(
                steps,
                changed_only=args.changed_only,
                flags=change_flags,
                changed_files=changed_files,
            )
            sys.stdout.write(json.dumps(payload, indent=2, sort_keys=True) + '\n')
            sys.stdout.flush()
        else:
            _print_steps(
                steps,
                changed_only=args.changed_only,
                flags=change_flags,
                changed_files=changed_files,
            )
        return 0
    env = apply_pythonpath()
    evidence = EvidenceSession.from_args(
        root=root,
        args=args,
        log_name='policy-gates.log',
        metadata={
            'tool': 'run_policy',
            'changed_only': args.changed_only,
            'base': args.base,
            'head': args.head,
        },
    )

    if args.verbose_output:
        evidence.emit(f'PYTHONPATH={env["PYTHONPATH"]}')

    if args.changed_only:
        if changed_files is None:
            evidence.emit('Unable to compute changed files; running full policy gates.')
            record_assumption(
                evidence.evidence_dir,
                context='changed-only requested but git diff unavailable',
                decision='run full policy gates',
                alternatives=['retry with explicit --base/--head'],
                reason='avoid skipping gates when diff is unavailable',
                revisit=True,
            )
            changed_files = None
            args.changed_only = False
            change_flags = {}
            steps = _policy_steps(
                args.changed_only, args.base, args.head, root, changed_files, change_flags
            )
        else:
            evidence.emit(f'changed_files={len(changed_files)}')

    exit_code = 0
    ran_any = False
    try:
        for step in steps:
            label = step['label']
            if not _should_run_step(
                step,
                changed_only=args.changed_only,
                flags=change_flags,
                changed_files=changed_files,
            ):
                evidence.emit(f'Skipping {label} (no relevant changes).')
                continue
            ran_any = True
            evidence.emit(f'{label}...')
            step_env = env
            if label == 'Check pipeline specs':
                step_env = dict(env)
                step_env.pop('PYTHONPATH', None)
            exit_code = run_command(step['command'], step_env, root, evidence)
            if exit_code != 0:
                break

        if exit_code == 0:
            if args.changed_only and not ran_any:
                evidence.emit('No policy gates required for changed-only run.')
            else:
                evidence.emit('Policy gates completed successfully.')
        return exit_code
    finally:
        status = 'success' if exit_code == 0 else 'failed'
        evidence.record_latest(
            'policy_gates',
            extra={'status': status, 'exit_code': exit_code},
        )
        evidence.close(status=status, exit_code=exit_code)


# ============================================================================
# Entry Point
# ============================================================================


def main() -> int:
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
