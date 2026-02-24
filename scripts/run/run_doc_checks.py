"""Run documentation checks (repo-wide Markdown + SSOT + Sphinx linkcheck)."""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional

from di_effect_cli.output import emit_line
from di_effect_cli.runtime import run_app
from di_effect_cli.runtime import typer
from di_effect_stdlib.text.paths import iter_text_paths
from scripts._shared._bootstrap import bootstrap_script
from scripts._shared._config import CONFIG_OPTION
from scripts._shared._config import CONFIG_SECTION_OPTION
from scripts._shared._config import LOG_JSON_OPTION
from scripts._shared._config import apply_cli_options
from scripts._shared._evidence import EvidenceSession
from scripts._shared._evidence import validate_evidence_options
from scripts._shared._script_utils import apply_pythonpath
from scripts._shared._script_utils import normalize_path
from scripts._shared._script_utils import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))


_DEFAULTS = SimpleNamespace(
    markdown_root='.',
    skip_ssot=False,
    skip_docs_linkcheck=False,
    docs_linkcheck_output='var/artifacts/docs/linkcheck',
    verbose_output=False,
    mermaid_jobs=None,
    mermaid_cache=None,
    mermaid_config=None,
    doc_jobs=None,
    evidence_dir=None,
    evidence_tag=None,
)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Run repository documentation checks.', add_completion=False)

PATHS_ARGUMENT = typer.Argument(
    None,
    help='Files or directories to scan (defaults to repo markdown scan).',
)


