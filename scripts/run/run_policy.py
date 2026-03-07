"""Run policy gates for SSOT alignment and dependency hygiene."""

# ============================================================================
# Imports
# ============================================================================

import json
import os
import sys
import time
from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional
from typing import Sequence

from di_effect_stdlib.config.env import get_env
from di_effect_stdlib.config.env import get_env_bool
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.inventory import is_cli_script
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.evidence.session import EvidenceSession
from di_effect_tooling.evidence.session import record_assumption
from di_effect_tooling.evidence.session import validate_evidence_options
from di_effect_tooling.git.commands import git_changed_files
from di_effect_tooling.git.commands import resolve_diff_base
from di_effect_tooling.lint.gate_policy import POLICY_GATE_BANDIT_MODES
from di_effect_tooling.lint.gate_policy import POLICY_GATE_IMPORT_LINTER_MODES
from di_effect_tooling.lint.gate_policy import POLICY_GATE_PIP_AUDIT_MODES
from di_effect_tooling.lint.gate_policy import PYTHON_QUALITY_CHANGED_PACKAGE_ROOTS
from di_effect_tooling.lint.gate_policy import PYTHON_QUALITY_DOCSTRING_TARGET_DIRS
from di_effect_tooling.lint.gate_policy import PYTHON_QUALITY_PY36_EXTRA_ROOTS
from di_effect_tooling.lint.gate_policy import PYTHON_QUALITY_RUFF_SCOPE
from di_effect_tooling.lint.gate_policy import QUALITY_ADVISORY_MODES
from di_effect_tooling.lint.gate_policy import QUALITY_INVENTORY_COVERAGE_MODES
from di_effect_tooling.lint.gate_policy import QUALITY_INVENTORY_POLICY_MODES
from di_effect_tooling.lint.gate_policy import QUALITY_STRICT_AUDIT_MODES
from di_effect_tooling.lint.paths import DOCSTR_COVERAGE_CONFIG
from di_effect_tooling.lint.paths import DOCSTR_COVERAGE_STRICT_CONFIG
from di_effect_tooling.lint.text_suffixes import TEXT_SUFFIXES
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.layout import CLI_PACKAGE
from di_effect_tooling.repo.layout import COMPAT_PACKAGE
from di_effect_tooling.repo.layout import CORE_PACKAGE
from di_effect_tooling.repo.layout import DATA_PACKAGE
from di_effect_tooling.repo.layout import DOCS_DIRNAME
from di_effect_tooling.repo.layout import EXAMPLES_DIRNAME
from di_effect_tooling.repo.layout import PACKAGES_DIRNAME
from di_effect_tooling.repo.layout import SCRIPTS_DIRNAME
from di_effect_tooling.repo.layout import TOOLS_DIRNAME
from di_effect_tooling.repo.packages import package_module_path
from di_effect_tooling.repo.packages import package_src_paths
from di_effect_tooling.repo.paths.strings import normalize_slash_path
from di_effect_tooling.repo.pythonpath import apply_pythonpath
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.workflow.evidence import make_evidence_execute
from di_effect_tooling.workflow.steps import run_labeled_command

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
_POLICY_MODE_ENV = 'DI_EFFECT_POLICY_MODE'
_POLICY_DOCS_CHANGED_ENV = 'DI_EFFECT_POLICY_DOCS_CHANGED_ONLY'
_POLICY_MYPY_CHANGED_ENV = 'DI_EFFECT_POLICY_MYPY_CHANGED_ONLY'
_POLICY_CLI_CHANGED_ENV = 'DI_EFFECT_POLICY_CLI_CHANGED_ONLY'
_POLICY_FORMAT_FULL_STRICT_ENV = 'DI_EFFECT_FORMAT_SELECTION_FULL_STRICT'
_SECTION_GOVERNANCE_STAGE_ENV = 'DI_EFFECT_SECTION_GOVERNANCE_STAGE'
_POLICY_MODE_FAST = 'fast'
_POLICY_MODE_LOCAL = 'local'
_POLICY_MODE_FULL = 'full'
_POLICY_MODE_SCHEDULED = 'scheduled'
_SECTION_GOVERNANCE_STAGE_WARN = 'warn'
_SECTION_GOVERNANCE_STAGE_CHANGED = 'changed'
_SECTION_GOVERNANCE_STAGE_FULL = 'full'
_SECTION_GOVERNANCE_STAGES = {
    _SECTION_GOVERNANCE_STAGE_WARN,
    _SECTION_GOVERNANCE_STAGE_CHANGED,
    _SECTION_GOVERNANCE_STAGE_FULL,
}
_SECTION_GOVERNANCE_TREND_BASELINE = 'resources/locks/section-governance.baseline.json'
_POLICY_MODES = {
    _POLICY_MODE_FAST,
    _POLICY_MODE_LOCAL,
    _POLICY_MODE_FULL,
    _POLICY_MODE_SCHEDULED,
}
_POLICY_CHANGES_MD_ENV = 'DI_EFFECT_POLICY_CHANGES_MD'
_MAX_INLINE_TARGETS = 200
_MAX_INLINE_TARGETS_LEN = 6000
_CLI_TOOLING_PATHS = {
    'scripts/_shared/_cli_inventory.py',
}
_TEXT_SUFFIXES = TEXT_SUFFIXES

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Run di-effect policy gates.', add_completion=False)

# Helpers


_DEFAULTS = SimpleNamespace(
    verbose_output=False,
    evidence_dir=None,
    evidence_tag=None,
    list_gates=False,
    list_json=False,
    policy_mode=None,
    fast=False,
    changed_only=False,
    base=None,
    head=None,
    docs_changed_only=None,
    mypy_changed_only=None,
    cli_changed_only=None,
    mermaid_jobs=None,
    mermaid_cache=None,
    mermaid_config=None,
)


