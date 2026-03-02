"""Scaffold creative-destructive evidence templates."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional

from di_effect_stdlib.io.text import write_text
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.evidence.session import EVIDENCE_DIR_OPTION
from di_effect_tooling.evidence.session import EVIDENCE_TAG_OPTION
from di_effect_tooling.evidence.session import resolve_evidence_dir
from di_effect_tooling.evidence.session import validate_evidence_options
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.paths.formatting import format_path

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
ROOT = SCRIPT_ROOT

MIN_OPTION_CARDS = 2
MAX_OPTION_CARDS = 3

CREATIVE_CHARTER_TEMPLATE = """# Creative Charter

Objective:
Scope (paths/packages):
Non-goals:
SSOT/ADR references:
Invariants (must not break):
Evidence tag:
"""

RESPONSIBILITY_LATTICE_TEMPLATE = """# Responsibility Lattice

- Module:
  Responsibility:
  Dependencies:
  Migration notes:
"""

OPTION_CARD_TEMPLATE = """# Option Card: {option_id}

Summary:
Why this is creative:
Benefits:
Costs:
Risks:
Rollback:
"""

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Scaffold creative-destructive evidence templates.', add_completion=False)


@app.command()
def run(
    ctx: typer.Context,
    evidence_dir: Optional[str] = EVIDENCE_DIR_OPTION,
    evidence_tag: Optional[str] = EVIDENCE_TAG_OPTION,
    options: int = typer.Option(2, '--options', help='Number of option cards to create (2-3).'),
    overwrite: bool = typer.Option(False, '--overwrite', help='Overwrite existing scaffold files.'),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the command."""
    args = SimpleNamespace(
        evidence_dir=evidence_dir,
        evidence_tag=evidence_tag,
        options=options,
        overwrite=overwrite,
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
    if not args.evidence_dir and not args.evidence_tag:
        raise typer.BadParameter('Provide --evidence-tag or --evidence-dir.')
    if args.options < MIN_OPTION_CARDS or args.options > MAX_OPTION_CARDS:
        raise typer.BadParameter('options must be 2 or 3.')
    evidence_dir_path = resolve_evidence_dir(ROOT, args.evidence_dir, args.evidence_tag)
    if evidence_dir_path is None:
        raise typer.BadParameter('Unable to resolve evidence directory.')
    return _scaffold(evidence_dir_path, options=args.options, overwrite=args.overwrite)


# ============================================================================
# Helpers
# ============================================================================


def _scaffold(evidence_dir: Path, *, options: int, overwrite: bool) -> int:
    """Scaffold."""
    paths = _build_paths(evidence_dir, options)
    existing = [path for path in paths if path.exists()]
    if existing and not overwrite:
        emit_line('Scaffold already exists. Use --overwrite to replace:')
        for path in existing:
            emit_line('  {0}'.format(format_path(path, ROOT)))
        return 1
    evidence_dir.mkdir(parents=True, exist_ok=True)
    options_dir = evidence_dir / 'options'
    options_dir.mkdir(parents=True, exist_ok=True)
    _write_file(evidence_dir / 'creative_charter.md', CREATIVE_CHARTER_TEMPLATE)
    _write_file(
        evidence_dir / 'responsibility_lattice.md',
        RESPONSIBILITY_LATTICE_TEMPLATE,
    )
    for idx in range(1, options + 1):
        option_id = 'option_{0:02d}'.format(idx)
        content = OPTION_CARD_TEMPLATE.format(option_id=option_id)
        _write_file(options_dir / '{0}.md'.format(option_id), content)
    return 0


def _build_paths(evidence_dir: Path, options: int) -> List[Path]:
    """Build paths."""
    paths = [
        evidence_dir / 'creative_charter.md',
        evidence_dir / 'responsibility_lattice.md',
    ]
    options_dir = evidence_dir / 'options'
    for idx in range(1, options + 1):
        paths.append(options_dir / 'option_{0:02d}.md'.format(idx))
    return paths


def _write_file(path: Path, content: str) -> None:
    """Write file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    write_text(path, _ensure_newline(content), encoding='utf-8', newline='\n')
    emit_line('Wrote: {0}'.format(format_path(path, ROOT)))


def _ensure_newline(content: str) -> str:
    """Ensure newline."""
    if content.endswith('\n'):
        return content
    return content + '\n'


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
