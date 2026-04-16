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
from typing import cast

from di_effect_stdlib.config.env import get_env_bool
from di_effect_stdlib.config.loaders.files import dump_json_document
from di_effect_stdlib.config.loaders.files import write_json_document
from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text
from di_effect_stdlib.logging.formatting import utc_now
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import prepare_cli_args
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
    args = prepare_cli_args(
        ctx,
        output=output,
        output_md=output_md,
        check=check,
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
    payload = cast(Dict[str, object], compile_repo_ontology_view(ontology))
    payload['generated_at_utc'] = utc_now()
    payload['generator'] = 'scripts.generate.generate_repo_ontology_view'
    return payload


def _render_markdown(payload: Dict[str, object]) -> str:
    """Render one markdown summary from the compiled payload."""
    return cast(str, render_repo_ontology_summary(payload))


def _ensure_parent(path: Path, *, root: Path) -> Path:
    """Ensure a target parent directory exists and return an absolute path."""
    absolute = path if path.is_absolute() else (root / path)
    absolute.parent.mkdir(parents=True, exist_ok=True)
    return absolute


def _is_var_artifact_path(path: Path, *, root: Path) -> bool:
    """Return whether a path resolves under the ignored var artifact root."""
    absolute = path if path.is_absolute() else (root / path)
    try:
        relative = absolute.relative_to(root)
    except ValueError:
        return False
    return bool(relative.parts) and relative.parts[0] == 'var'


def _should_heal_in_ci(path: Path, *, root: Path) -> bool:
    """Return whether CI should regenerate an ignored artifact instead of failing."""
    return get_env_bool('CI', default=False) and _is_var_artifact_path(path, root=root)


def _write_json_artifact(*, payload: Dict[str, object], output_json: Path, root: Path) -> None:
    """Write the compiled RepoOS JSON artifact."""
    json_path = _ensure_parent(output_json, root=root)
    write_json_document(
        json_path,
        payload,
        indent=2,
        sort_keys=True,
        encoding='utf-8',
    )


def _write_markdown_artifact(*, markdown: str, output_md: Path, root: Path) -> None:
    """Write the compiled RepoOS markdown summary."""
    write_text(_ensure_parent(output_md, root=root), markdown, encoding='utf-8')


def _write_artifacts(
    *,
    payload: Dict[str, object],
    markdown: str,
    output_json: Path,
    output_md: Path,
    root: Path,
) -> None:
    """Write RepoOS artifacts."""
    _write_json_artifact(payload=payload, output_json=output_json, root=root)
    _write_markdown_artifact(markdown=markdown, output_md=output_md, root=root)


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
    return cast(str, dump_json_document(payload, indent=2, sort_keys=True)) + '\n'


def _normalize_markdown_for_compare(content: str) -> str:
    """Normalize markdown content for stable comparisons."""
    lines: List[str] = []
    for line in content.splitlines():
        trimmed = line.rstrip()
        if not trimmed:
            continue
        lines.append(trimmed)
    return '\n'.join(lines).strip() + '\n'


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
        dump_json_document(payload, indent=2, sort_keys=True) + '\n'
    )
    expected_md = _normalize_markdown_for_compare(markdown)
    current_json = _normalize_json_for_compare(
        read_text(json_path, encoding='utf-8') if json_path.exists() else ''
    )
    current_md = _normalize_markdown_for_compare(
        read_text(md_path, encoding='utf-8') if md_path.exists() else ''
    )
    mismatches = []
    if current_json != expected_json:
        if _should_heal_in_ci(json_path, root=root):
            _write_json_artifact(payload=payload, output_json=json_path, root=root)
            emit_line('Refreshed CI-only RepoOS artifact: {0}'.format(json_path.as_posix()))
        else:
            mismatches.append(json_path.as_posix())
    if current_md != expected_md:
        if _should_heal_in_ci(md_path, root=root):
            _write_markdown_artifact(markdown=markdown, output_md=md_path, root=root)
            emit_line('Refreshed CI-only RepoOS artifact: {0}'.format(md_path.as_posix()))
        else:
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
    return cast(str, format_markdown(path, markdown, config_dir=config_dir))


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
    return int(run_app(app))


if __name__ == '__main__':
    raise SystemExit(main())
