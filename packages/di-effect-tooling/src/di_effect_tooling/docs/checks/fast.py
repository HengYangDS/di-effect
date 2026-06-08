"""Fast documentation-check runtime.

Responsibility: execute changed-scope docs checks after CLI parsing resolves arguments.
Usage: import ``run_fast_doc_checks`` from script wrappers and focused package tests.
Boundary: reads git diff state and executes subprocess steps, but does not define a CLI surface.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from collections.abc import Sequence
from pathlib import Path

from di_effect_core.typing.dynamic import DynamicValue
from di_effect_stdlib.config.env import get_env_bool
from di_effect_stdlib.io.path_scan import DEFAULT_SKIP_PARTS
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.docs.runtime.paths import is_translation_backup
from di_effect_tooling.docs.runtime.paths import partition_docs
from di_effect_tooling.docs.runtime.paths import rel_paths
from di_effect_tooling.docs.runtime.paths import resolve_doc_paths
from di_effect_tooling.git.commands.changes import git_changed_files
from di_effect_tooling.process.commands.argv import build_module_command
from di_effect_tooling.repo.paths.strings import normalize_repo_path
from di_effect_tooling.repo.runtime.commands.checks.docs.commands import (
    build_docs_automation_command,
)
from di_effect_tooling.repo.runtime.paths.pythonpath import apply_pythonpath
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.workflow.execution.primitives.steps import run_labeled_command
from di_effect_tooling.workflow.execution.primitives.steps import run_labeled_steps_partitioned

from .governance import build_docs_structure_boundary_steps
from .planning import DocCheckPlanRequest
from .planning import build_doc_check_steps

# ============================================================================
# Types and Constants
# ============================================================================

_PRIMARY_DOC_CHECK_LABEL_PREFIXES = (
    'Check docs structure boundaries',
    'Check doc filename casing',
    'Check markdown line breaks',
    'Check markdown EOF',
)
_DOC_REGISTRY_SYNC_LABEL = 'Check doc registry sync'
_DOC_REGISTRY_SYNC_MODULE = 'di_effect_tooling.docs.docos.registry.cli.sync'
_DOC_RELATION_INTEGRITY_LABEL = 'Check DocOS relation integrity'
_DOC_RELATION_INTEGRITY_MODULE = 'di_effect_tooling.docs.checks.commands.governance'
_DOCOS_ARTIFACTS_LABEL = 'Check DocOS artifacts'
_DOCOS_ARTIFACTS_MODULE = 'di_effect_tooling.docs.artifacts.control'

# ============================================================================
# Public API
# ============================================================================


def run_fast_doc_checks(args: DynamicValue, *, root: Path | None = None) -> int:
    """Execute fast documentation checks for changed markdown scope."""
    base_root = root or repo_root()
    md_paths = _resolve_markdown_paths(args, base_root)
    changed_markdown_rel_paths = _resolve_changed_markdown_rel_paths(args, base_root, md_paths)
    if md_paths is None or changed_markdown_rel_paths is None:
        emit_line('Unable to resolve git diff; run di-effect docs check run for full scan.')
        return 1
    env = apply_pythonpath(root=base_root)
    structure_exit = _run_docs_structure_boundary_check(base_root, env=env)
    if structure_exit != 0:
        return structure_exit
    requires_registry_sync = _requires_doc_registry_sync_check(changed_markdown_rel_paths)
    if requires_registry_sync:
        metadata_exit = _run_changed_docs_metadata_checks(
            base_root,
            env=env,
            changed_markdown_rel_paths=changed_markdown_rel_paths,
        )
        if metadata_exit != 0:
            return metadata_exit

    if not md_paths:
        emit_line('No markdown files to check.')
        emit_line('Fast doc checks completed successfully.')
        return 0

    rel_md_paths = rel_paths(base_root, md_paths)
    if args.auto_optimize:
        optimize_exit = run_labeled_command(
            'Docs opportunity scan',
            _build_auto_optimize_command(rel_md_paths),
            cwd=base_root,
            env=env,
        )
        if optimize_exit != 0:
            return optimize_exit

    docs_paths, ssot_paths = partition_docs(base_root, md_paths)
    steps = build_doc_check_steps(
        DocCheckPlanRequest(
            rel_all=rel_md_paths,
            rel_docs=rel_paths(base_root, docs_paths) if docs_paths else [],
            rel_ssot=rel_paths(base_root, ssot_paths) if ssot_paths else [],
            doc_jobs=args.doc_jobs,
            mermaid_jobs=args.mermaid_jobs,
            mermaid_cache=args.mermaid_cache,
            mermaid_config=args.mermaid_config,
            markdown_root=None,
            docs_linkcheck_output=None,
            include_ssot=True,
            include_linkcheck=False,
            path_limited=True,
            ssot_mode='fast',
        )
    )
    exit_code = run_labeled_steps_partitioned(
        steps,
        cwd=base_root,
        env=env,
        primary_count=_resolve_primary_step_count(steps),
        max_workers=_resolve_step_workers(args.jobs),
    )
    if exit_code != 0:
        return exit_code

    emit_line('Fast doc checks completed successfully.')
    return 0


# ============================================================================
# Private Helpers
# ============================================================================


def _is_excluded(path: Path) -> bool:
    return any(part.lower() in DEFAULT_SKIP_PARTS for part in path.parts)


def _collect_changed_markdown(
    root: Path,
    *,
    base: str | None,
    head: str | None,
) -> list[Path] | None:
    changed = git_changed_files(root, base, head)
    if changed is None:
        return None
    files = []
    seen = set()
    for rel in changed:
        if not rel.lower().endswith('.md'):
            continue
        path = (root / rel).resolve()
        if not path.is_file() or _is_excluded(path):
            continue
        if path in seen:
            continue
        seen.add(path)
        files.append(path)
    return sorted(files)


def _collect_changed_markdown_rel_paths(
    root: Path,
    *,
    base: str | None,
    head: str | None,
) -> list[str] | None:
    changed = git_changed_files(root, base, head)
    if changed is None:
        return None
    files = []
    seen = set()
    for rel in changed:
        normalized = normalize_repo_path(rel)
        if not normalized.lower().endswith('.md'):
            continue
        rel_path = Path(normalized)
        if _is_excluded(rel_path) or is_translation_backup(rel_path):
            continue
        if normalized in seen:
            continue
        seen.add(normalized)
        files.append(normalized)
    return sorted(files)


def _resolve_markdown_paths(args: DynamicValue, root: Path) -> list[Path] | None:
    raw_paths = [Path(item) for item in (args.paths or [])]
    if raw_paths:
        return sorted(resolve_doc_paths(root, paths=raw_paths, repo_root=root))
    return _collect_changed_markdown(root, base=args.base, head=args.head)


def _resolve_changed_markdown_rel_paths(
    args: DynamicValue,
    root: Path,
    md_paths: Sequence[Path] | None,
) -> list[str] | None:
    raw_paths = [Path(item) for item in (args.paths or [])]
    if raw_paths:
        return rel_paths(root, md_paths or [])
    return _collect_changed_markdown_rel_paths(root, base=args.base, head=args.head)


def _requires_doc_registry_sync_check(changed_markdown_rel_paths: Sequence[str]) -> bool:
    for rel_path in changed_markdown_rel_paths:
        normalized = normalize_repo_path(rel_path)
        if normalized.startswith('docs/'):
            return True
    return False


def _resolve_step_workers(requested: int | None) -> int | None:
    if requested is not None:
        return requested
    if get_env_bool('DI_EFFECT_IN_DOCKER_GATE', default=False):
        return 1
    return None


def _run_doc_registry_sync_check(
    root: Path,
    *,
    env: Mapping[str, str],
    changed_markdown_rel_paths: Sequence[str],
) -> int:
    return run_labeled_command(
        _DOC_REGISTRY_SYNC_LABEL,
        _build_doc_registry_sync_command(changed_markdown_rel_paths),
        cwd=root,
        env=env,
    )


def _run_changed_docs_metadata_checks(
    root: Path,
    *,
    env: Mapping[str, str],
    changed_markdown_rel_paths: Sequence[str],
) -> int:
    sync_exit = _run_doc_registry_sync_check(
        root,
        env=env,
        changed_markdown_rel_paths=changed_markdown_rel_paths,
    )
    if sync_exit != 0:
        return sync_exit
    relation_exit = _run_doc_relation_integrity_check(root, env=env)
    if relation_exit != 0:
        return relation_exit
    return _run_docos_artifacts_check(root, env=env)


def _run_docs_structure_boundary_check(
    root: Path,
    *,
    env: Mapping[str, str],
) -> int:
    step = build_docs_structure_boundary_steps()[0]
    return run_labeled_command(
        step['label'],
        step['command'],
        cwd=root,
        env=env,
    )


def _build_doc_registry_sync_command(changed_markdown_rel_paths: Sequence[str]) -> list[str]:
    command = build_module_command(_DOC_REGISTRY_SYNC_MODULE, '--check')
    for path in changed_markdown_rel_paths:
        normalized = normalize_repo_path(path)
        if normalized.startswith('docs/'):
            command.append(normalized)
    return command


def _run_doc_relation_integrity_check(
    root: Path,
    *,
    env: Mapping[str, str],
) -> int:
    return run_labeled_command(
        _DOC_RELATION_INTEGRITY_LABEL,
        _build_doc_relation_integrity_command(),
        cwd=root,
        env=env,
    )


def _build_doc_relation_integrity_command() -> list[str]:
    return build_module_command(_DOC_RELATION_INTEGRITY_MODULE, 'relation-integrity')


def _run_docos_artifacts_check(
    root: Path,
    *,
    env: Mapping[str, str],
) -> int:
    return run_labeled_command(
        _DOCOS_ARTIFACTS_LABEL,
        build_module_command(_DOCOS_ARTIFACTS_MODULE, '--check'),
        cwd=root,
        env=env,
    )


def _build_auto_optimize_command(rel_paths_input: list[str]) -> list[str]:
    command = build_docs_automation_command(
        apply=False,
        checks=False,
        fail_on_unfixed=True,
    )
    command.extend(rel_paths_input)
    return command


def _resolve_primary_step_count(steps: Sequence[Mapping[str, object]]) -> int:
    count = 0
    for step in steps:
        label = str(step.get('label') or '')
        if label.startswith(_PRIMARY_DOC_CHECK_LABEL_PREFIXES):
            count += 1
            continue
        if count > 0:
            return count
    return count or min(2, len(steps))
