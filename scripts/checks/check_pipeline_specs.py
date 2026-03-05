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

from di_effect_tooling.repo.pipeline_specs_policy import PIPELINE_SPECS_BUILDERS
from di_effect_tooling.repo.pipeline_specs_policy import PIPELINE_SPECS_IGNORED_ISSUE_KEYS
from di_effect_tooling.repo.pipeline_specs_policy import PIPELINE_SPECS_VALIDATION_PROFILE
from di_effect_tooling.repo.pipeline_specs_policy import PIPELINE_SPECS_VALIDATION_STRICT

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


def _collect_specs(base_dir: Path) -> Tuple[Tuple[str, 'PipelineSpec'], ...]:
    """Collect configured example pipeline specs."""
    db_path = base_dir / 'orders.db'
    csv_path = base_dir / 'orders.csv'
    collected = []
    for label, module_name, callable_name, mode in PIPELINE_SPECS_BUILDERS:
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
    from di_effect_data.metadata_registry.constants import LEVEL_ERROR
    from di_effect_data.metadata_registry.defaults import DEFAULT_METADATA_REGISTRY

    errors = []
    for label, spec in specs:
        issues = spec.validate(
            registry=DEFAULT_METADATA_REGISTRY,
            strict=PIPELINE_SPECS_VALIDATION_STRICT,
            profile=PIPELINE_SPECS_VALIDATION_PROFILE,
        )
        for issue in issues:
            if issue.key in PIPELINE_SPECS_IGNORED_ISSUE_KEYS:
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


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    script_root = _bootstrap()
    from di_effect_tooling.cli.output import emit_line
    from di_effect_tooling.repo.pythonpath import apply_sys_path

    apply_sys_path(script_root)
    with tempfile.TemporaryDirectory() as tmpdir:
        specs = _collect_specs(Path(tmpdir))
    ok, errors = _validate_specs(specs)
    if ok:
        emit_line('OK: pipeline specs validated under strict profile.')
        return 0
    emit_line('ERROR: pipeline spec validation failed:', file=sys.stderr)
    for item in errors:
        emit_line(f' - {item}', file=sys.stderr)
    return 1


if __name__ == '__main__':
    raise SystemExit(main())
