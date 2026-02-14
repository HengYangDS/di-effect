"""Build documentation with Sphinx."""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional

SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))

from scripts._shared._bootstrap import configure_pycache_prefix  # noqa: E402

configure_pycache_prefix(SCRIPT_ROOT)

from scripts._shared._config import CONFIG_OPTION  # noqa: E402
from scripts._shared._config import CONFIG_SECTION_OPTION  # noqa: E402
from scripts._shared._config import LOG_JSON_OPTION  # noqa: E402
from scripts._shared._config import apply_cli_options  # noqa: E402
from scripts._shared._evidence import EVIDENCE_DIR_OPTION  # noqa: E402
from scripts._shared._evidence import EVIDENCE_TAG_OPTION  # noqa: E402
from scripts._shared._evidence import EvidenceSession  # noqa: E402
from scripts._shared._evidence import record_assumption  # noqa: E402
from scripts._shared._evidence import validate_evidence_options  # noqa: E402
from scripts._shared._script_utils import apply_pythonpath  # noqa: E402
from scripts._shared._script_utils import normalize_path  # noqa: E402
from scripts._shared._script_utils import repo_root  # noqa: E402
from scripts._shared._typer import run_app  # noqa: E402
from scripts._shared._typer import typer  # noqa: E402

app = typer.Typer(help='Build di-effect docs (Sphinx).', add_completion=False)


def run_command(command: List[str], env: dict, cwd: Path, evidence: EvidenceSession) -> int:
    return evidence.run_command(command, env=env, cwd=cwd)


@app.command()
def run(  # noqa: PLR0913
    ctx: typer.Context,
    builder: str = typer.Option('html', '--builder', help='Sphinx builder (default: html).'),
    source_dir: str = typer.Option('docs', '--source-dir', help='Docs source directory.'),
    output_dir: str = typer.Option(
        'var/artifacts/docs/html', '--output-dir', help='Output directory.'
    ),
    no_ssot_counts: bool = typer.Option(False, '--no-ssot-counts', help='Skip SSOT counts update.'),
    verbose_output: bool = typer.Option(False, '--verbose-output', help='Print resolved paths.'),
    evidence_dir: Optional[str] = EVIDENCE_DIR_OPTION,
    evidence_tag: Optional[str] = EVIDENCE_TAG_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    args = SimpleNamespace(
        builder=builder,
        source_dir=source_dir,
        output_dir=output_dir,
        no_ssot_counts=no_ssot_counts,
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
        log_name='run-docs.log',
        metadata={'tool': 'run_docs'},
    )

    source_dir = normalize_path(Path(args.source_dir), root)
    output_dir = normalize_path(Path(args.output_dir), root)
    output_dir.mkdir(parents=True, exist_ok=True)
    if (
        args.source_dir == 'docs'
        and args.output_dir == 'var/artifacts/docs/html'
        and evidence.evidence_dir
    ):
        record_assumption(
            evidence.evidence_dir,
            context='docs builder paths not overridden',
            decision='use default docs source and output paths',
            alternatives=['--source-dir', '--output-dir'],
            reason='standard docs layout and artifact location',
        )

    exit_code = 0
    try:
        if args.verbose_output:
            evidence.emit(f'source_dir={source_dir}')
            evidence.emit(f'output_dir={output_dir}')

        if not args.no_ssot_counts:
            evidence.emit('Updating SSOT counts...')
            exit_code = run_command(
                [sys.executable, 'scripts/sync/update_design_doc_counts.py'],
                env,
                root,
                evidence,
            )
        if exit_code == 0:
            evidence.emit('Building docs...')
            exit_code = run_command(
                [
                    sys.executable,
                    '-m',
                    'sphinx',
                    '-b',
                    args.builder,
                    str(source_dir),
                    str(output_dir),
                ],
                env,
                root,
                evidence,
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
            },
        )
        evidence.close(status=status, exit_code=exit_code)
    return exit_code


def main() -> int:
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