@app.command()
def run(  # noqa: PLR0913, C901 - CLI options surface
    ctx: typer.Context,
    verbose_output: bool = typer.Option(
        _DEFAULTS.verbose_output,
        '--verbose-output',
        help='Emit verbose output.',
    ),
    evidence_dir: Optional[str] = typer.Option(
        _DEFAULTS.evidence_dir,
        '--evidence-dir',
        help='Evidence directory override.',
    ),
    evidence_tag: Optional[str] = typer.Option(
        _DEFAULTS.evidence_tag,
        '--evidence-tag',
        help='Evidence tag override.',
    ),
    list_gates: bool = typer.Option(
        _DEFAULTS.list_gates,
        '--list',
        help='List policy gates without running them.',
    ),
    list_json: bool = typer.Option(
        _DEFAULTS.list_json,
        '--json',
        help='Emit gate list as JSON (requires --list).',
    ),
    policy_mode: Optional[str] = typer.Option(
        _DEFAULTS.policy_mode,
        '--mode',
        help='Policy mode: fast, full, or scheduled.',
    ),
    fast: bool = typer.Option(
        _DEFAULTS.fast,
        '--fast',
        help='Run fast policy mode (changed-only).',
    ),
    changed_only: bool = typer.Option(
        _DEFAULTS.changed_only,
        '--changed-only',
        help='Only run checks relevant to changed files.',
    ),
    base: Optional[str] = typer.Option(
        _DEFAULTS.base,
        '--base',
        help='Base git ref for changed-only.',
    ),
    head: Optional[str] = typer.Option(
        _DEFAULTS.head,
        '--head',
        help='Head git ref for changed-only.',
    ),
    docs_changed_only: Optional[bool] = typer.Option(
        _DEFAULTS.docs_changed_only,
        '--docs-changed-only/--docs-full',
        help='Limit markdown/doc checks to changed markdown files.',
    ),
    mypy_changed_only: Optional[bool] = typer.Option(
        _DEFAULTS.mypy_changed_only,
        '--mypy-changed-only/--mypy-full',
        help='Limit mypy to changed package Python files.',
    ),
    cli_changed_only: Optional[bool] = typer.Option(
        _DEFAULTS.cli_changed_only,
        '--cli-changed-only/--cli-full',
        help='Limit CLI smoke/completions checks to changed CLI targets.',
    ),
    mermaid_jobs: Optional[int] = typer.Option(
        _DEFAULTS.mermaid_jobs,
        '--mermaid-jobs',
        help='Override Mermaid render parallelism.',
    ),
    mermaid_cache: Optional[bool] = typer.Option(
        _DEFAULTS.mermaid_cache,
        '--mermaid-cache/--no-mermaid-cache',
        help='Enable/disable Mermaid render cache.',
    ),
    mermaid_config: Optional[str] = typer.Option(
        _DEFAULTS.mermaid_config,
        '--mermaid-config',
        help='Mermaid CLI config file path override.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run policy gates based on configured mode and changes."""
    args = SimpleNamespace(
        verbose_output=verbose_output,
        evidence_dir=evidence_dir,
        evidence_tag=evidence_tag,
        list_gates=list_gates,
        list_json=list_json,
        policy_mode=policy_mode,
        fast=fast,
        changed_only=changed_only,
        base=base,
        head=head,
        docs_changed_only=docs_changed_only,
        mypy_changed_only=mypy_changed_only,
        cli_changed_only=cli_changed_only,
        mermaid_jobs=mermaid_jobs,
        mermaid_cache=mermaid_cache,
        mermaid_config=mermaid_config,
    )
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    _apply_policy_mode(args)
    if args.docs_changed_only is None:
        default_docs_changed = args.policy_mode in {_POLICY_MODE_FAST, _POLICY_MODE_LOCAL}
        args.docs_changed_only = get_env_bool(
            _POLICY_DOCS_CHANGED_ENV, default=default_docs_changed
        )
    if args.mypy_changed_only is None:
        default_mypy_changed = args.policy_mode in {
            _POLICY_MODE_FAST,
            _POLICY_MODE_LOCAL,
            _POLICY_MODE_FULL,
        }
        args.mypy_changed_only = get_env_bool(
            _POLICY_MYPY_CHANGED_ENV, default=default_mypy_changed
        )
    if args.cli_changed_only is None:
        default_cli_changed = args.policy_mode in {_POLICY_MODE_FAST, _POLICY_MODE_LOCAL}
        args.cli_changed_only = get_env_bool(_POLICY_CLI_CHANGED_ENV, default=default_cli_changed)
    _validate_list_mode(args)
    validate_evidence_options(args.evidence_dir, args.evidence_tag)
    if args.fast:
        args.changed_only = True
    if args.base is None:
        args.base = get_env('DI_EFFECT_DIFF_BASE', default=None)
    root = repo_root()
    changed_files, change_flags = _resolve_changed(root, args)
    docs_scoped_files = _resolve_docs_scoped_files(root, args, changed_files)
    section_governance_stage = _resolve_section_governance_stage(args.policy_mode)
    steps = _policy_steps(
        args.changed_only,
        args.base,
        args.head,
        root,
        changed_files,
        docs_scoped_files,
        args.docs_changed_only,
        args.mypy_changed_only,
        args.cli_changed_only,
        change_flags,
        args.policy_mode,
        args.mermaid_jobs,
        args.mermaid_cache,
        args.mermaid_config,
    )
    if args.list_gates:
        _emit_gate_list(
            steps,
            changed_only=args.changed_only,
            change_flags=change_flags,
            changed_files=changed_files,
            list_json=args.list_json,
            policy_mode=args.policy_mode,
        )
        return 0
    env = apply_pythonpath()
    env.setdefault('DI_EFFECT_RESOURCE_STRICT', '1')
    evidence = EvidenceSession.from_args(
        root=root,
        args=args,
        log_name='policy-gates.log',
        metadata={
            'tool': 'run_policy',
            'policy_mode': args.policy_mode,
            'section_governance_stage': section_governance_stage,
            'changed_only': args.changed_only,
            'base': args.base,
            'head': args.head,
            'docs_changed_only': args.docs_changed_only,
            'cli_changed_only': args.cli_changed_only,
        },
    )

    evidence.emit(f'policy_mode={args.policy_mode}')
    evidence.emit(f'section_governance_stage={section_governance_stage}')
    if args.verbose_output:
        evidence.emit(f'PYTHONPATH={env["PYTHONPATH"]}')
    if args.docs_changed_only and docs_scoped_files is None:
        evidence.emit('docs_changed_only requested but diff unavailable; running full doc checks.')
    if args.cli_changed_only and changed_files is None:
        evidence.emit('cli_changed_only requested but diff unavailable; running full CLI checks.')

    changed_files, change_flags, docs_scoped_files, steps = _handle_changed_only(
        args, changed_files, change_flags, docs_scoped_files, root, steps, evidence
    )

    exit_code = 0
    try:
        exit_code, ran_any, timings = _run_steps(
            steps,
            args=args,
            env=env,
            root=root,
            evidence=evidence,
            change_flags=change_flags,
            changed_files=changed_files,
        )
        _emit_timing_summary(evidence, timings, verbose=args.verbose_output)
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
# Helpers
# ============================================================================


def _normalize_changed(paths: List[str]) -> List[str]:
    """Normalize changed."""
    return [normalize_slash_path(path) for path in paths]


def _has_prefix(paths: List[str], prefixes: List[str]) -> bool:
    """Return whether prefix."""
    return any(path.startswith(prefix) for path in paths for prefix in prefixes)


def _has_suffix(paths: List[str], suffixes: List[str]) -> bool:
    """Return whether suffix."""
    return any(path.endswith(suffix) for path in paths for suffix in suffixes)


def _is_text_path(path: str) -> bool:
    """Return True when the path is a text file by suffix."""
    return any(path.endswith(suffix) for suffix in _TEXT_SUFFIXES)


def _build_change_flags(paths: List[str]) -> dict:
    """Build change flags."""
    normalized = _normalize_changed(paths)
    flags = {
        'packages': _has_prefix(normalized, [f'{PACKAGES_DIRNAME}/']),
        'scripts': _has_prefix(normalized, [f'{SCRIPTS_DIRNAME}/']),
        'tools': _has_prefix(normalized, [f'{TOOLS_DIRNAME}/']),
        'tests': _has_prefix(normalized, ['tests/']),
        'specs': _has_prefix(normalized, ['specs/']),
        'changes': _has_prefix(normalized, ['changes/']),
        'core': _has_prefix(normalized, [f'{PACKAGES_DIRNAME}/{CORE_PACKAGE}/']),
        'compat': _has_prefix(normalized, [f'{PACKAGES_DIRNAME}/{COMPAT_PACKAGE}/']),
        'data': _has_prefix(normalized, [f'{PACKAGES_DIRNAME}/{DATA_PACKAGE}/']),
        'cli': _has_prefix(
            normalized,
            [
                f'{SCRIPTS_DIRNAME}/',
                f'{TOOLS_DIRNAME}/',
                f'{PACKAGES_DIRNAME}/{CLI_PACKAGE}/',
            ],
        ),
        'examples': _has_prefix(normalized, [f'{EXAMPLES_DIRNAME}/']),
        'docs': _has_prefix(normalized, [f'{DOCS_DIRNAME}/']),
        'docs_ssot': _has_prefix(normalized, [f'{DOCS_DIRNAME}/ssot/']),
        'planning': _has_prefix(normalized, [f'{DOCS_DIRNAME}/ssot/planning/']),
        'idea': _has_prefix(normalized, ['.idea/']) or _has_suffix(normalized, ['.iml']),
        'ide_config': _has_prefix(normalized, ['.config/ide/'])
        or _has_suffix(normalized, ['.iml'])
        or 'scripts/sync/sync_ide_settings.py' in normalized,
        'config': _has_prefix(normalized, ['.config/'])
        or _has_suffix(normalized, ['.pre-commit-config.yaml'])
        or 'scripts/checks/check_config_layout.py' in normalized,
        'requirements': _has_prefix(normalized, ['requirements'])
        or _has_suffix(normalized, ['.lock']),
        'pyproject': _has_suffix(normalized, ['pyproject.toml']),
        'python': _has_suffix(normalized, ['.py']),
        'text': any(_is_text_path(path) for path in normalized),
        'markdown': _has_suffix(normalized, ['.md']),
        'resources': _has_prefix(normalized, ['resources/']),
        'docs_ssot_md': any(
            path.startswith(f'{DOCS_DIRNAME}/ssot/') and path.endswith('.md') for path in normalized
        ),
        'docs_ssot_adr': any(
            path.startswith(f'{DOCS_DIRNAME}/ssot/adr/') and path.endswith('.md')
            for path in normalized
        ),
        'toml': _has_suffix(normalized, ['.toml']),
        'lint_config': _has_prefix(normalized, ['.config/lint/']),
        'ci_templates': _has_prefix(normalized, ['.config/ci/', '.github/', '.gitlab/'])
        or '.gitlab-ci.yml' in normalized,
        'mcp': _has_prefix(
            normalized,
            [
                '.ai/mcp/',
                'tools/mcp/',
                'packages/di-effect-tooling/src/di_effect_tooling/mcp/',
                'packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/',
            ],
        ),
        'quality_inventory': any(
            path.startswith(
                (
                    'scripts/checks/',
                    'scripts/run/',
                    'scripts/generate/',
                    '.config/lint/',
                    'docs/_generated/quality_tooling_inventory.',
                )
            )
            or path == '.pre-commit-config.yaml'
            or path == 'justfile'
            or path == '.config/tooling/repo/lint_gates.toml'
            for path in normalized
        ),
        'governance_reporting': any(
            path.startswith(
                (
                    'docs/ssot/',
                    'scripts/checks/check_section_governance.py',
                    'scripts/generate/generate_governance_mapping.py',
                    'scripts/maintenance/generate_governance_scorecard.py',
                    'scripts/generate/generate_quality_tool_inventory.py',
                    'scripts/checks/check_quality_tooling_inventory.py',
                    'docs/_generated/governance_',
                )
            )
            or path == '.config/tooling/repo/lint_gates.toml'
            for path in normalized
        ),
        'ty_baseline': 'rules/lint/baselines/ty-baseline.json' in normalized,
    }
    flags['policy'] = flags['data']
    return flags


def _ruff_default_paths() -> List[str]:
    """Return ruff default paths."""
    return list(PYTHON_QUALITY_RUFF_SCOPE)


def _collect_ruff_targets(
    root: Path,
    changed_files: Optional[List[str]],
    flags: Optional[dict],
) -> List[str]:
    """Return collect ruff targets."""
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


def _collect_pydoclint_targets(root: Path, changed_files: Optional[List[str]]) -> List[str]:
    """Return changed Python targets for pydoclint."""
    return _collect_changed_python_targets(
        root, changed_files, list(PYTHON_QUALITY_DOCSTRING_TARGET_DIRS)
    )


def _collect_docstr_targets(root: Path, changed_files: Optional[List[str]]) -> List[str]:
    """Return changed Python targets for docstring coverage."""
    return _collect_changed_python_targets(
        root, changed_files, list(PYTHON_QUALITY_DOCSTRING_TARGET_DIRS)
    )


def _path_under_roots(path: Path, roots: List[Path]) -> bool:
    """Return whether path is under any of the roots."""
    for root in roots:
        try:
            path.relative_to(root)
            return True
        except ValueError:
            continue
    return False


def _py36_allowed_roots(root: Path) -> List[Path]:
    """Return roots scanned by the Python 3.6 compatibility check."""
    roots = [path.resolve() for path in package_src_paths(root)]
    for extra in PYTHON_QUALITY_PY36_EXTRA_ROOTS:
        path = (root / extra).resolve()
        if path.exists():
            roots.append(path)
    return roots


def _collect_py36_targets(root: Path, changed_files: Optional[List[str]]) -> List[str]:
    """Return changed Python targets for Python 3.6 compatibility."""
    if not changed_files:
        return []
    allowed_roots = _py36_allowed_roots(root)
    if not allowed_roots:
        return []
    normalized = _normalize_changed(changed_files)
    targets: List[str] = []
    seen = set()
    for path in normalized:
        if not path.endswith('.py'):
            continue
        full_path = (root / Path(path)).resolve()
        if not full_path.is_file():
            continue
        if not _path_under_roots(full_path, allowed_roots):
            continue
        if path in seen:
            continue
        seen.add(path)
        targets.append(path)
    return targets


def _collect_changed_package_python_targets(
    root: Path, changed_files: Optional[List[str]]
) -> List[str]:
    """Return changed package Python targets."""
    return _collect_changed_python_targets(
        root,
        changed_files,
        list(PYTHON_QUALITY_CHANGED_PACKAGE_ROOTS),
    )


def _collect_changed_python_targets(
    root: Path,
    changed_files: Optional[List[str]],
    roots: Sequence[str],
) -> List[str]:
    """Return changed Python targets under the provided roots."""
    if not changed_files:
        return []
    normalized = _normalize_changed(changed_files)
    targets: List[str] = []
    seen = set()
    prefixes = tuple(f'{root_name}/' for root_name in roots)
    for path in normalized:
        if not path.endswith(('.py', '.pyi')):
            continue
        if not path.startswith(prefixes):
            continue
        full_path = (root / Path(path)).resolve()
        if not full_path.is_file():
            continue
        if path in seen:
            continue
        seen.add(path)
        targets.append(path)
    return targets


def _append_pydoclint_step(
    steps: List[dict],
    *,
    root: Path,
    changed_only: bool,
    changed_files: Optional[List[str]],
) -> None:
    """Append the pydoclint policy step when applicable."""
    pydoclint_targets: Optional[List[str]] = None
    if changed_only and changed_files is not None:
        pydoclint_targets = _collect_pydoclint_targets(root, changed_files)
        if not pydoclint_targets:
            return
    command = [sys.executable, 'scripts/run/run_pydoclint.py']
    if pydoclint_targets:
        command.extend(pydoclint_targets)
    steps.append(
        _make_step(
            'Check pydoclint',
            command,
            requires=['python'],
        )
    )


def _append_docstr_coverage_step(
    steps: List[dict],
    *,
    root: Path,
    changed_only: bool,
    changed_files: Optional[List[str]],
) -> None:
    """Append the docstring coverage policy step when applicable."""
    docstr_targets: Optional[List[str]] = None
    if changed_only and changed_files is not None:
        docstr_targets = _collect_docstr_targets(root, changed_files)
        if not docstr_targets:
            return
    config_path = DOCSTR_COVERAGE_STRICT_CONFIG if changed_only else DOCSTR_COVERAGE_CONFIG
    command = [
        sys.executable,
        'scripts/run/run_docstr_coverage.py',
        '--docstr-config',
        str(config_path),
    ]
    if docstr_targets:
        command.extend(docstr_targets)
    steps.append(
        _make_step(
            'Check docstring coverage',
            command,
            requires=['python'],
        )
    )


def _append_mypy_step(
    steps: List[dict],
    *,
    root: Path,
    changed_files: Optional[List[str]],
    mypy_changed_only: bool,
) -> None:
    """Append the mypy policy step when applicable."""
    mypy_targets: Optional[List[str]] = None
    if mypy_changed_only and changed_files is not None:
        mypy_targets = _collect_changed_package_python_targets(root, changed_files)
        if not mypy_targets:
            return
    command = [sys.executable, 'scripts/run/run_mypy.py']
    if mypy_targets:
        command.extend(mypy_targets)
    steps.append(
        _make_step(
            'Check mypy',
            command,
            requires=['python', 'pyproject'],
        )
    )


def _append_ty_step(
    steps: List[dict],
    *,
    root: Path,
    changed_files: Optional[List[str]],
    ty_changed_only: bool,
) -> None:
    """Append the ty policy step when applicable."""
    if sys.version_info < (3, 8):
        return
    if ty_changed_only and changed_files is None:
        return
    ty_targets: Optional[List[str]] = None
    if ty_changed_only and changed_files is not None:
        ty_targets = _collect_changed_package_python_targets(root, changed_files)
        if not ty_targets:
            return
    command = [sys.executable, 'scripts/run/run_ty.py']
    if ty_targets:
        command.extend(ty_targets)
    steps.append(
        _make_step(
            'Check ty',
            command,
            requires=['python', 'pyproject'],
        )
    )


def _build_py36_step(
    root: Path,
    *,
    changed_only: bool,
    changed_files: Optional[List[str]],
) -> Optional[dict]:
    """Build the Python 3.6 compatibility step when applicable."""
    py36_targets: Optional[List[str]] = None
    if changed_only and changed_files is not None:
        py36_targets = _collect_py36_targets(root, changed_files)
        if not py36_targets:
            return None
    command = [sys.executable, 'scripts/checks/check_py36_compat.py']
    if py36_targets:
        command.extend(py36_targets)
    return _make_step(
        'Check Python 3.6 compatibility',
        command,
        requires=['python'],
    )


def _collect_markdown_targets(root: Path, changed_files: Optional[List[str]]) -> List[str]:
    """Return changed Markdown targets."""
    if not changed_files:
        return []
    normalized = _normalize_changed(changed_files)
    targets: List[str] = []
    seen = set()
    for path in normalized:
        if not path.lower().endswith('.md'):
            continue
        full_path = (root / Path(path)).resolve()
        if not full_path.is_file():
            continue
        if path in seen:
            continue
        seen.add(path)
        targets.append(path)
    return targets


def _include_changes_md(policy_mode: str) -> bool:
    """Return whether changes/ markdown should be included."""
    return get_env_bool(
        _POLICY_CHANGES_MD_ENV,
        default=policy_mode in (_POLICY_MODE_FULL, _POLICY_MODE_SCHEDULED),
    )


def _filter_markdown_targets(markdown_targets: List[str], *, include_changes: bool) -> List[str]:
    """Return markdown targets filtered for policy checks."""
    if include_changes:
        return markdown_targets
    return [path for path in markdown_targets if not path.startswith('changes/')]


def _is_cli_script_path(path: str) -> bool:
    """Return True when a path is a CLI script under scripts/tools."""
    return path.startswith((f'{SCRIPTS_DIRNAME}/', f'{TOOLS_DIRNAME}/')) and path.endswith('.py')


def _is_cli_script_file(path: Path) -> bool:
    """Return True when the CLI script file exists."""
    return path.exists() and path.is_file()


def _collect_cli_smoke_targets(root: Path, changed_files: Optional[List[str]]) -> List[str]:
    """Return changed CLI targets."""
    if not changed_files:
        return []
    normalized = _normalize_changed(changed_files)
    targets: List[str] = []
    seen = set()
    cli_prefix = f'{PACKAGES_DIRNAME}/{CLI_PACKAGE}/'
    if any(path.startswith(cli_prefix) for path in normalized):
        package_target = f'{PACKAGES_DIRNAME}/{CLI_PACKAGE}'
        seen.add(package_target)
        targets.append(package_target)
    for path in normalized:
        if not _is_cli_script_path(path):
            continue
        full_path = (root / Path(path)).resolve()
        if not _is_cli_script_file(full_path):
            continue
        if not is_cli_script(full_path):
            continue
        if path in seen:
            continue
        seen.add(path)
        targets.append(path)
    return targets


def _collect_bom_targets(root: Path, changed_files: Optional[List[str]]) -> List[str]:
    """Return text file targets for BOM checks."""
    if not changed_files:
        return []
    normalized = _normalize_changed(changed_files)
    targets: List[str] = []
    seen = set()
    for path in normalized:
        if not _is_text_path(path):
            continue
        try:
            full_path = (root / Path(path)).resolve()
        except OSError:
            full_path = root / Path(path)
        if not full_path.exists() or not full_path.is_file():
            continue
        if path in seen:
            continue
        seen.add(path)
        targets.append(path)
    return targets


def _should_inline_bom_targets(targets: List[str]) -> bool:
    """Return True when BOM targets are safe to inline on the command line."""
    if os.name != 'nt':
        return True
    if not targets:
        return True
    total_len = sum(len(path) for path in targets) + len(targets) * 2
    return not (len(targets) > _MAX_INLINE_TARGETS or total_len > _MAX_INLINE_TARGETS_LEN)


def _should_inline_doc_targets(targets: List[str]) -> bool:
    """Return True when doc targets are safe to inline on the command line."""
    if os.name != 'nt':
        return True
    if not targets:
        return True
    total_len = sum(len(path) for path in targets) + len(targets) * 2
    return not (len(targets) > _MAX_INLINE_TARGETS or total_len > _MAX_INLINE_TARGETS_LEN)


def _has_missing_cli_scripts(root: Path, normalized: List[str]) -> bool:
    """Return whether deleted CLI script paths are present."""
    for path in normalized:
        if not _is_cli_script_path(path):
            continue
        full_path = (root / Path(path)).resolve()
        if not full_path.exists():
            return True
    return False


def _resolve_cli_change_flags(root: Path, changed_files: Optional[List[str]]) -> dict:
    """Return CLI change flags for changed-only runs."""
    flags = {
        'cli_apps': False,
        'cli_inventory': False,
        'cli_completions': False,
        'cli_smoke': False,
    }
    if not changed_files:
        return flags
    normalized = _normalize_changed(changed_files)
    cli_tooling_changed = any(path in _CLI_TOOLING_PATHS for path in normalized)
    cli_targets = _collect_cli_smoke_targets(root, changed_files)
    missing_cli_scripts = _has_missing_cli_scripts(root, normalized)
    cli_apps = bool(cli_targets) or missing_cli_scripts
    flags['cli_apps'] = cli_apps
    flags['cli_inventory'] = cli_apps or cli_tooling_changed
    flags['cli_completions'] = cli_apps or cli_tooling_changed
    flags['cli_smoke'] = bool(cli_targets)
    return flags


def _make_step(
    label: str,
    command: List[str],
    requires: Optional[List[str]] = None,
    modes: Optional[List[str]] = None,
) -> dict:
    """Build step."""
    return {
        'label': label,
        'command': command,
        'requires': list(requires or []),
        'modes': list(modes or []),
    }


def _should_run_step(
    step: dict,
    *,
    changed_only: bool,
    flags: dict,
    changed_files: Optional[List[str]],
    policy_mode: str,
) -> bool:
    """Return whether run step."""
    if step.get('disabled'):
        return False
    modes = step.get('modes') or []
    if modes and policy_mode not in modes:
        return False
    if not changed_only or changed_files is None:
        return True
    requires = step.get('requires') or []
    if not requires:
        return True
    return any(flags.get(requirement, False) for requirement in requires)


def _policy_steps(  # noqa: PLR0913, PLR0912, C901 - policy step builder
    changed_only: bool,
    base: Optional[str],
    head: Optional[str],
    root: Path,
    changed_files: Optional[List[str]],
    docs_scoped_files: Optional[List[str]],
    docs_changed_only: bool,
    mypy_changed_only: bool,
    cli_changed_only: bool,
    flags: dict,
    policy_mode: str,
    mermaid_jobs: Optional[int],
    mermaid_cache: Optional[bool],
    mermaid_config: Optional[str],
) -> List[dict]:
    """Return policy steps."""
    appendix_command = [sys.executable, 'scripts/generate/generate_policy_appendix.py']
    module_layout_command = [sys.executable, 'scripts/checks/check_module_layout.py']
    visibility_command = [sys.executable, 'scripts/checks/check_visibility_paths.py']
    full_module_layout = get_env_bool('DI_EFFECT_MODULE_LAYOUT_FULL', default=False) or (
        policy_mode in (_POLICY_MODE_FULL, _POLICY_MODE_SCHEDULED)
    )
    if changed_only or not full_module_layout:
        module_layout_command.append('--changed-only')
        if base:
            module_layout_command.extend(['--base', base])
        if head:
            module_layout_command.extend(['--head', head])
    full_visibility = get_env_bool('DI_EFFECT_VISIBILITY_FULL', default=False) or (
        policy_mode in (_POLICY_MODE_FULL, _POLICY_MODE_SCHEDULED)
    )
    if changed_only or not full_visibility:
        visibility_command.append('--changed-only')
        if base:
            visibility_command.extend(['--base', base])
        if head:
            visibility_command.extend(['--head', head])
    mermaid_command = [
        sys.executable,
        'scripts/checks/check_mermaid_render.py',
        '--root',
        'docs',
    ]
    if mermaid_jobs is not None:
        mermaid_command.extend(['--jobs', str(mermaid_jobs)])
    if mermaid_cache is not None:
        mermaid_command.append('--cache' if mermaid_cache else '--no-cache')
    if mermaid_config is not None:
        mermaid_command.extend(['--mermaid-config', mermaid_config])
    target_files = docs_scoped_files if docs_scoped_files is not None else changed_files
    markdown_targets = _collect_markdown_targets(root, target_files)
    markdown_targets_for_checks = _filter_markdown_targets(
        markdown_targets,
        include_changes=_include_changes_md(policy_mode),
    )
    if markdown_targets_for_checks and not _should_inline_doc_targets(markdown_targets_for_checks):
        emit_line('Markdown targets too long for inline args; scanning full tree.')
        markdown_targets_for_checks = []
    docs_targets = [
        path for path in markdown_targets_for_checks if path.startswith(f'{DOCS_DIRNAME}/')
    ]
    if docs_targets:
        mermaid_command.extend(docs_targets)
    ssot_targets = [
        path for path in markdown_targets_for_checks if path.startswith(f'{DOCS_DIRNAME}/ssot/')
    ]
    if ssot_targets and not _should_inline_doc_targets(ssot_targets):
        emit_line('SSOT targets too long for inline args; scanning full tree.')
        ssot_targets = []
    adr_targets = [path for path in ssot_targets if path.startswith(f'{DOCS_DIRNAME}/ssot/adr/')]
    cli_targets = _collect_cli_smoke_targets(root, target_files)
    cli_smoke_command = (
        [sys.executable, 'scripts/checks/check_cli_smoke.py', *cli_targets]
        if cli_targets
        else [sys.executable, 'scripts/checks/check_cli_smoke.py']
    )
    cli_completions_command = (
        [sys.executable, 'scripts/checks/check_cli_completions.py', *cli_targets]
        if cli_targets
        else [sys.executable, 'scripts/checks/check_cli_completions.py']
    )
    bom_command = [sys.executable, 'scripts/checks/check_bom.py']
    if changed_only and changed_files is not None:
        bom_targets = _collect_bom_targets(root, changed_files)
        if bom_targets:
            if _should_inline_bom_targets(bom_targets):
                bom_command.extend(bom_targets)
            else:
                emit_line('BOM targets too long for inline args; scanning full tree.')
    section_governance_stage = _resolve_section_governance_stage(policy_mode)
    section_governance_command = [
        sys.executable,
        'scripts/checks/check_section_governance.py',
        '--check',
        '--atlas-out',
        'var/reports/compliance/section-governance.json',
    ]
    if section_governance_stage == _SECTION_GOVERNANCE_STAGE_WARN:
        section_governance_command.append('--warn-only')
    elif section_governance_stage == _SECTION_GOVERNANCE_STAGE_CHANGED:
        section_governance_command.append('--changed-only')
        if base:
            section_governance_command.extend(['--base', base])
        if head:
            section_governance_command.extend(['--head', head])
    elif section_governance_stage == _SECTION_GOVERNANCE_STAGE_FULL:
        section_governance_command.extend(
            [
                '--trend-baseline',
                _SECTION_GOVERNANCE_TREND_BASELINE,
                '--fail-on-regression',
            ]
        )
    no_shims_command = [
        sys.executable,
        'scripts/checks/check_no_shims_or_deprecated.py',
        '--changed-only',
    ]
    if base:
        no_shims_command.extend(['--base', base])
    if head:
        no_shims_command.extend(['--head', head])
    format_selection_changed_command = [
        sys.executable,
        'scripts/checks/check_format_selection.py',
        '--changed-only',
    ]
    if base:
        format_selection_changed_command.extend(['--base', base])
    if head:
        format_selection_changed_command.extend(['--head', head])
    format_selection_warning_command = [
        sys.executable,
        'scripts/checks/check_format_selection.py',
        '--warn-only',
    ]
    ty_baseline_check_command = [
        sys.executable,
        'scripts/checks/check_ty_baseline.py',
        '--changed-only',
    ]
    if base:
        ty_baseline_check_command.extend(['--base', base])
    if head:
        ty_baseline_check_command.extend(['--head', head])
    ty_baseline_report_command = [
        sys.executable,
        'scripts/maintenance/generate_ty_baseline_report.py',
        '--changed-only',
    ]
    if base:
        ty_baseline_report_command.extend(['--base', base])
    if head:
        ty_baseline_report_command.extend(['--head', head])
    ty_wave_plan_command = [
        sys.executable,
        'scripts/maintenance/plan_ty_debt_waves.py',
        '--changed-only',
    ]
    if base:
        ty_wave_plan_command.extend(['--base', base])
    if head:
        ty_wave_plan_command.extend(['--head', head])
    format_selection_full_strict = get_env_bool(_POLICY_FORMAT_FULL_STRICT_ENV, default=False)
    include_cli_checks = not (cli_changed_only and changed_files is not None and not cli_targets)
    py36_step = _build_py36_step(
        root,
        changed_only=changed_only,
        changed_files=changed_files,
    )
    doc_checks_enabled = not (
        docs_changed_only and docs_scoped_files is not None and not markdown_targets_for_checks
    )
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
            'Check format selection guide allowlist',
            [sys.executable, 'scripts/sync/sync_format_selection_guide.py', '--check'],
            requires=['docs_ssot'],
        ),
        _make_step(
            'Check MCP example overlay sync',
            [sys.executable, 'scripts/sync/sync_mcp_examples.py', '--check'],
            requires=['packages', 'cli'],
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
            'Check lock platform markers',
            [sys.executable, 'scripts/checks/check_lock_platform_markers.py'],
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
        *([py36_step] if py36_step else []),
        _make_step(
            'Check CLI framework',
            [sys.executable, 'scripts/checks/check_cli_framework.py'],
            requires=['cli_apps'],
        ),
        _make_step(
            'Check CLI config wiring',
            [sys.executable, 'scripts/checks/check_cli_config.py'],
            requires=['cli_apps'],
        ),
        *(
            [
                _make_step(
                    'Check CLI smoke',
                    cli_smoke_command,
                    requires=['cli_smoke'],
                )
            ]
            if include_cli_checks
            else []
        ),
        _make_step(
            'Check CLI inventory',
            [sys.executable, 'scripts/sync/sync_cli_inventory.py', '--check'],
            requires=['cli_inventory', 'docs_ssot'],
        ),
        _make_step(
            'Check quality tooling inventory',
            [sys.executable, 'scripts/generate/generate_quality_tool_inventory.py', '--check'],
            requires=['quality_inventory'],
            modes=list(QUALITY_INVENTORY_POLICY_MODES),
        ),
        _make_step(
            'Check quality tooling inventory coverage',
            [sys.executable, 'scripts/checks/check_quality_tooling_inventory.py'],
            requires=['quality_inventory'],
            modes=list(QUALITY_INVENTORY_COVERAGE_MODES),
        ),
        _make_step(
            'Check ty baseline policy',
            ty_baseline_check_command,
            requires=['ty_baseline'],
        ),
        _make_step(
            'Generate ty baseline report',
            ty_baseline_report_command,
            requires=['ty_baseline'],
        ),
        _make_step(
            'Generate ty baseline debt wave plan',
            ty_wave_plan_command,
            requires=['ty_baseline'],
        ),
        _make_step(
            'Audit strict quality profiles',
            [sys.executable, 'scripts/run/run_quality_strict_audits.py'],
            requires=['lint_config', 'text'],
            modes=list(QUALITY_STRICT_AUDIT_MODES),
        ),
        _make_step(
            'Audit advisory quality checks',
            [sys.executable, 'scripts/run/run_quality_advisory_audits.py'],
            requires=['text'],
            modes=list(QUALITY_ADVISORY_MODES),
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
            requires=['cli_apps'],
        ),
        _make_step(
            'Check plugin manifest schema',
            [sys.executable, 'scripts/checks/check_plugin_manifest_schema.py'],
            requires=['core'],
        ),
        *(
            [
                _make_step(
                    'Check CLI completions',
                    cli_completions_command,
                    requires=['cli_completions'],
                )
            ]
            if include_cli_checks
            else []
        ),
        _make_step(
            'Check TypeVar imports',
            [
                sys.executable,
                'scripts/checks/check_typevar_imports.py',
                str(package_module_path(CORE_PACKAGE, root)),
            ],
            requires=['core'],
        ),
        _make_step(
            'Check compat imports',
            [sys.executable, 'scripts/checks/check_compat_imports.py'],
            requires=['packages'],
        ),
        _make_step(
            'Check compatibility-marker keywords',
            no_shims_command,
            requires=['text'],
        ),
        _make_step(
            'Check require_callable usage',
            [sys.executable, 'scripts/checks/check_require_callable.py'],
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
            'Check internal imports policy sync',
            [
                sys.executable,
                '-m',
                'scripts.sync.sync_internal_imports_policy',
                '--check',
            ],
            requires=['packages', 'tests', 'examples', 'scripts', 'tools', 'config'],
        ),
        _make_step(
            'Check internal imports',
            [sys.executable, 'scripts/checks/check_internal_imports.py'],
            requires=['packages', 'tests', 'examples', 'scripts', 'tools', 'config'],
        ),
        _make_step(
            'Check import linter',
            [sys.executable, '-m', 'scripts.run.run_import_linter'],
            requires=['packages'],
            modes=list(POLICY_GATE_IMPORT_LINTER_MODES),
        ),
        _make_step(
            'Check BOM markers and line endings',
            bom_command,
            requires=['text'],
        ),
        _make_step(
            'Check doc naming',
            [sys.executable, 'scripts/checks/check_doc_naming.py', *ssot_targets]
            if ssot_targets
            else [sys.executable, 'scripts/checks/check_doc_naming.py'],
            requires=['docs_ssot_md'],
        ),
        _make_step(
            'Check doc placeholders',
            [
                sys.executable,
                'scripts/maintenance/scan_placeholders.py',
                '--root',
                'docs/ssot',
                *ssot_targets,
            ]
            if ssot_targets
            else [
                sys.executable,
                'scripts/maintenance/scan_placeholders.py',
                '--root',
                'docs/ssot',
            ],
            requires=['docs_ssot_md'],
        ),
        _make_step(
            'Heal MCP memory root pollution',
            [sys.executable, 'scripts/maintenance/heal_mcp_memory_root_pollution.py'],
        ),
        _make_step(
            'Check root artifacts', [sys.executable, 'scripts/checks/check_root_artifacts.py']
        ),
        _make_step(
            'Check MCP render contract',
            [sys.executable, 'scripts/checks/check_mcp_render_contract.py'],
            requires=['mcp', 'config'],
        ),
        _make_step(
            'Check policy SSOT guard',
            [sys.executable, 'scripts/checks/check_policy_ssot_guard.py'],
            requires=['packages', 'config'],
        ),
        _make_step(
            'Check config layout', [sys.executable, 'scripts/checks/check_config_layout.py']
        ),
        _make_step('Check section governance', section_governance_command),
        _make_step(
            'Check governance mapping',
            [sys.executable, 'scripts/generate/generate_governance_mapping.py', '--check'],
            requires=['governance_reporting'],
        ),
        _make_step(
            'Generate governance scorecard',
            [sys.executable, 'scripts/maintenance/generate_governance_scorecard.py'],
            requires=['governance_reporting'],
            modes=[_POLICY_MODE_FULL, _POLICY_MODE_SCHEDULED],
        ),
        _make_step(
            'Check CI template consistency',
            [sys.executable, 'scripts/checks/check_ci_template_consistency.py'],
            requires=['ci_templates'],
        ),
        _make_step(
            'Check format selection (changed, blocking)',
            format_selection_changed_command,
            requires=['text'],
            modes=[_POLICY_MODE_FAST, _POLICY_MODE_LOCAL],
        ),
        _make_step(
            'Check format selection (full, warning)',
            format_selection_warning_command,
            requires=['text'],
            modes=[_POLICY_MODE_FULL, _POLICY_MODE_SCHEDULED],
        ),
        *(
            [
                _make_step(
                    'Check format selection (full, blocking)',
                    [sys.executable, 'scripts/checks/check_format_selection.py'],
                    requires=['text'],
                    modes=[_POLICY_MODE_FULL, _POLICY_MODE_SCHEDULED],
                )
            ]
            if format_selection_full_strict
            else []
        ),
        _make_step(
            'Check format template schema',
            [sys.executable, 'scripts/checks/check_format_template_schema.py'],
            requires=['text'],
        ),
        _make_step('Check var layout', [sys.executable, 'scripts/checks/check_var_layout.py']),
        _make_step(
            'Check tools state',
            [sys.executable, 'scripts/checks/check_tools_state.py'],
            requires=['tools', 'config'],
        ),
        _make_step(
            'Check test layout',
            [sys.executable, 'scripts/checks/check_test_layout.py'],
            requires=['tests'],
        ),
        _make_step(
            'Check module layout',
            module_layout_command,
            requires=['python'],
        ),
        _make_step(
            'Check package data layout',
            [sys.executable, 'scripts/checks/check_package_data_layout.py'],
            requires=['packages'],
        ),
        _make_step(
            'Check private import boundaries',
            visibility_command,
            requires=['packages'],
        ),
        _make_step(
            'Check non-canonical artifact paths',
            [sys.executable, 'scripts/checks/check_noncanonical_artifact_paths.py'],
            requires=['markdown'],
        ),
        _make_step(
            'Check script literals',
            [sys.executable, 'scripts/checks/check_script_literals.py'],
            requires=['text'],
        ),
        _make_step(
            'Check path-resolution wrappers',
            [sys.executable, 'scripts/checks/check_path_resolution_wrappers.py'],
            requires=['scripts'],
        ),
        _make_step(
            'Check script private-access',
            [sys.executable, 'scripts/checks/check_script_private_access.py'],
            requires=['scripts'],
        ),
        _make_step(
            'Check Bandit security',
            [sys.executable, '-m', 'scripts.run.run_bandit'],
            requires=['packages'],
            modes=list(POLICY_GATE_BANDIT_MODES),
        ),
        _make_step(
            'Check pip-audit security',
            [sys.executable, '-m', 'scripts.run.run_pip_audit'],
            requires=['requirements', 'pyproject'],
            modes=list(POLICY_GATE_PIP_AUDIT_MODES),
        ),
        _make_step(
            'Check Temporal runtime governance',
            [sys.executable, 'scripts/checks/check_temporal_runtime_governance.py'],
            requires=['text'],
        ),
        _make_step(
            'Audit process lifecycle governance',
            [sys.executable, 'scripts/maintenance/audit_process_lifecycle.py', '--strict'],
            requires=['text'],
        ),
        _make_step(
            'Check spec deltas',
            [sys.executable, 'scripts/checks/check_spec_deltas.py'],
        ),
        _make_step(
            'Check cross-platform compatibility',
            [
                sys.executable,
                'scripts/checks/check_cross_platform_compat.py',
                '--report-path',
                'var/reports/compliance/cross-platform-compat.json',
            ],
            requires=['text'],
        ),
        _make_step(
            'Check guidelines links',
            [sys.executable, 'scripts/checks/check_guidelines_links.py'],
            requires=['markdown'],
        ),
        _make_step(
            'Check resource registry',
            [sys.executable, 'scripts/generate/generate_resource_registry.py', '--check'],
            requires=['resources'],
        ),
        _make_step(
            'Check resource schema',
            [sys.executable, 'scripts/checks/check_resource_schema.py'],
            requires=['resources'],
        ),
        _make_step(
            'Check resource URIs',
            [sys.executable, 'scripts/checks/check_resource_uris.py'],
            requires=['resources', 'text'],
        ),
        _make_step(
            'Check resource script locations',
            [sys.executable, 'scripts/checks/check_resource_script_locations.py'],
            requires=['resources', 'text'],
        ),
        _make_step(
            'Generate compliance report',
            [sys.executable, 'scripts/run/run_compliance_report.py'],
            requires=['text'],
            modes=[_POLICY_MODE_FULL, _POLICY_MODE_SCHEDULED],
        ),
        _make_step(
            'Check compliance diff',
            [
                sys.executable,
                'scripts/maintenance/diff_compliance_report.py',
                '--baseline',
                'resources/locks/format-compliance.baseline.json',
                '--fail-on-new',
            ],
            requires=['text'],
            modes=[_POLICY_MODE_SCHEDULED],
        ),
        _make_step(
            'Generate format migration audit',
            [sys.executable, 'scripts/maintenance/format_migration_audit.py'],
            requires=['text'],
            modes=[_POLICY_MODE_FULL, _POLICY_MODE_SCHEDULED],
        ),
        _make_step(
            'Check Mermaid label length',
            [
                sys.executable,
                'scripts/checks/check_mermaid_label_len.py',
                '--root',
                'docs/ssot',
                *ssot_targets,
            ]
            if ssot_targets
            else [
                sys.executable,
                'scripts/checks/check_mermaid_label_len.py',
                '--root',
                'docs/ssot',
            ],
            requires=['docs_ssot_md'],
        ),
        _make_step(
            'Check doc anchors',
            [sys.executable, 'scripts/checks/check_doc_anchors.py', *ssot_targets]
            if ssot_targets
            else [sys.executable, 'scripts/checks/check_doc_anchors.py'],
            requires=['docs_ssot_md'],
        ),
        _make_step(
            'Check doc registry',
            [sys.executable, 'scripts/checks/check_doc_registry.py', *ssot_targets]
            if ssot_targets
            else [sys.executable, 'scripts/checks/check_doc_registry.py'],
            requires=['docs_ssot_md'],
        ),
        _make_step(
            'Check docs toctree',
            [sys.executable, 'scripts/maintenance/generate_docs_toctree.py', '--check'],
            requires=['docs'],
        ),
        _make_step(
            'Check ADR metadata',
            [sys.executable, 'scripts/checks/check_adr_metadata.py', *adr_targets]
            if adr_targets
            else [sys.executable, 'scripts/checks/check_adr_metadata.py'],
            requires=['docs_ssot_adr'],
        ),
        _make_step(
            'Check ADR code links',
            [sys.executable, 'scripts/checks/check_adr_code_links.py'],
            requires=['docs_ssot_adr', 'packages'],
        ),
        _make_step(
            'Check superseded ADR references',
            [sys.executable, 'scripts/checks/check_superseded_adr_refs.py', *ssot_targets]
            if ssot_targets
            else [sys.executable, 'scripts/checks/check_superseded_adr_refs.py'],
            requires=['docs_ssot_md'],
        ),
        _make_step(
            'Check markdown line breaks',
            [
                sys.executable,
                'scripts/checks/check_markdown_line_breaks.py',
                *markdown_targets_for_checks,
            ]
            if markdown_targets_for_checks
            else [sys.executable, 'scripts/checks/check_markdown_line_breaks.py'],
            requires=['markdown', 'lint_config'],
        ),
        _make_step(
            'Check compact metric lines',
            [
                sys.executable,
                'scripts/maintenance/normalize_markdown_compact_metrics.py',
                '--check',
                *markdown_targets_for_checks,
            ]
            if markdown_targets_for_checks
            else [
                sys.executable,
                'scripts/maintenance/normalize_markdown_compact_metrics.py',
                '--check',
            ],
            requires=['markdown'],
        ),
        _make_step(
            'Check markdown format (mdformat)',
            [
                sys.executable,
                '-m',
                'scripts.run.run_markdown_format',
                '--check',
                '--include-ssot',
                *markdown_targets_for_checks,
            ]
            if markdown_targets_for_checks
            else [
                sys.executable,
                '-m',
                'scripts.run.run_markdown_format',
                '--check',
                '--include-ssot',
            ],
            requires=['markdown', 'lint_config'],
        ),
        _make_step(
            'Check markdown format',
            [
                sys.executable,
                'scripts/checks/check_markdown_format.py',
                *markdown_targets_for_checks,
            ]
            if markdown_targets_for_checks
            else [sys.executable, 'scripts/checks/check_markdown_format.py'],
            requires=['markdown', 'lint_config'],
        ),
        _make_step(
            'Check markdown structure',
            [
                sys.executable,
                'scripts/checks/check_markdown_structure.py',
                *markdown_targets_for_checks,
            ]
            if markdown_targets_for_checks
            else [sys.executable, 'scripts/checks/check_markdown_structure.py'],
            requires=['markdown', 'lint_config'],
        ),
        _make_step(
            'Check markdown lint',
            [
                sys.executable,
                'scripts/checks/check_markdown_lint.py',
                *markdown_targets_for_checks,
            ]
            if markdown_targets_for_checks
            else [sys.executable, 'scripts/checks/check_markdown_lint.py'],
            requires=['markdown', 'lint_config'],
        ),
        _make_step(
            'Check Mermaid render',
            mermaid_command,
            requires=['docs', 'lint_config'],
        ),
        _make_step(
            'Run full doc checks',
            [sys.executable, 'scripts/run/run_doc_checks.py'],
            requires=['docs'],
            modes=[_POLICY_MODE_SCHEDULED],
        ),
        _make_step(
            'Check SSOT metadata',
            [sys.executable, 'scripts/checks/check_ssot_metadata.py', *ssot_targets]
            if ssot_targets
            else [sys.executable, 'scripts/checks/check_ssot_metadata.py'],
            requires=['docs_ssot_md'],
        ),
        _make_step(
            'Check pipeline specs',
            [sys.executable, 'scripts/checks/check_pipeline_specs.py'],
            requires=['packages', 'examples'],
        ),
        _make_step(
            'Check version history',
            [sys.executable, 'scripts/checks/check_version_history.py', *ssot_targets]
            if ssot_targets
            else [sys.executable, 'scripts/checks/check_version_history.py'],
            requires=['docs_ssot_md'],
        ),
        _make_step(
            'Check CJK in SSOT docs',
            [sys.executable, 'scripts/checks/check_no_cjk.py', *ssot_targets]
            if ssot_targets
            else [sys.executable, 'scripts/checks/check_no_cjk.py'],
            requires=['docs_ssot_md'],
        ),
        _make_step(
            'Check design doc counts',
            [sys.executable, 'scripts/sync/update_design_doc_counts.py', '--check'],
            requires=['docs_ssot_md'],
        ),
    ]
    if not doc_checks_enabled:
        doc_labels = {
            'Check doc naming',
            'Check doc placeholders',
            'Check Mermaid label length',
            'Check doc anchors',
            'Check doc registry',
            'Check docs toctree',
            'Check ADR metadata',
            'Check ADR code links',
            'Check superseded ADR references',
            'Check markdown line breaks',
            'Check compact metric lines',
            'Check markdown format (mdformat)',
            'Check markdown format',
            'Check markdown structure',
            'Check markdown lint',
            'Check Mermaid render',
            'Run full doc checks',
            'Check SSOT metadata',
            'Check version history',
            'Check CJK in SSOT docs',
            'Check design doc counts',
        }
        for step in steps:
            if step['label'] in doc_labels:
                step['disabled'] = True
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
    _append_pydoclint_step(
        steps,
        root=root,
        changed_only=changed_only,
        changed_files=changed_files,
    )
    _append_docstr_coverage_step(
        steps,
        root=root,
        changed_only=changed_only,
        changed_files=changed_files,
    )
    _append_mypy_step(
        steps,
        root=root,
        changed_files=changed_files,
        mypy_changed_only=mypy_changed_only,
    )
    _append_ty_step(
        steps,
        root=root,
        changed_files=changed_files,
        ty_changed_only=True,
    )
    if policy_mode == _POLICY_MODE_LOCAL and changed_only and changed_files is not None:
        _apply_local_overrides(steps)
    return steps


def _apply_local_overrides(steps: List[dict]) -> None:
    """Apply local overrides to step requirements."""
    overrides = {
        'Check IDE settings': ['idea', 'ide_config'],
        'Check config layout': ['config'],
    }
    for step in steps:
        requires = overrides.get(step.get('label'))
        if not requires:
            continue
        step['requires'] = requires


def _print_steps(
    steps: List[dict],
    *,
    changed_only: bool,
    flags: dict,
    changed_files: Optional[List[str]],
    policy_mode: str,
) -> None:
    """Return print steps."""
    emit_line(f'Policy gates (mode={policy_mode}):')
    if changed_only:
        if changed_files is None:
            emit_line('changed_only=true (diff unavailable, showing all gates)')
        else:
            emit_line('changed_only=true (changed_files={0})'.format(len(changed_files)))
    for step in steps:
        should_run = _should_run_step(
            step,
            changed_only=changed_only,
            flags=flags,
            changed_files=changed_files,
            policy_mode=policy_mode,
        )
        status = 'run' if should_run else 'skip'
        requires = step.get('requires') or []
        requires_label = ','.join(requires) if requires else '-'
        modes = step.get('modes') or []
        modes_label = ','.join(modes) if modes else '-'
        emit_line(
            '[{0}] {1} (requires: {2}, modes: {3})'.format(
                status, step['label'], requires_label, modes_label
            )
        )
        emit_line('  {0}'.format(' '.join(step['command'])))


def _list_steps_payload(
    steps: List[dict],
    *,
    changed_only: bool,
    flags: dict,
    changed_files: Optional[List[str]],
    policy_mode: str,
) -> dict:
    """Build list steps payload."""
    payload = {
        'policy_mode': policy_mode,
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
                'modes': list(step.get('modes') or []),
                'will_run': _should_run_step(
                    step,
                    changed_only=changed_only,
                    flags=flags,
                    changed_files=changed_files,
                    policy_mode=policy_mode,
                ),
            }
        )
    return payload


