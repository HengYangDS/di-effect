"""Documentation-check control runtime.

Responsibility: execute the full docs-check flow after CLI parsing resolves arguments.
Usage: import ``run_doc_checks`` from script wrappers and focused package tests.
Boundary: executes subprocess steps and evidence lifecycle, but does not define a CLI surface.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_core.typing.dynamic import DynamicValue
from di_effect_stdlib.io.paths import normalize_path
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.docs.runtime.paths import partition_docs
from di_effect_tooling.docs.runtime.paths import rel_paths
from di_effect_tooling.docs.runtime.paths import resolve_doc_paths
from di_effect_tooling.evidence.location import validate_evidence_options
from di_effect_tooling.evidence.session import EvidenceSession
from di_effect_tooling.evidence.session import finalize_evidence_run
from di_effect_tooling.repo.runtime.paths.pythonpath import apply_pythonpath
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.workflow.execution.primitives.evidence import make_evidence_execute
from di_effect_tooling.workflow.execution.primitives.steps import run_labeled_steps_serial

from ._catalog import Step
from .governance import build_docs_structure_boundary_steps
from .planning import DocCheckPlanRequest
from .planning import build_doc_check_steps

# ============================================================================
# Public API
# ============================================================================


def run_doc_checks(args: DynamicValue, *, root: Path | None = None) -> int:
    """Execute repository documentation checks."""
    validate_evidence_options(args.evidence_dir, args.evidence_tag)
    base_root = root or repo_root()
    if args.paths:
        md_paths = resolve_doc_paths(base_root, paths=args.paths, repo_root=base_root)
        if not md_paths:
            emit_line('No markdown files to check.')
            return 0
        args._markdown_paths = md_paths
    args.markdown_root = str(normalize_path(Path(args.markdown_root), base_root))
    args.docs_linkcheck_output = str(normalize_path(Path(args.docs_linkcheck_output), base_root))
    env = apply_pythonpath(root=base_root)
    evidence = EvidenceSession.from_args(
        root=base_root,
        args=args,
        log_name='doc-checks.log',
        metadata={'tool': 'docs.check.run'},
    )
    exit_code = 0
    try:
        steps = _build_steps(args, root=base_root)
        execute = make_evidence_execute(evidence)
        exit_code = run_labeled_steps_serial(
            steps,
            cwd=base_root,
            env=env,
            emit=evidence.emit,
            execute=execute,
        )
        if exit_code == 0:
            evidence.emit('Doc checks completed successfully.')
        return exit_code
    finally:
        finalize_evidence_run(
            evidence,
            'doc_checks',
            exit_code=exit_code,
        )


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_markdown_targets(
    args: DynamicValue,
    root: Path,
) -> tuple[list[Path] | None, list[Path] | None, list[Path] | None]:
    if not args.paths:
        return None, None, None
    md_paths = getattr(args, '_markdown_paths', None)
    if md_paths is None:
        md_paths = resolve_doc_paths(root, paths=args.paths, repo_root=root)
    if not md_paths:
        return [], [], []
    docs_paths, ssot_paths = partition_docs(root, md_paths)
    return md_paths, docs_paths, ssot_paths


def _build_steps(args: DynamicValue, *, root: Path) -> list[Step]:
    md_paths, docs_paths, ssot_paths = _resolve_markdown_targets(args, root)
    rel_all = rel_paths(root, md_paths) if md_paths is not None else []
    rel_docs = rel_paths(root, docs_paths) if docs_paths is not None else []
    rel_ssot = rel_paths(root, ssot_paths) if ssot_paths is not None else []
    steps = build_docs_structure_boundary_steps()
    steps.extend(
        build_doc_check_steps(
            DocCheckPlanRequest(
                rel_all=rel_all,
                rel_docs=rel_docs,
                rel_ssot=rel_ssot,
                doc_jobs=args.doc_jobs,
                mermaid_jobs=args.mermaid_jobs,
                mermaid_cache=args.mermaid_cache,
                mermaid_config=args.mermaid_config,
                markdown_root=args.markdown_root,
                docs_linkcheck_output=args.docs_linkcheck_output,
                include_ssot=not args.skip_ssot,
                include_linkcheck=not args.skip_docs_linkcheck,
                path_limited=md_paths is not None,
                ssot_mode='full',
            )
        )
    )
    return steps