@app.command()
def run(  # noqa: PLR0913
    ctx: typer.Context,
    markdown_root: str = typer.Option(
        _DEFAULTS.markdown_root,
        '--markdown-root',
        help='Root directory for markdown link checks.',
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
    doc_jobs: Optional[int] = typer.Option(
        _DEFAULTS.doc_jobs,
        '--doc-jobs',
        help='Override doc check parallelism where supported.',
    ),
    skip_ssot: bool = typer.Option(
        _DEFAULTS.skip_ssot,
        '--skip-ssot',
        help='Skip SSOT-specific checks.',
    ),
    skip_docs_linkcheck: bool = typer.Option(
        _DEFAULTS.skip_docs_linkcheck,
        '--skip-docs-linkcheck',
        help='Skip Sphinx linkcheck step.',
    ),
    docs_linkcheck_output: str = typer.Option(
        _DEFAULTS.docs_linkcheck_output,
        '--docs-linkcheck-output',
        help='Output directory for Sphinx linkcheck.',
    ),
    verbose_output: bool = typer.Option(
        _DEFAULTS.verbose_output,
        '--verbose-output',
        help='Emit verbose output.',
    ),
    paths: List[Path] = PATHS_ARGUMENT,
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
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    args = SimpleNamespace(
        markdown_root=markdown_root,
        mermaid_jobs=mermaid_jobs,
        mermaid_cache=mermaid_cache,
        mermaid_config=mermaid_config,
        doc_jobs=doc_jobs,
        skip_ssot=skip_ssot,
        skip_docs_linkcheck=skip_docs_linkcheck,
        docs_linkcheck_output=docs_linkcheck_output,
        verbose_output=verbose_output,
        paths=paths,
        evidence_dir=evidence_dir,
        evidence_tag=evidence_tag,
    )
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    validate_evidence_options(args.evidence_dir, args.evidence_tag)
    root = repo_root()
    if args.paths:
        md_paths = iter_text_paths(root, args.paths, suffixes=('.md',))
        if not md_paths:
            emit_line('No markdown files to check.')
            return 0
        args._markdown_paths = md_paths
    args.markdown_root = str(normalize_path(Path(args.markdown_root), root))
    args.docs_linkcheck_output = str(normalize_path(Path(args.docs_linkcheck_output), root))
    env = apply_pythonpath()
    evidence = EvidenceSession.from_args(
        root=root,
        args=args,
        log_name='doc-checks.log',
        metadata={'tool': 'run_doc_checks'},
    )
    exit_code = 0
    try:
        steps = _build_steps(args)
        for step in steps:
            evidence.emit(f'{step["label"]}...')
            exit_code = _run_command(step['command'], env=env, cwd=root, evidence=evidence)
            if exit_code != 0:
                evidence.emit(f'Failed: {step["label"]}')
                break
        if exit_code == 0:
            evidence.emit('Doc checks completed successfully.')
        return exit_code
    finally:
        status = 'success' if exit_code == 0 else 'failed'
        evidence.record_latest(
            'doc_checks',
            extra={'status': status, 'exit_code': exit_code},
        )
        evidence.close(status=status, exit_code=exit_code)


# ============================================================================
# Helpers
# ============================================================================


def _run_command(command: List[str], env: dict, cwd: Path, evidence: EvidenceSession) -> int:
    return evidence.run_command(command, env=env, cwd=cwd)


def _make_step(label: str, command: List[str]) -> dict:
    """Build a check step."""
    return {'label': label, 'command': command}


def _rel_paths(root: Path, paths: List[Path]) -> List[str]:
    return [path.relative_to(root).as_posix() for path in paths]


def _partition_docs(root: Path, paths: List[Path]) -> tuple:
    docs_root = root / 'docs'
    docs: List[Path] = []
    ssot: List[Path] = []
    for path in paths:
        try:
            rel = path.relative_to(docs_root)
        except ValueError:
            continue
        docs.append(path)
        if rel.parts and rel.parts[0] == 'ssot':
            ssot.append(path)
    return docs, ssot


def _resolve_markdown_targets(args: SimpleNamespace, root: Path) -> tuple:
    if not args.paths:
        return None, None, None
    md_paths = getattr(args, '_markdown_paths', None)
    if md_paths is None:
        md_paths = iter_text_paths(root, args.paths, suffixes=('.md',))
    if not md_paths:
        return [], [], []
    docs_paths, ssot_paths = _partition_docs(root, md_paths)
    return md_paths, docs_paths, ssot_paths


def _build_doc_links_command(args: SimpleNamespace, rel_docs: List[str]) -> List[str]:
    command = [sys.executable, 'scripts/lint/check_doc_links.py']
    if args.doc_jobs is not None:
        command.extend(['--jobs', str(args.doc_jobs)])
    if rel_docs:
        command.extend(rel_docs)
        return command
    command.extend(['--root', args.markdown_root])
    return command


def _build_steps(args: SimpleNamespace) -> List[dict]:
    """Build doc check steps."""
    root = repo_root()
    md_paths, docs_paths, ssot_paths = _resolve_markdown_targets(args, root)
    rel_all = _rel_paths(root, md_paths) if md_paths is not None else []
    rel_docs = _rel_paths(root, docs_paths) if docs_paths is not None else []
    rel_ssot = _rel_paths(root, ssot_paths) if ssot_paths is not None else []
    doc_jobs_args = ['--jobs', str(args.doc_jobs)] if args.doc_jobs is not None else []
    path_limited = md_paths is not None
    mermaid_command = [
        sys.executable,
        '-m',
        'scripts.checks.check_mermaid_render',
        '--root',
        'docs',
    ]
    if args.mermaid_jobs is not None:
        mermaid_command.extend(['--jobs', str(args.mermaid_jobs)])
    if args.mermaid_cache is not None:
        mermaid_command.append('--cache' if args.mermaid_cache else '--no-cache')
    if args.mermaid_config is not None:
        mermaid_command.extend(['--mermaid-config', args.mermaid_config])
    if rel_docs:
        mermaid_command.extend(rel_docs)
    steps = [
        _make_step(
            'Check markdown line breaks',
            [
                sys.executable,
                '-m',
                'scripts.checks.check_markdown_line_breaks',
                *rel_all,
            ]
            if rel_all
            else [sys.executable, '-m', 'scripts.checks.check_markdown_line_breaks'],
        ),
        _make_step(
            'Check markdown EOF',
            [
                sys.executable,
                'scripts/maintenance/normalize_markdown_eof.py',
                '--check',
                *rel_all,
            ]
            if rel_all
            else [sys.executable, 'scripts/maintenance/normalize_markdown_eof.py', '--check'],
        ),
        _make_step(
            'Check markdown format (mdformat)',
            [
                sys.executable,
                '-m',
                'scripts.run.run_markdown_format',
                '--check',
                '--include-ssot',
                *rel_all,
            ]
            if rel_all
            else [
                sys.executable,
                '-m',
                'scripts.run.run_markdown_format',
                '--check',
                '--include-ssot',
            ],
        ),
        _make_step(
            'Check markdown format',
            [
                sys.executable,
                '-m',
                'scripts.checks.check_markdown_format',
                *rel_all,
            ]
            if rel_all
            else [sys.executable, '-m', 'scripts.checks.check_markdown_format'],
        ),
        _make_step(
            'Check markdown structure',
            [
                sys.executable,
                '-m',
                'scripts.checks.check_markdown_structure',
                *rel_all,
            ]
            if rel_all
            else [sys.executable, '-m', 'scripts.checks.check_markdown_structure'],
        ),
        _make_step(
            'Check doc module commands',
            [
                sys.executable,
                '-m',
                'scripts.checks.check_doc_modules',
                *rel_all,
            ]
            if rel_all
            else [sys.executable, '-m', 'scripts.checks.check_doc_modules'],
        ),
        _make_step(
            'Check markdown lint',
            [
                sys.executable,
                '-m',
                'scripts.checks.check_markdown_lint',
                *rel_all,
            ]
            if rel_all
            else [sys.executable, '-m', 'scripts.checks.check_markdown_lint'],
        ),
    ]

    if not path_limited or rel_docs:
        steps.append(
            _make_step(
                'Check Mermaid render',
                mermaid_command,
            )
        )
        steps.append(
            _make_step(
                'Check markdown links',
                _build_doc_links_command(args, rel_docs),
            )
        )

    if not args.skip_ssot and (not path_limited or rel_ssot):
        steps.extend(
            [
                _make_step(
                    'Check SSOT doc format',
                    [
                        sys.executable,
                        'scripts/checks/check_doc_format.py',
                        *doc_jobs_args,
                        *rel_ssot,
                    ]
                    if rel_ssot
                    else [
                        sys.executable,
                        'scripts/checks/check_doc_format.py',
                        *doc_jobs_args,
                    ],
                ),
                _make_step(
                    'Check SSOT metadata',
                    [
                        sys.executable,
                        '-m',
                        'scripts.checks.check_ssot_metadata',
                        *rel_ssot,
                    ]
                    if rel_ssot
                    else [sys.executable, '-m', 'scripts.checks.check_ssot_metadata'],
                ),
                _make_step(
                    'Check SSOT naming',
                    [
                        sys.executable,
                        '-m',
                        'scripts.checks.check_doc_naming',
                        '--root',
                        'docs/ssot',
                        *rel_ssot,
                    ],
                ),
                _make_step(
                    'Check SSOT registry',
                    [
                        sys.executable,
                        '-m',
                        'scripts.checks.check_doc_registry',
                        *rel_ssot,
                    ]
                    if rel_ssot
                    else [sys.executable, '-m', 'scripts.checks.check_doc_registry'],
                ),
                _make_step(
                    'Check SSOT size',
                    [
                        sys.executable,
                        'scripts/checks/check_doc_size.py',
                        *doc_jobs_args,
                        *rel_ssot,
                    ]
                    if rel_ssot
                    else [
                        sys.executable,
                        'scripts/checks/check_doc_size.py',
                        *doc_jobs_args,
                    ],
                ),
                _make_step(
                    'Check SSOT anchors',
                    [
                        sys.executable,
                        '-m',
                        'scripts.checks.check_doc_anchors',
                        '--root',
                        'docs/ssot',
                        *rel_ssot,
                    ],
                ),
                _make_step(
                    'Check CJK in SSOT docs',
                    [
                        sys.executable,
                        '-m',
                        'scripts.checks.check_no_cjk',
                        *rel_ssot,
                    ]
                    if rel_ssot
                    else [sys.executable, '-m', 'scripts.checks.check_no_cjk'],
                ),
            ]
        )

    if not args.skip_docs_linkcheck:
        steps.append(
            _make_step(
                'Sphinx linkcheck',
                [
                    sys.executable,
                    '-m',
                    'scripts.run.run_docs',
                    '--builder',
                    'linkcheck',
                    '--output-dir',
                    args.docs_linkcheck_output,
                    '--no-ssot-counts',
                ],
            )
        )

    return steps


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