def _validate_list_mode(args: SimpleNamespace) -> None:
    """Validate list mode."""
    if args.list_json and not args.list_gates:
        raise typer.BadParameter('--json requires --list.')


def _normalize_policy_mode(raw: Optional[str]) -> Optional[str]:
    """Normalize the policy mode string."""
    if not raw:
        return None
    value = raw.strip().lower()
    if not value:
        return None
    if value in {'fast', 'changed', 'changed-only'}:
        return _POLICY_MODE_FAST
    if value in {'local', 'fast-local', 'fast_local'}:
        return _POLICY_MODE_LOCAL
    if value in {'full', 'all'}:
        return _POLICY_MODE_FULL
    if value in {'scheduled', 'schedule', 'periodic'}:
        return _POLICY_MODE_SCHEDULED
    raise typer.BadParameter(f'Invalid policy mode {raw!r}. Use fast, local, full, or scheduled.')


def _apply_policy_mode(args: SimpleNamespace) -> None:
    """Apply policy mode defaults based on args and env."""
    mode = _normalize_policy_mode(args.policy_mode)
    if mode is None:
        mode = _normalize_policy_mode(get_env(_POLICY_MODE_ENV, default=None))
    if mode is not None:
        args.policy_mode = mode
        if mode in {_POLICY_MODE_FAST, _POLICY_MODE_LOCAL}:
            args.fast = True
            args.changed_only = True
        else:
            args.fast = False
            args.changed_only = False
        return
    if args.fast or args.changed_only:
        args.policy_mode = _POLICY_MODE_FAST
    else:
        args.policy_mode = _POLICY_MODE_FULL


