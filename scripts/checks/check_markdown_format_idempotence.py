"""Ensure markdown formatting is idempotent under the canonical formatter."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional

from di_effect_tooling.cli.check_reporting import emit_check_failure_report
from di_effect_tooling.cli.check_reporting import emit_check_skip
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import prepare_cli_args
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.docs.mdformat import format_markdown
from di_effect_tooling.docs.mdformat import resolve_mdformat_config_dir
from di_effect_tooling.docs.paths import resolve_doc_paths
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# CLI
# ============================================================================

CHECK_TITLE = 'Markdown format idempotence'

PATHS_ARGUMENT = typer.Argument(
    None,
    help='Markdown files or directories to validate.',
)

app = typer.Typer(
    help='Check that markdown formatting is idempotent.',
    add_completion=False,
)


@app.command()
def run(
    ctx: typer.Context,
    paths: List[Path] = PATHS_ARGUMENT,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run idempotence validation for markdown formatting."""
    args = prepare_cli_args(
        ctx,
        paths=paths,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return _run(args)


# ============================================================================
# Helpers
# ============================================================================


def _run(args: SimpleNamespace) -> int:
    """Execute markdown formatter idempotence check."""
    root = repo_root()
    candidates = resolve_doc_paths(root, paths=args.paths, repo_root=root)
    if not candidates:
        emit_check_skip(CHECK_TITLE, reason='no markdown files to check')
        return 0

    config_dir = resolve_mdformat_config_dir(root)
    try:
        _ensure_formatter_runtime(root=root, config_dir=config_dir)
    except Exception as exc:  # pragma: no cover - defensive path
        emit_check_failure_report(
            CHECK_TITLE,
            rows=[
                ('Files checked', 0),
                ('Formatter errors', 1),
            ],
            issues=[str(exc)],
            hint=(
                'repair the active interpreter with '
                '"python -m scripts.checks.check_dev_toolchain_runtime --repair" '
                'before checking markdown idempotence'
            ),
        )
        return 1

    non_idempotent: List[str] = []
    failures: List[str] = []

    for path in candidates:
        try:
            if not _is_idempotent(path=path, config_dir=config_dir):
                non_idempotent.append(path.relative_to(root).as_posix())
        except Exception as exc:  # pragma: no cover - defensive path
            failures.append(f'{path.relative_to(root).as_posix()}: {exc}')

    if failures:
        emit_check_failure_report(
            CHECK_TITLE,
            rows=[
                ('Files checked', len(candidates)),
                ('Formatter errors', len(failures)),
            ],
            issues=failures,
            hint=(
                'repair the active interpreter with '
                '"python -m scripts.checks.check_dev_toolchain_runtime --repair" '
                'or fix formatter runtime errors before checking markdown idempotence'
            ),
        )
        return 1

    if non_idempotent:
        emit_check_failure_report(
            CHECK_TITLE,
            rows=[
                ('Files checked', len(candidates)),
                ('Non-idempotent files', len(non_idempotent)),
            ],
            issues=non_idempotent,
            hint='run the canonical markdown formatter and commit the normalized output',
            issue_title='Files',
        )
        return 1

    emit_check_success(
        CHECK_TITLE,
        detail='checked {0}'.format(_render_file_count(len(candidates))),
    )
    return 0


def _render_file_count(count: int) -> str:
    """Render one human-facing markdown file count."""
    if count == 1:
        return '1 markdown file'
    return '{0} markdown files'.format(count)


def _is_idempotent(*, path: Path, config_dir: Optional[Path]) -> bool:
    """Return True when formatting a path twice yields identical output."""
    first = _format_once(path=path, content=_read_text(path), config_dir=config_dir)
    second = _format_once(path=path, content=first, config_dir=config_dir)
    return first == second


def _ensure_formatter_runtime(*, root: Path, config_dir: Optional[Path]) -> None:
    """Fail early when the canonical markdown formatter runtime is unavailable."""
    _ = root
    _format_once(
        path=Path('docs/_formatter_runtime_probe.md'),
        content='# Formatter Runtime Probe\n',
        config_dir=config_dir,
    )


def _read_text(path: Path) -> str:
    """Read UTF-8 markdown text."""
    return path.read_bytes().decode()


def _format_once(*, path: Path, content: str, config_dir: Optional[Path]) -> str:
    """Format markdown content once with canonical options."""
    return format_markdown(path, content, config_dir=config_dir)


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
