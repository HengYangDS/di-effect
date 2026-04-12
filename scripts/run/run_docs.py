"""Build documentation with Sphinx."""

# ============================================================================
# Imports
# ============================================================================

import os
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional

from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import ParameterSource
from di_effect_tooling.cli.config import prepare_cli_args
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.evidence.session import EVIDENCE_DIR_OPTION
from di_effect_tooling.evidence.session import EVIDENCE_TAG_OPTION
from di_effect_tooling.evidence.session import EvidenceSession
from di_effect_tooling.evidence.session import record_assumption
from di_effect_tooling.evidence.session import validate_evidence_options
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.docs_artifact_defaults import DOCS_HTML_DIR
from di_effect_tooling.repo.paths.formatting import normalize_path
from di_effect_tooling.repo.pythonpath import apply_pythonpath
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.workflow.evidence import make_evidence_execute
from di_effect_tooling.workflow.steps import run_labeled_steps_serial

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
PATH_LEN_MARGIN = 16
WINDOWS_PATH_MAX = 260

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Build di-effect docs (Sphinx).', add_completion=False)

# Helpers


_DEFAULTS = SimpleNamespace(
    builder='html',
    source_dir='docs',
    output_dir=DOCS_HTML_DIR,
    doctree_dir='var/tmp/docs/doctrees',
    copy_source=True,
    no_ssot_counts=False,
    verbose_output=False,
    evidence_dir=None,
    evidence_tag=None,
)