def _normalize_section_governance_stage(raw: Optional[str]) -> Optional[str]:
    """Normalize section governance stage value."""
    if not raw:
        return None
    value = raw.strip().lower()
    if not value:
        return None
    if value in {'warn', 'warning', 'warn-only', 'warning-only'}:
        return _SECTION_GOVERNANCE_STAGE_WARN
    if value in {'changed', 'changed-only', 'delta'}:
        return _SECTION_GOVERNANCE_STAGE_CHANGED
    if value in {'full', 'strict', 'blocking'}:
        return _SECTION_GOVERNANCE_STAGE_FULL
    message = 'Invalid section governance stage {0!r}. Use warn, changed, or full.'.format(raw)
    raise typer.BadParameter(message)


def _resolve_section_governance_stage(policy_mode: str) -> str:
    """Resolve section governance stage from env with mode-aware default."""
    stage = _normalize_section_governance_stage(
        get_env(_SECTION_GOVERNANCE_STAGE_ENV, default=None)
    )
    if stage is not None:
        return stage
    if policy_mode in {_POLICY_MODE_FAST, _POLICY_MODE_LOCAL}:
        return _SECTION_GOVERNANCE_STAGE_CHANGED
    return _SECTION_GOVERNANCE_STAGE_FULL


def _resolve_changed(root: Path, args: SimpleNamespace) -> tuple:
    """Resolve changed."""
    changed_files: Optional[List[str]] = None
    change_flags: dict = {}
    if args.changed_only or args.docs_changed_only or args.mypy_changed_only:
        changed_files = git_changed_files(root, args.base, args.head)
        if changed_files is not None:
            change_flags = _build_change_flags(changed_files)
            change_flags.update(_resolve_cli_change_flags(root, changed_files))
    return changed_files, change_flags


