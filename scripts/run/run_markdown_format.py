"""Format Markdown files with mdformat."""

# ============================================================================
# Imports
# ============================================================================

import fnmatch
import subprocess
import sys
from pathlib import Path
from types import MappingProxyType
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


def _is_excluded(path: Path, root: Path, *, include_ssot: bool) -> bool:
    rel = path.relative_to(root).as_posix()
    if not include_ssot and rel.startswith('docs/ssot/'):
        return True
    return any(fnmatch.fnmatch(rel, pattern) for pattern in EXCLUDE_PATTERNS)


def _expand_paths(paths: List[Path], root: Path, *, include_ssot: bool) -> List[Path]:
    expanded: List[Path] = []
    seen: set[Path] = set()
    for path in paths:
        if path.is_dir():
            for md_path in path.rglob('*.md'):
                if _is_excluded(md_path, root, include_ssot=include_ssot):
                    continue
                if md_path not in seen:
                    seen.add(md_path)
                    expanded.append(md_path)
            continue
        if path.suffix.lower() != '.md':
            continue
        if _is_excluded(path, root, include_ssot=include_ssot):
            continue
        if path not in seen:
            seen.add(path)
            expanded.append(path)
    return expanded


def _override_thematic_break_renderer() -> None:
    """Force mdformat to render thematic breaks as '---'."""
    from mdformat import renderer

    def hr(_node, _context) -> str:
        return '---'

    renderer.DEFAULT_RENDERERS = MappingProxyType(
        {**renderer.DEFAULT_RENDERERS, 'hr': hr},
    )


def _resolve_extensions(opts: dict) -> List[str]:
    import mdformat.plugins

    if opts.get('extensions') is None:
        return list(mdformat.plugins.PARSER_EXTENSIONS)
    return list(opts['extensions'])


def _resolve_codeformatters(opts: dict) -> List[str]:
    import mdformat.plugins

    if opts.get('codeformatters') is None:
        return list(mdformat.plugins.CODEFORMATTERS)
    return list(opts['codeformatters'])


def _format_markdown_files(
    paths: List[Path],
    *,
    check: bool,
    evidence: EvidenceSession,
) -> List[Path]:
    """Format markdown files in place or report unformatted files."""
    from mdformat import _api as mdformat_api
    from mdformat._conf import DEFAULT_OPTS
    from mdformat._conf import InvalidConfError
    from mdformat._conf import read_toml_opts
    from mdformat._util import detect_newline_type

    _override_thematic_break_renderer()

    changed: List[Path] = []
    for path in paths:
        try:
            toml_opts, _ = read_toml_opts(path.parent)
        except InvalidConfError as exc:
            raise RuntimeError(str(exc)) from exc
        opts = {**DEFAULT_OPTS, **toml_opts}
        extensions = _resolve_extensions(opts)
        codeformatters = _resolve_codeformatters(opts)

        original_md = path.read_bytes().decode()
        formatted_md = mdformat_api.text(
            original_md,
            options=opts,
            extensions=extensions,
            codeformatters=codeformatters,
            _filename=str(path),
        )
        newline = detect_newline_type(original_md, opts['end_of_line'])
        formatted_md = formatted_md.replace('\n', newline)
        if formatted_md != original_md:
            changed.append(path)
            if not check:
                path.write_bytes(formatted_md.encode())

    if changed and check:
        for path in changed:
            evidence.emit(f'File "{path}" is not formatted.')

    return changed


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
    evidence = EvidenceSession.from_args(
        root=root,
        args=args,
        log_name='markdown-format.log',
        metadata={'tool': 'run_markdown_format'},
    )

    normalized_paths = [normalize_path(path, root) for path in args.paths] if args.paths else []
    if not normalized_paths:
        normalized_paths = _collect_staged_markdown(root, include_ssot=args.include_ssot)
    if normalized_paths:
        normalized_paths = _expand_paths(
            normalized_paths,
            root,
            include_ssot=args.include_ssot,
        )
    if not normalized_paths:
        evidence.emit('No markdown files to format.')
        evidence.record_latest(
            'markdown_format',
            extra={'status': 'success', 'exit_code': 0, 'files': []},
        )
        evidence.close(status='success', exit_code=0)
        return 0
    exit_code = 0
    try:
        if args.verbose_output:
            evidence.emit(f'paths={normalized_paths or [root]}')
            evidence.emit(f'check={args.check}')
            evidence.emit(f'include_ssot={args.include_ssot}')
        changed = _format_markdown_files(
            normalized_paths,
            check=args.check,
            evidence=evidence,
        )
        exit_code = 1 if args.check and changed else 0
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
