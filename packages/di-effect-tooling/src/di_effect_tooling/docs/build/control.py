"""Docs build control runtime.

Responsibility: resolve build paths, apply copy-source guards, execute build steps, and record evidence.
Usage: import from CLI wrappers and focused package tests.
Boundary: repository-local docs-build orchestration only; no CLI parsing.
"""

# ============================================================================
# Imports
# ============================================================================

import shutil
from pathlib import Path

from di_effect_core.typing.dynamic import DynamicValue
from di_effect_stdlib.io.paths import normalize_path
from di_effect_tooling.cli.runtime.entrypoint import CLIError
from di_effect_tooling.evidence.assumptions import record_assumption
from di_effect_tooling.evidence.location import validate_evidence_options
from di_effect_tooling.evidence.session import EvidenceSession
from di_effect_tooling.evidence.session import finalize_evidence_run
from di_effect_tooling.repo.artifact_defaults import DOCS_ARTIFACTS
from di_effect_tooling.repo.runtime.paths.pythonpath import apply_pythonpath
from di_effect_tooling.workflow.execution.primitives.evidence import make_evidence_execute
from di_effect_tooling.workflow.execution.primitives.steps import run_labeled_steps_serial

from .guard import resolve_copy_source
from .planning import build_docs_build_steps

# ============================================================================
# Public API
# ============================================================================


def run_docs_build(args: DynamicValue, *, root: Path) -> int:
    """Execute the documentation build command for one prepared argument object."""
    validate_evidence_options(args.evidence_dir, args.evidence_tag)
    source_dir = normalize_path(Path(args.source_dir), root)
    output_dir = normalize_path(Path(args.output_dir), root)
    doctree_dir = normalize_path(Path(args.doctree_dir), root)
    _validate_docs_runtime_paths(
        root=root,
        source_dir=source_dir,
        output_dir=output_dir,
        doctree_dir=doctree_dir,
    )
    (
        args.copy_source,
        copy_source_override,
        copy_source_max,
        copy_source_estimate,
    ) = resolve_copy_source(
        args.copy_source,
        args.copy_source_is_default,
        source_dir=source_dir,
        output_dir=output_dir,
    )
    env = apply_pythonpath()
    evidence = EvidenceSession.from_args(
        root=root,
        args=args,
        log_name='run-docs.log',
        metadata={'tool': 'docs.build'},
    )
    _record_default_path_assumption(args, evidence)
    _record_copy_source_assumption(
        evidence,
        copy_source_override=copy_source_override,
        copy_source_estimate=copy_source_estimate,
        copy_source_max=copy_source_max,
    )

    exit_code = 1
    try:
        _prepare_docs_runtime_dirs(output_dir=output_dir, doctree_dir=doctree_dir)
        _emit_verbose_settings(
            args=args,
            evidence=evidence,
            source_dir=source_dir,
            output_dir=output_dir,
            doctree_dir=doctree_dir,
            copy_source=args.copy_source,
        )
        execute = make_evidence_execute(evidence)
        exit_code = run_labeled_steps_serial(
            build_docs_build_steps(
                builder=args.builder,
                source_dir=source_dir,
                output_dir=output_dir,
                doctree_dir=doctree_dir,
                copy_source=args.copy_source,
                include_ssot_counts=not bool(args.no_ssot_counts),
            ),
            cwd=root,
            env=env,
            emit=evidence.emit,
            execute=execute,
        )
    finally:
        finalize_evidence_run(
            evidence,
            'docs',
            exit_code=exit_code,
            extra={
                'builder': args.builder,
                'source_dir': str(source_dir),
                'output_dir': str(output_dir),
                'doctree_dir': str(doctree_dir),
                'copy_source': args.copy_source,
            },
        )
    return exit_code


# ============================================================================
# Private Helpers
# ============================================================================


