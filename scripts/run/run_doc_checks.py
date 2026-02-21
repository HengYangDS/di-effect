"""Run documentation checks (repo-wide Markdown + SSOT + Sphinx linkcheck)."""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional

from scripts._shared._bootstrap import configure_pycache_prefix
from scripts._shared._config import CONFIG_OPTION
from scripts._shared._config import CONFIG_SECTION_OPTION
from scripts._shared._config import LOG_JSON_OPTION
from scripts._shared._config import apply_cli_options
from scripts._shared._evidence import EvidenceSession
from scripts._shared._evidence import validate_evidence_options
from scripts._shared._script_utils import apply_pythonpath
from scripts._shared._script_utils import repo_root
from scripts._shared._typer import run_app
from scripts._shared._typer import typer

app = typer.Typer(help='Run repository documentation checks.', add_completion=False)

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))
configure_pycache_prefix(SCRIPT_ROOT)


_DEFAULTS = SimpleNamespace(
    markdown_root='.',
    skip_ssot=False,
    skip_docs_linkcheck=False,
    docs_linkcheck_output='var/artifacts/docs/linkcheck',
    verbose_output=False,
    evidence_dir=None,
    evidence_tag=None,
)

# ============================================================================
# Helpers
# ============================================================================


def run_command(command: List[str], env: dict, cwd: Path, evidence: EvidenceSession) -> int:
    return evidence.run_command(command, env=env, cwd=cwd)


def _make_step(label: str, command: List[str]) -> dict:
    """Build a check step."""
    return {'label': label, 'command': command}


def _build_steps(args: SimpleNamespace) -> List[dict]:
    """Build doc check steps."""
    steps = [
        _make_step(
            'Check markdown line breaks',
            [sys.executable, '-m', 'scripts.checks.check_markdown_line_breaks'],
        ),
        _make_step(
            'Check markdown EOF',
            [sys.executable, 'scripts/maintenance/normalize_markdown_eof.py', '--check'],
        ),
        _make_step(
            'Check markdown format',
            [sys.executable, '-m', 'scripts.checks.check_markdown_format'],
        ),
        _make_step(
            'Check markdown structure',
            [sys.executable, '-m', 'scripts.checks.check_markdown_structure'],
        ),
        _make_step(
            'Check markdown links',
            [
                sys.executable,
                'scripts/lint/check_doc_links.py',
                '--root',
                args.markdown_root,
            ],
        ),
    ]

    if not args.skip_ssot:
        steps.extend(
            [
                _make_step(
                    'Check SSOT doc format',
                    [sys.executable, 'scripts/checks/check_doc_format.py'],
                ),
                _make_step(
                    'Check SSOT metadata',
                    [sys.executable, '-m', 'scripts.checks.check_ssot_metadata'],
                ),
                _make_step(
                    'Check SSOT naming',
                    [
                        sys.executable,
                        '-m',
                        'scripts.checks.check_doc_naming',
                        '--root',
                        'docs/ssot',
                    ],
                ),
                _make_step(
                    'Check SSOT registry',
                    [sys.executable, '-m', 'scripts.checks.check_doc_registry'],
                ),
                _make_step(
                    'Check SSOT size',
                    [sys.executable, 'scripts/checks/check_doc_size.py'],
                ),
                _make_step(
                    'Check SSOT anchors',
                    [
                        sys.executable,
                        '-m',
                        'scripts.checks.check_doc_anchors',
                        '--root',
                        'docs/ssot',
                    ],
                ),
                _make_step(
                    'Check CJK in SSOT docs',
                    [sys.executable, '-m', 'scripts.checks.check_no_cjk'],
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


@app.command()
def run(  # noqa: PLR0913
    ctx: typer.Context,
    markdown_root: str = typer.Option(
        _DEFAULTS.markdown_root,
        '--markdown-root',
        help='Root directory for markdown link checks.',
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
        skip_ssot=skip_ssot,
        skip_docs_linkcheck=skip_docs_linkcheck,
        docs_linkcheck_output=docs_linkcheck_output,
        verbose_output=verbose_output,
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
    env = apply_pythonpath()
    evidence = EvidenceSession.from_args(
        root=root,
        args=args,
        log_name='doc-checks.log',
        metadata={'tool': 'run_doc_checks'},
    )

    steps = _build_steps(args)

    if args.verbose_output:
        evidence.emit(f'markdown_root={args.markdown_root}')
        evidence.emit(f'skip_ssot={args.skip_ssot}')
        evidence.emit(f'skip_docs_linkcheck={args.skip_docs_linkcheck}')
        evidence.emit(f'docs_linkcheck_output={args.docs_linkcheck_output}')
    exit_code = 0
    try:
        for step in steps:
            evidence.emit(f'{step["label"]}...')
            exit_code = run_command(step['command'], env, root, evidence)
            if exit_code != 0:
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


def main() -> int:
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
