"""Generate a complete docs toctree for linkcheck inputs."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional

from di_effect_stdlib.io.path_scan import DEFAULT_SKIP_PARTS
from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.docs.paths import resolve_doc_paths
from di_effect_tooling.repo.bootstrap import bootstrap_script

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
ROOT = SCRIPT_ROOT
DOCS_ROOT = ROOT / 'docs'
OUTPUT_PATH = DOCS_ROOT / '_generated' / 'all_docs.rst'

EXCLUDE_DIRS = {'_build', '_static', '_templates', '_generated'}
EXCLUDE_FILES = {
    Path('index.rst'),
    Path('research/creative_mode_template.md'),
}

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Generate docs toctree for linkcheck.', add_completion=False)


@app.command()
def run(
    ctx: typer.Context,
    check: bool = typer.Option(False, '--check', help='Check without writing output.'),
    output_path: Optional[str] = typer.Option(
        None,
        '--output-path',
        help='Override output path (defaults to docs/_generated/all_docs.rst).',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the command."""
    args = SimpleNamespace(check=check, output_path=output_path)
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return _run(args)


# ============================================================================
# Helpers
# ============================================================================


def _iter_docs() -> List[str]:
    """Iterate docs."""
    docnames: List[str] = []
    for path in resolve_doc_paths(
        DOCS_ROOT,
        repo_root=ROOT,
        extensions=('.md', '.rst'),
        skip_parts=DEFAULT_SKIP_PARTS.union(EXCLUDE_DIRS),
    ):
        rel = path.relative_to(DOCS_ROOT)
        if rel in EXCLUDE_FILES:
            continue
        docnames.append(rel.with_suffix('').as_posix())
    return sorted(set(docnames))


def _build_toctree(docnames: List[str]) -> str:
    """Build toctree."""
    lines = [
        'All Docs',
        '========',
        '',
        '.. toctree::',
        '   :maxdepth: 1',
        '',
    ]
    lines.extend(f'   ../{name}' for name in docnames)
    lines.append('')
    return '\n'.join(lines)


def _resolve_output_path(raw: Optional[str]) -> Path:
    """Resolve output path."""
    if raw:
        path = Path(raw)
        return path if path.is_absolute() else ROOT / path
    return OUTPUT_PATH


def _check_toctree(path: Path, content: str) -> int:
    """Check toctree."""
    if not path.exists():
        emit_line(f'Missing docs toctree at {path}.')
        return 1
    current = read_text(path, encoding='utf-8')
    if current != content:
        emit_line('Docs toctree is out of date. Run generate_docs_toctree.')
        return 1
    emit_line('Docs toctree is up to date.')
    return 0


def _run(args: SimpleNamespace) -> int:
    """Run."""
    docnames = _iter_docs()
    output_path = _resolve_output_path(args.output_path)
    content = _build_toctree(docnames)
    if args.check:
        return _check_toctree(output_path, content)
    write_text(
        output_path,
        content,
        encoding='utf-8',
        newline='\n',
        ensure_parent=True,
    )
    emit_line(f'Generated {output_path} with {len(docnames)} entries')
    return 0


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