def _resolve_docs_scoped_files(
    root: Path, args: SimpleNamespace, changed_files: Optional[List[str]]
) -> Optional[List[str]]:
    """Resolve Markdown/doc scoped files."""
    if not args.docs_changed_only:
        return None
    if changed_files is not None:
        return changed_files
    base = resolve_diff_base(root, args.base)
    return git_changed_files(root, base, args.head)


def _handle_changed_only(
    args: SimpleNamespace,
    changed_files: Optional[List[str]],
    change_flags: dict,
    docs_scoped_files: Optional[List[str]],
    root: Path,
    steps: List[dict],
    evidence: EvidenceSession,
) -> tuple:
    """Return handle changed only."""
    if not args.changed_only:
        return changed_files, change_flags, docs_scoped_files, steps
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
        args.changed_only = False
        change_flags = {}
        steps = _policy_steps(
            args.changed_only,
            args.base,
            args.head,
            root,
            None,
            docs_scoped_files,
            args.docs_changed_only,
            args.mypy_changed_only,
            args.cli_changed_only,
            change_flags,
            args.policy_mode,
            args.mermaid_jobs,
            args.mermaid_cache,
            args.mermaid_config,
        )
        return None, change_flags, docs_scoped_files, steps
    evidence.emit(f'changed_files={len(changed_files)}')
    return changed_files, change_flags, docs_scoped_files, steps