@app.command()
def run(  # noqa: PLR0913
    ctx: typer.Context,
    builder: str = typer.Option(
        _DEFAULTS.builder,
        '--builder',
        help='Sphinx builder (html, dirhtml, etc).',
    ),
    source_dir: str = typer.Option(
        _DEFAULTS.source_dir,
        '--source-dir',
        help='Docs source directory.',
    ),
    output_dir: str = typer.Option(
        _DEFAULTS.output_dir,
        '--output-dir',
        help='Docs output directory.',
    ),
    doctree_dir: str = typer.Option(
        _DEFAULTS.doctree_dir,
        '--doctree-dir',
        help='Sphinx doctree output directory.',
    ),
    copy_source: bool = typer.Option(
        _DEFAULTS.copy_source,
        '--copy-source/--no-copy-source',
        help='Copy source files into HTML output (_sources).',
    ),
    no_ssot_counts: bool = typer.Option(
        _DEFAULTS.no_ssot_counts,
        '--no-ssot-counts',
        help='Skip SSOT count refresh.',
    ),
    verbose_output: bool = typer.Option(
        _DEFAULTS.verbose_output,
        '--verbose-output',
        help='Emit verbose output.',
    ),
    evidence_dir: Optional[str] = EVIDENCE_DIR_OPTION,
    evidence_tag: Optional[str] = EVIDENCE_TAG_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the command."""
    args = prepare_cli_args(
        ctx,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
        applied_attr='applied_sources',
        builder=builder,
        source_dir=source_dir,
        output_dir=output_dir,
        doctree_dir=doctree_dir,
        copy_source=copy_source,
        copy_source_is_default=_param_is_default(ctx, 'copy_source'),
        no_ssot_counts=no_ssot_counts,
        verbose_output=verbose_output,
        evidence_dir=evidence_dir,
        evidence_tag=evidence_tag,
    )
    if 'copy_source' in args.applied_sources:
        args.copy_source_is_default = False
    return _run(args)


def _run(args) -> int:  # noqa: ANN001
    """Execute the documentation build command."""
    validate_evidence_options(args.evidence_dir, args.evidence_tag)
    root = repo_root()
    source_dir = normalize_path(Path(args.source_dir), root)
    output_dir = normalize_path(Path(args.output_dir), root)
    doctree_dir = normalize_path(Path(args.doctree_dir), root)
    copy_source_override = False
    copy_source_max = None
    copy_source_estimate = None
    if args.copy_source and args.copy_source_is_default:
        copy_source_max = _path_max(output_dir)
        if copy_source_max is not None:
            copy_source_estimate = _estimate_sources_path_len(
                source_dir, output_dir, copy_source_max
            )
            if copy_source_estimate is not None and copy_source_estimate >= copy_source_max:
                args.copy_source = False
                copy_source_override = True
    env = apply_pythonpath()
    evidence = EvidenceSession.from_args(
        root=root,
        args=args,
        log_name='run-docs.log',
        metadata={'tool': 'run_docs'},
    )
    output_dir.mkdir(parents=True, exist_ok=True)
    doctree_dir.mkdir(parents=True, exist_ok=True)
    if args.source_dir == 'docs' and args.output_dir == DOCS_HTML_DIR and evidence.evidence_dir:
        record_assumption(
            evidence.evidence_dir,
            context='docs builder paths not overridden',
            decision='use default docs source and output paths',
            alternatives=['--source-dir', '--output-dir'],
            reason='standard docs layout and artifact location',
        )
    if copy_source_override and evidence.evidence_dir:
        reason = 'estimated _sources path length exceeds platform limit'
        if copy_source_estimate is not None and copy_source_max is not None:
            reason = 'estimated _sources path length {0} exceeds limit {1}'.format(
                copy_source_estimate, copy_source_max
            )
        record_assumption(
            evidence.evidence_dir,
            context='Sphinx html_copy_source disabled by path-length guard',
            decision='disable HTML source copying when _sources paths exceed platform limits',
            alternatives=['--copy-source', '--output-dir <short>'],
            reason=reason,
        )

    exit_code = 0
    try:
        if args.verbose_output:
            evidence.emit(f'source_dir={source_dir}')
            evidence.emit(f'output_dir={output_dir}')
            evidence.emit(f'doctree_dir={doctree_dir}')
            evidence.emit(f'copy_source={args.copy_source}')

        steps = []
        if not args.no_ssot_counts:
            steps.append(
                {
                    'label': 'Updating SSOT counts',
                    'command': [sys.executable, 'scripts/sync/update_design_doc_counts.py'],
                }
            )
        steps.append(
            {
                'label': 'Building docs',
                'command': _sphinx_command(
                    sys.executable,
                    '-m',
                    'sphinx',
                    '-b',
                    args.builder,
                    '-d',
                    str(doctree_dir),
                    str(source_dir),
                    str(output_dir),
                    copy_source=args.copy_source,
                ),
            }
        )
        execute = make_evidence_execute(evidence)
        exit_code = run_labeled_steps_serial(
            steps,
            cwd=root,
            env=env,
            emit=evidence.emit,
            execute=execute,
        )
    finally:
        status = 'success' if exit_code == 0 else 'failed'
        evidence.record_latest(
            'docs',
            extra={
                'status': status,
                'exit_code': exit_code,
                'builder': args.builder,
                'source_dir': str(source_dir),
                'output_dir': str(output_dir),
                'doctree_dir': str(doctree_dir),
                'copy_source': args.copy_source,
            },
        )
        evidence.close(status=status, exit_code=exit_code)
    return exit_code


# ============================================================================
# Helpers
# ============================================================================


def _param_is_default(ctx: typer.Context, param: str) -> bool:
    """Param is default."""
    if ctx is None or ParameterSource is None:
        return True
    get_source = getattr(ctx, 'get_parameter_source', None)
    if get_source is None:
        return True
    source = get_source(param)
    if source is None:
        return True
    return source == ParameterSource.DEFAULT


def _path_max(path: Path) -> Optional[int]:
    """Path max."""
    if sys.platform.startswith('win'):
        return WINDOWS_PATH_MAX
    get_pathconf = getattr(os, 'pathconf', None)
    if get_pathconf is None:
        return None
    target = path
    while not target.exists():
        parent = target.parent
        if parent == target:
            break
        target = parent
    try:
        return get_pathconf(str(target), 'PC_PATH_MAX')
    except (OSError, ValueError):
        return None


def _estimate_sources_path_len(
    source_dir: Path, output_dir: Path, path_max: Optional[int]
) -> Optional[int]:
    """Estimate sources path len."""
    if not source_dir.exists():
        return None
    base_dir = output_dir / '_sources'
    max_len = len(str(base_dir)) + PATH_LEN_MARGIN
    try:
        for path in source_dir.rglob('*'):
            if not path.is_file():
                continue
            rel_path = path.relative_to(source_dir)
            candidate_len = len(str(base_dir / rel_path)) + PATH_LEN_MARGIN
            max_len = max(max_len, candidate_len)
            if path_max is not None and max_len >= path_max:
                return max_len
    except OSError:
        return None
    return max_len


def _sphinx_command(*base_args: str, copy_source: bool) -> List[str]:
    """Sphinx command."""
    command = list(base_args)
    if not copy_source:
        command.extend(['-D', 'html_copy_source=0'])
    return command


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
