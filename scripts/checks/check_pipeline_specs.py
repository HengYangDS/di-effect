"""Validate example pipeline specs under strict policy rules."""

# ============================================================================
# Imports
# ============================================================================

import sys
import tempfile
from contextlib import suppress
from importlib import import_module
from pathlib import Path
from typing import TYPE_CHECKING
from typing import Callable
from typing import Iterable
from typing import Tuple

if TYPE_CHECKING:
    from di_effect_data.pipeline.spec.core import PipelineSpec

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = Path(__file__).resolve().parents[2]

# ============================================================================
# Helpers
# ============================================================================


def _resolve_builder(module_name: str, callable_name: str) -> Callable[..., 'PipelineSpec']:
    """Resolve a spec builder from module and callable names.

    Args:
        module_name (str): Module path to import.
        callable_name (str): Callable name to resolve in the module.

    Returns:
        Callable[..., PipelineSpec]: Spec builder callable.

    Raises:
        AttributeError: When the resolved target is missing or not callable.
    """
    module = import_module(module_name)
    target = getattr(module, callable_name, None)
    if callable(target):
        return target
    raise AttributeError(f'Invalid spec builder target: {module_name}:{callable_name}')


def _load_policy_module():
    """Load pipeline-spec policy module lazily after bootstrap."""
    return import_module('di_effect_tooling.repo.pipeline_specs_policy')


def _collect_specs(base_dir: Path) -> Tuple[Tuple[str, 'PipelineSpec'], ...]:
    """Collect configured example pipeline specs."""
    policy = _load_policy_module()
    db_path = base_dir / 'orders.db'
    csv_path = base_dir / 'orders.csv'
    collected = []
    for label, module_name, callable_name, mode in policy.PIPELINE_SPECS_BUILDERS:
        factory = _resolve_builder(module_name, callable_name)
        if mode == 'base_dir':
            collected.append((label, factory(base_dir)))
            continue
        if mode == 'base_dir_db_csv':
            collected.append((label, factory(base_dir, db_path, csv_path)))
            continue
        if mode == 'no_args':
            collected.append((label, factory()))
            continue
        raise ValueError(f'Unsupported pipeline spec builder mode: {mode}')
    return tuple(collected)


def _format_issue(label: str, issue) -> str:
    """Format issue."""
    key = f' key={issue.key}' if issue.key else ''
    return f'{label}: [{issue.level}] {issue.message}{key}'


def _validate_specs(specs: Iterable[Tuple[str, 'PipelineSpec']]) -> Tuple[bool, Tuple[str, ...]]:
    """Validate specs under configured strictness/profile."""
    policy = _load_policy_module()
    from di_effect_data.metadata_registry.constants import LEVEL_ERROR
    from di_effect_data.metadata_registry.defaults import DEFAULT_METADATA_REGISTRY

    errors = []
    for label, spec in specs:
        issues = spec.validate(
            registry=DEFAULT_METADATA_REGISTRY,
            strict=policy.PIPELINE_SPECS_VALIDATION_STRICT,
            profile=policy.PIPELINE_SPECS_VALIDATION_PROFILE,
        )
        for issue in issues:
            if issue.key in policy.PIPELINE_SPECS_IGNORED_ISSUE_KEYS:
                continue
            if issue.level == LEVEL_ERROR:
                errors.append(_format_issue(label, issue))
    return (len(errors) == 0), tuple(errors)


def _bootstrap() -> Path:
    """Bootstrap."""
    root_value = str(SCRIPT_ROOT)
    if root_value not in sys.path:
        sys.path.insert(0, root_value)
    with suppress(Exception):
        import sitecustomize  # noqa: F401
    packages_dir = SCRIPT_ROOT / 'packages'
    if packages_dir.is_dir():
        for entry in sorted(packages_dir.iterdir()):
            src = entry / 'src'
            if not src.is_dir():
                continue
            src_value = str(src)
            if src_value not in sys.path:
                sys.path.insert(0, src_value)
    from di_effect_tooling.repo.bootstrap import configure_pycache_prefix

    configure_pycache_prefix(SCRIPT_ROOT)
    return SCRIPT_ROOT


def _run() -> int:
    """Execute the pipeline-spec validation check."""
    script_root = _bootstrap()
    from di_effect_tooling.cli.check_reporting import emit_check_error
    from di_effect_tooling.cli.check_reporting import emit_check_failure_report
    from di_effect_tooling.cli.check_reporting import emit_check_success
    from di_effect_tooling.repo.pythonpath import apply_sys_path

    apply_sys_path(script_root)
    try:
        with tempfile.TemporaryDirectory() as tmpdir:
            specs = _collect_specs(Path(tmpdir))
        ok, errors = _validate_specs(specs)
    except (AttributeError, ImportError, OSError, ValueError) as exc:
        emit_check_error('Pipeline specs', reason=str(exc))
        return 2
    if ok:
        emit_check_success(
            'Pipeline specs',
            detail='validated under strict profile ({0} spec(s))'.format(len(specs)),
        )
        return 0
    emit_check_failure_report(
        'Pipeline specs',
        rows=[
            ('Profile', 'strict'),
            ('Specs', len(specs)),
        ],
        issues=list(errors),
        hint='update example pipeline specs or policy exceptions to satisfy strict validation',
    )
    return 1


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return _run()


if __name__ == '__main__':
    raise SystemExit(main())