def _emit_gate_list(
    steps: List[dict],
    *,
    changed_only: bool,
    change_flags: dict,
    changed_files: Optional[List[str]],
    list_json: bool,
    policy_mode: str,
) -> None:
    """Emit gate list."""
    if list_json:
        payload = _list_steps_payload(
            steps,
            changed_only=changed_only,
            flags=change_flags,
            changed_files=changed_files,
            policy_mode=policy_mode,
        )
        sys.stdout.write(json.dumps(payload, indent=2, sort_keys=True) + '\n')
        sys.stdout.flush()
    else:
        _print_steps(
            steps,
            changed_only=changed_only,
            flags=change_flags,
            changed_files=changed_files,
            policy_mode=policy_mode,
        )


def _step_env(label: str, env: dict, *, policy_mode: str) -> dict:
    """Return step env."""
    step_env = env
    if label == 'Check pipeline specs':
        step_env = dict(env)
        step_env.pop('PYTHONPATH', None)
    if policy_mode not in {_POLICY_MODE_FAST, _POLICY_MODE_LOCAL}:
        return step_env
    fast_env_overrides = {
        'Check CLI smoke': {
            'DI_EFFECT_CLI_SMOKE_VERSION': '0',
            'DI_EFFECT_CLI_SMOKE_CACHE': '1',
            'DI_EFFECT_CLI_SCRIPT_CACHE': '1',
        },
        'Check CLI config wiring': {
            'DI_EFFECT_CLI_CONFIG_CACHE': '1',
            'DI_EFFECT_CLI_SCRIPT_CACHE': '1',
        },
        'Check CLI framework': {
            'DI_EFFECT_CLI_FRAMEWORK_CACHE': '1',
        },
        'Check CLI completions': {
            'DI_EFFECT_CLI_COMPLETIONS_CACHE': '1',
            'DI_EFFECT_CLI_SCRIPT_CACHE': '1',
        },
        'Check CLI inventory': {
            'DI_EFFECT_CLI_INVENTORY_CACHE': '1',
            'DI_EFFECT_CLI_SCRIPT_CACHE': '1',
            'DI_EFFECT_CLI_DOCSTRING_CACHE': '1',
            'DI_EFFECT_CLI_INVENTORY_SKIP_FORMAT_IF_UNCHANGED': '1',
        },
        'Check CLI plugins': {
            'DI_EFFECT_CLI_PLUGINS_CACHE': '1',
        },
        'Check markdown lint': {
            'DI_EFFECT_MARKDOWN_LINT_CACHE': '1',
        },
        'Check markdown format': {
            'DI_EFFECT_MARKDOWN_FORMAT_CACHE': '1',
        },
        'Check markdown format (mdformat)': {
            'DI_EFFECT_MDFORMAT_CACHE': '1',
        },
        'Check markdown line breaks': {
            'DI_EFFECT_MARKDOWN_LINE_BREAKS_CACHE': '1',
        },
        'Check markdown structure': {
            'DI_EFFECT_MARKDOWN_STRUCTURE_CACHE': '1',
        },
        'Check module layout': {
            'DI_EFFECT_MODULE_LAYOUT_CACHE': '0',
        },
        'Check BOM markers and line endings': {
            'DI_EFFECT_BOM_CACHE': '1',
        },
        'Check non-canonical artifact paths': {
            'DI_EFFECT_ARTIFACT_PATHS_CACHE': '1',
        },
        'Check plugin manifest schema': {
            'DI_EFFECT_PLUGIN_MANIFEST_CACHE': '1',
        },
    }
    updates = fast_env_overrides.get(label)
    if not updates:
        return step_env
    if step_env is env:
        step_env = dict(env)
    for key, value in updates.items():
        step_env.setdefault(key, value)
    return step_env


