"""Generate RepoOS compiled view artifacts."""

# ============================================================================
# Imports
# ============================================================================

import json
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional

from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text
from di_effect_stdlib.logging.formatting import utc_now
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.docs.mdformat import format_markdown
from di_effect_tooling.docs.mdformat import resolve_mdformat_config_dir
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.repo_ontology.api import compile_repo_ontology_view
from di_effect_tooling.repo.repo_ontology.api import load_repo_ontology_strict
from di_effect_tooling.repo.repo_ontology.api import render_repo_ontology_summary
from di_effect_tooling.repo.repo_ontology.constants import REPO_ONTOLOGY_OUTPUT_JSON_PATH
from di_effect_tooling.repo.repo_ontology.constants import REPO_ONTOLOGY_SUMMARY_MD_PATH
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Generate RepoOS compiled view artifacts.', add_completion=False)

OUTPUT_OPTION = typer.Option(
    REPO_ONTOLOGY_OUTPUT_JSON_PATH,
    '--output',
    help='Output JSON artifact path.',
)
OUTPUT_MD_OPTION = typer.Option(
    REPO_ONTOLOGY_SUMMARY_MD_PATH,
    '--output-md',
    help='Output Markdown summary path.',
)
CHECK_OPTION = typer.Option(
    False,
    '--check',
    help='Check that existing RepoOS artifacts are up to date.',
)


@app.command()
def run(
    ctx: typer.Context,
    output: Path = OUTPUT_OPTION,
    output_md: Path = OUTPUT_MD_OPTION,
    check: bool = CHECK_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Generate RepoOS JSON and Markdown artifacts."""
    args = SimpleNamespace(output=output, output_md=output_md, check=check)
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


def _build_payload(root: Path) -> Dict[str, object]:
    """Build one compiled RepoOS payload."""
    ontology = load_repo_ontology_strict(root)
    payload = compile_repo_ontology_view(ontology)
    payload['generated_at_utc'] = utc_now()
    payload['generator'] = 'scripts.generate.generate_repo_ontology_view'
    return payload


def _render_markdown(payload: Dict[str, object]) -> str:
    """Render one markdown summary from the compiled payload."""
    return render_repo_ontology_summary(payload)


def _ensure_parent(path: Path, *, root: Path) -> Path:
    """Ensure a target parent directory exists and return an absolute path."""
    absolute = path if path.is_absolute() else (root / path)
    absolute.parent.mkdir(parents=True, exist_ok=True)
    return absolute


def _write_artifacts(
    *,
    payload: Dict[str, object],
    markdown: str,
    output_json: Path,
    output_md: Path,
    root: Path,
) -> None:
    """Write RepoOS artifacts."""
    json_path = _ensure_parent(output_json, root=root)
    md_path = _ensure_parent(output_md, root=root)
    write_text(json_path, json.dumps(payload, indent=2, sort_keys=True) + '\n', encoding='utf-8')
    write_text(md_path, markdown, encoding='utf-8')


def _normalize_json_for_compare(content: str) -> str:
    """Normalize JSON content for stable comparisons."""
    if not content:
        return ''
    try:
        payload = json.loads(content)
    except json.JSONDecodeError:
        return ''
    if not isinstance(payload, dict):
        return ''
    payload.pop('generated_at_utc', None)
    return json.dumps(payload, indent=2, sort_keys=True) + '\n'


def _normalize_markdown_for_compare(content: str) -> str:
    """Normalize markdown content for stable comparisons."""
    lines: List[str] = []
    for line in content.splitlines():
        trimmed = line.rstrip()
        if not trimmed:
            continue
        lines.append(trimmed)
    return '\n'.join(lines).strip() + '\n'


def _is_missing_runtime_artifact(path: Path, *, root: Path) -> bool:
    """Return True when one missing output lives under the ephemeral ``var/`` tree."""
    if path.exists():
        return False
    relative = path.relative_to(root) if path.is_absolute() else path
    return bool(relative.parts) and relative.parts[0] == 'var'


def _check_artifacts(
    *,
    payload: Dict[str, object],
    markdown: str,
    output_json: Path,
    output_md: Path,
    root: Path,
) -> int:
    """Check RepoOS artifacts without writing changes."""
    json_path = output_json if output_json.is_absolute() else (root / output_json)
    md_path = output_md if output_md.is_absolute() else (root / output_md)
    expected_json = _normalize_json_for_compare(
        json.dumps(payload, indent=2, sort_keys=True) + '\n'
    )
    expected_md = _normalize_markdown_for_compare(markdown)
    if _is_missing_runtime_artifact(json_path, root=root):
        current_json = expected_json
    else:
        current_json = _normalize_json_for_compare(
            read_text(json_path, encoding='utf-8', errors='replace') if json_path.exists() else ''
        )
    current_md = _normalize_markdown_for_compare(
        read_text(md_path, encoding='utf-8', errors='replace') if md_path.exists() else ''
    )
    mismatches = []
    if current_json != expected_json:
        mismatches.append(json_path.as_posix())
    if current_md != expected_md:
        mismatches.append(md_path.as_posix())
    if mismatches:
        emit_line('RepoOS ontology artifacts are out of date:')
        for path in mismatches:
            emit_line('- {0}'.format(path))
        return 1
    emit_line('RepoOS ontology artifacts are up to date.')
    return 0


def _format_markdown_output(markdown: str, *, root: Path, output_md: Path) -> str:
    """Format generated markdown with the repository mdformat profile."""
    config_dir = resolve_mdformat_config_dir(root)
    path = output_md if output_md.is_absolute() else (root / output_md)
    return format_markdown(path, markdown, config_dir=config_dir)


def _run(args: SimpleNamespace) -> int:
    """Execute RepoOS generate/check workflow."""
    root = repo_root()
    payload = _build_payload(root)
    markdown = _format_markdown_output(
        _render_markdown(payload),
        root=root,
        output_md=args.output_md,
    )
    if bool(args.check):
        return _check_artifacts(
            payload=payload,
            markdown=markdown,
            output_json=args.output,
            output_md=args.output_md,
            root=root,
        )
    _write_artifacts(
        payload=payload,
        markdown=markdown,
        output_json=args.output,
        output_md=args.output_md,
        root=root,
    )
    emit_line('RepoOS ontology generated: json={0} md={1}'.format(args.output, args.output_md))
    return 0


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Run CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
