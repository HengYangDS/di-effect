"""Format Markdown files with mdformat."""

# ============================================================================
# Imports
# ============================================================================

import subprocess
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
from scripts._shared._evidence import EVIDENCE_DIR_OPTION
from scripts._shared._evidence import EVIDENCE_TAG_OPTION
from scripts._shared._evidence import EvidenceSession
from scripts._shared._evidence import validate_evidence_options
from scripts._shared._script_utils import apply_pythonpath
from scripts._shared._script_utils import normalize_path
from scripts._shared._script_utils import repo_root
from scripts._shared._typer import run_app
from scripts._shared._typer import typer

app = typer.Typer(help='Format Markdown files with mdformat.', add_completion=False)

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))
configure_pycache_prefix(SCRIPT_ROOT)

_DEFAULTS = SimpleNamespace(
    check=False,
    include_ssot=False,
    verbose_output=False,
    evidence_dir=None,
    evidence_tag=None,
)

PATHS_ARGUMENT = typer.Argument(
    None,
    help='Files or directories to format (defaults to repo root).',
)

EXCLUDE_PATTERNS = (
    '.git/**',
    '.venv/**',
    'venv/**',
    'var/**',
    'node_modules/**',
    'dist/**',
    'build/**',
    '.tox/**',
)

# ============================================================================
# Helpers
# ============================================================================


def _collect_staged_markdown(root: Path, *, include_ssot: bool) -> List[Path]:
    """Collect staged markdown files."""
    result = subprocess.run(
        ['git', 'diff', '--name-only', '--cached', '--diff-filter=ACMR'],
        cwd=str(root),
        check=False,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or 'Failed to collect staged files.')
    files: List[Path] = []
    for line in result.stdout.splitlines():
        rel = line.strip()
        if not rel or not rel.lower().endswith('.md'):
            continue
        if not include_ssot and rel.replace('\\', '/').startswith('docs/ssot/'):
            continue
        files.append(root / rel)
    return files


def _build_command(args: SimpleNamespace, root: Path, paths: List[Path]) -> List[str]:
    """Build mdformat command."""
    command = [sys.executable, '-m', 'mdformat']
    if args.check:
        command.append('--check')
    for pattern in EXCLUDE_PATTERNS:
        command.extend(['--exclude', pattern])
    if not args.include_ssot:
        command.extend(['--exclude', 'docs/ssot/**'])
    if not paths:
        paths = _collect_staged_markdown(root, include_ssot=args.include_ssot)
    command.extend(str(path) for path in paths)
    return command


# ============================================================================
# Main
# ============================================================================


@app.command()
def run(  # noqa: PLR0913
    ctx: typer.Context,
    check: bool = typer.Option(
        _DEFAULTS.check,
        '--check',
        help='Check formatting without applying changes.',
    ),
    include_ssot: bool = typer.Option(
        _DEFAULTS.include_ssot,
        '--include-ssot',
        help='Include docs/ssot Markdown files in formatting.',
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
    paths: List[Path] = PATHS_ARGUMENT,
) -> int:
    args = SimpleNamespace(
        check=check,
        include_ssot=include_ssot,
        verbose_output=verbose_output,
        evidence_dir=evidence_dir,
        evidence_tag=evidence_tag,
        paths=paths,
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
        log_name='markdown-format.log',
        metadata={'tool': 'run_markdown_format'},
    )

    normalized_paths = [normalize_path(path, root) for path in args.paths] if args.paths else []
    if not normalized_paths:
        normalized_paths = _collect_staged_markdown(root, include_ssot=args.include_ssot)
    if not normalized_paths:
        evidence.emit('No markdown files to format.')
        evidence.record_latest(
            'markdown_format',
            extra={'status': 'success', 'exit_code': 0, 'files': []},
        )
        evidence.close(status='success', exit_code=0)
        return 0
    command = _build_command(args, root, normalized_paths)

    exit_code = 0
    try:
        if args.verbose_output:
            evidence.emit(f'paths={normalized_paths or [root]}')
            evidence.emit(f'check={args.check}')
            evidence.emit(f'include_ssot={args.include_ssot}')
        exit_code = evidence.run_command(command, env=env, cwd=root)
        if exit_code == 0:
            evidence.emit('Markdown formatting completed successfully.')
        return exit_code
    finally:
        status = 'success' if exit_code == 0 else 'failed'
        evidence.record_latest(
            'markdown_format',
            extra={'status': status, 'exit_code': exit_code},
        )
        evidence.close(status=status, exit_code=exit_code)


def main() -> int:
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