def _run_steps(
    steps: List[dict],
    *,
    args: SimpleNamespace,
    env: dict,
    root: Path,
    evidence: EvidenceSession,
    change_flags: dict,
    changed_files: Optional[List[str]],
) -> tuple:
    """Run steps."""
    exit_code = 0
    ran_any = False
    timings: List[dict] = []
    execute = make_evidence_execute(evidence)
    for step in steps:
        label = step['label']
        if not _should_run_step(
            step,
            changed_only=args.changed_only,
            flags=change_flags,
            changed_files=changed_files,
            policy_mode=args.policy_mode,
        ):
            evidence.emit(f'Skipping {label} (no relevant changes).')
            continue
        ran_any = True
        step_env = _step_env(label, env, policy_mode=args.policy_mode)
        started = time.monotonic()
        exit_code = run_labeled_command(
            label,
            step['command'],
            cwd=root,
            env=step_env,
            emit=evidence.emit,
            execute=execute,
            emit_failure=False,
        )
        elapsed = time.monotonic() - started
        timings.append({'label': label, 'seconds': elapsed, 'exit_code': exit_code})
        if exit_code != 0:
            break
    return exit_code, ran_any, timings


def _emit_timing_summary(
    evidence: EvidenceSession,
    timings: List[dict],
    *,
    verbose: bool = False,
    top_n: int = 8,
) -> None:
    """Emit timing summary for executed steps."""
    if not timings:
        return
    total = sum(entry['seconds'] for entry in timings)
    evidence.emit('Policy timing total: {0:.2f}s across {1} step(s).'.format(total, len(timings)))
    ordered = sorted(timings, key=lambda entry: entry['seconds'], reverse=True)
    evidence.emit('Slowest policy steps:')
    for idx, entry in enumerate(ordered[:top_n], start=1):
        status = 'ok' if entry['exit_code'] == 0 else 'fail({0})'.format(entry['exit_code'])
        evidence.emit(
            '{0}. {1} - {2:.2f}s [{3}]'.format(idx, entry['label'], entry['seconds'], status)
        )
    if verbose and len(ordered) > top_n:
        evidence.emit('All policy step timings:')
        for idx, entry in enumerate(ordered, start=1):
            evidence.emit('{0}. {1} - {2:.2f}s'.format(idx, entry['label'], entry['seconds']))


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