def _record_default_path_assumption(args: DynamicValue, evidence: EvidenceSession) -> None:
    if not evidence.evidence_dir:
        return
    if args.source_dir != 'docs' or args.output_dir != DOCS_ARTIFACTS.html_dir:
        return
    record_assumption(
        evidence.evidence_dir,
        context='docs builder paths not overridden',
        decision='use default docs source and output paths',
        alternatives=['--source-dir', '--output-dir'],
        reason='standard docs layout and artifact location',
    )


def _validate_docs_runtime_paths(
    *,
    root: Path,
    source_dir: Path,
    output_dir: Path,
    doctree_dir: Path,
) -> None:
    _validate_runtime_path(
        root=root,
        source_dir=source_dir,
        target=output_dir,
        owner_root=root / DOCS_ARTIFACTS.root,
        label='docs output',
        option='--output-dir',
        expected=DOCS_ARTIFACTS.html_dir,
    )
    _validate_runtime_path(
        root=root,
        source_dir=source_dir,
        target=doctree_dir,
        owner_root=root / 'var' / 'tmp' / 'docs',
        label='docs doctree',
        option='--doctree-dir',
        expected='var/tmp/docs/doctrees',
    )


def _validate_runtime_path(
    *,
    root: Path,
    source_dir: Path,
    target: Path,
    owner_root: Path,
    label: str,
    option: str,
    expected: str,
) -> None:
    if _same_or_descendant(target, source_dir):
        raise CLIError(
            f'{label} path must not be inside the docs source tree: {_format_path(target, root)}',
            hint=f'use `{option} {expected}`',
            exit_code=2,
        )
    if not _strict_descendant(target, owner_root):
        raise CLIError(
            f'{label} path must stay under {_format_path(owner_root, root)}: '
            f'{_format_path(target, root)}',
            hint=f'use `{option} {expected}`',
            exit_code=2,
        )


def _prepare_docs_runtime_dirs(*, output_dir: Path, doctree_dir: Path) -> None:
    _clean_directory(output_dir)
    _clean_directory(doctree_dir)


def _clean_directory(path: Path) -> None:
    if path.is_symlink() or path.is_file():
        path.unlink()
    elif path.is_dir():
        shutil.rmtree(path)
    path.mkdir(parents=True, exist_ok=True)


def _same_or_descendant(path: Path, parent: Path) -> bool:
    resolved = path.resolve()
    resolved_parent = parent.resolve()
    try:
        resolved.relative_to(resolved_parent)
    except ValueError:
        return False
    return True


def _strict_descendant(path: Path, parent: Path) -> bool:
    resolved = path.resolve()
    resolved_parent = parent.resolve()
    try:
        resolved.relative_to(resolved_parent)
    except ValueError:
        return False
    return resolved != resolved_parent


def _format_path(path: Path, root: Path) -> str:
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return str(path)


def _record_copy_source_assumption(
    evidence: EvidenceSession,
    *,
    copy_source_override: bool,
    copy_source_estimate: int | None,
    copy_source_max: int | None,
) -> None:
    if not copy_source_override or not evidence.evidence_dir:
        return

    reason = 'estimated _sources path length exceeds platform limit'
    if copy_source_estimate is not None and copy_source_max is not None:
        reason = (
            f'estimated _sources path length {copy_source_estimate} exceeds limit {copy_source_max}'
        )
    record_assumption(
        evidence.evidence_dir,
        context='Sphinx html_copy_source disabled by path-length guard',
        decision='disable HTML source copying when _sources paths exceed platform limits',
        alternatives=['--copy-source', '--output-dir <short>'],
        reason=reason,
    )


def _emit_verbose_settings(
    args: DynamicValue,
    evidence: EvidenceSession,
    *,
    source_dir: Path,
    output_dir: Path,
    doctree_dir: Path,
    copy_source: bool,
) -> None:
    if not getattr(args, 'verbose_output', False):
        return
    evidence.emit(f'source_dir={source_dir}')
    evidence.emit(f'output_dir={output_dir}')
    evidence.emit(f'doctree_dir={doctree_dir}')
    evidence.emit(f'copy_source={copy_source}')
