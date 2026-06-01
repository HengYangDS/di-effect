"""Artifact-path defaults CLI.

Responsibility: enforce shared artifact-path defaults for migrated autonomy code.
Usage: invoke via `di-effect repo check artifacts defaults`.
Boundary: target scanning and report emission only; artifact policy constants stay package-owned.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Sequence
from pathlib import Path
from typing import Annotated

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.reporting.checks.result.issues import emit_issue_check_outcome
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts_app_main
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import prepare_cyclopts_callback_args
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.entrypoints.delegation import extract_delegated_main_module
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

_AUTONOMY_IMPORT_TOKEN = 'di_effect_tooling.repo.autonomy.artifacts'  # noqa: S105
_AUTONOMY_TARGETS: Sequence[str] = (
    'packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/acceptance/problem_triggered/control.py',
    'packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/runtime/single_agent/__main__.py',
    'packages/di-effect-tooling/src/di_effect_tooling/repo/chronicle/resolution.py',
    'packages/di-effect-tooling/src/di_effect_tooling/repo/temporal_runtime/__main__.py',
    'packages/di-effect-tooling/src/di_effect_tooling/repo/temporal_runtime/governance_cycle/__main__.py',
    'packages/di-effect-tooling/src/di_effect_tooling/repo/temporal_runtime/schedules/__main__.py',
    'packages/di-effect-tooling/src/di_effect_tooling/repo/temporal_runtime/worker/__main__.py',
)
_TARGET_POLICIES: dict[str, dict[str, Sequence[str]]] = {
    **{
        rel: {
            'required_imports': (_AUTONOMY_IMPORT_TOKEN,),
            'forbidden_literals': ('var/artifacts/autonomy/',),
        }
        for rel in _AUTONOMY_TARGETS
    },
}
PUBLIC_COMMAND = build_command_plane_tool_text('repo.check.artifacts.defaults')
_EXPLICIT_OPTIONS: dict[str, tuple[str, ...]] = {}

# ============================================================================
# CLI
# ============================================================================

app = cyclopts.App(
    name=PUBLIC_COMMAND,
    help='Enforce shared artifact-path defaults for migrated autonomy and opportunity code.',
    help_formatter='plain',
    version_flags=[],
)


@app.default
def run(
    *,
    config_path: Annotated[
        str | None,
        cyclopts.Parameter(
            name='--config',
            help='Config file path (prefer TOML; JSON only for tool-native machine mappings).',
            show_default=False,
        ),
    ] = None,
    config_section: Annotated[
        str | None,
        cyclopts.Parameter(
            name='--config-section',
            help='Config section path (TOML tables; JSON key path only for compatibility).',
            show_default=False,
        ),
    ] = None,
    log_json: Annotated[
        bool,
        cyclopts.Parameter(
            name='--log-json',
            negative=False,
            help='Emit JSON logs.',
            show_default=False,
        ),
    ] = False,
) -> int:
    """Enforce shared artifact-path defaults."""
    args = prepare_cyclopts_callback_args(
        locals(),
        explicit_options=_EXPLICIT_OPTIONS,
    )
    return _run_artifact_path_defaults_check(args)


# ============================================================================
# Private Helpers
# ============================================================================


def _run_artifact_path_defaults_check(_args: object) -> int:
    return _run_artifact_path_defaults()


def _module_source_path(root: Path, module_name: str) -> Path | None:
    module_rel = Path(*module_name.split('.'))
    candidates = [
        root / module_rel.with_suffix('.py'),
        root / module_rel / '__init__.py',
    ]
    packages_root = root / 'packages'
    if packages_root.is_dir():
        for src_root in sorted(packages_root.glob('*/src')):
            candidates.extend(
                (
                    src_root / module_rel.with_suffix('.py'),
                    src_root / module_rel / '__init__.py',
                )
            )
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    return None


def _target_scan_paths(root: Path, path: Path) -> list[Path]:
    if path.is_dir():
        return _package_source_paths(path)
    text = read_text(path, encoding='utf-8')
    found = {path.as_posix(): path}
    delegated_module = extract_delegated_main_module(text, filename=path.as_posix())
    if delegated_module is None:
        _add_sibling_policy_sources(found, path)
        return [found[key] for key in sorted(found)]
    delegated_path = _module_source_path(root, delegated_module)
    if delegated_path is None:
        return [found[key] for key in sorted(found)]
    if delegated_path.name in {'__main__.py', 'cli.py', 'main.py'}:
        for package_path in _package_source_paths(delegated_path.parent):
            found.setdefault(package_path.as_posix(), package_path)
        return [found[key] for key in sorted(found)]
    found.setdefault(delegated_path.as_posix(), delegated_path)
    _add_sibling_policy_sources(found, delegated_path)
    return [found[key] for key in sorted(found)]


def _add_sibling_policy_sources(found: dict[str, Path], path: Path) -> None:
    for sibling_name in (
        'defaults.py',
        'contract.py',
        'control.py',
        '_config.py',
        'config.py',
        '_artifacts.py',
    ):
        sibling_path = path.parent / sibling_name
        if sibling_path.is_file():
            found.setdefault(sibling_path.as_posix(), sibling_path)
    parent_contract_path = path.parent.parent / 'contract.py'
    if parent_contract_path.is_file():
        found.setdefault(parent_contract_path.as_posix(), parent_contract_path)


def _package_source_paths(path: Path) -> list[Path]:
    found: dict[str, Path] = {}
    for source_path in sorted(path.rglob('*.py')):
        if '__pycache__' in source_path.parts:
            continue
        found.setdefault(source_path.as_posix(), source_path)
    return [found[key] for key in sorted(found)]


def _target_scan_text(root: Path, path: Path) -> str:
    parts = []
    for source_path in _target_scan_paths(root, path):
        parts.append(read_text(source_path, encoding='utf-8'))
    return '\n'.join(parts)


def _check_targets(root: Path) -> list[str]:
    issues: list[str] = []
    for rel, policy in sorted(_TARGET_POLICIES.items()):
        path = root / rel
        if not path.exists():
            issues.append(f'missing_file:{rel}')
            continue
        text = _target_scan_text(root, path)
        for token in policy.get('required_imports', ()):
            if token not in text:
                issues.append(f'missing_required_import:{token}:{rel}')
        for token in policy.get('forbidden_literals', ()):
            if token in text:
                issues.append(f'forbidden_artifact_literal:{token}:{rel}')
    return issues


def _run_artifact_path_defaults() -> int:
    root = repo_root()
    issues = _check_targets(root)
    return emit_issue_check_outcome('Artifact path defaults', issues=issues)


# ============================================================================
# Main
# ============================================================================

main = cyclopts_app_main(app)
