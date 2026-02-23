"""Check pyproject.toml layout against the SSOT formatter."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace
from typing import Iterable
from typing import List
from typing import Optional

from scripts._shared._bootstrap import bootstrap_script
from scripts._shared._config import CONFIG_OPTION
from scripts._shared._config import CONFIG_SECTION_OPTION
from scripts._shared._config import LOG_JSON_OPTION
from scripts._shared._config import apply_cli_options
from scripts._shared._logging import emit_line
from scripts._shared._pyproject_layout import iter_package_pyprojects
from scripts._shared._pyproject_layout import load_ecosystem_order
from scripts._shared._pyproject_layout import render_pyproject
from scripts._shared._script_utils import repo_root
from scripts._shared._text_io import read_text_optional
from scripts._shared._typer import run_app
from scripts._shared._typer import typer

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Check package pyproject.toml layout against the SSOT formatter.',
    add_completion=False,
)

PACKAGE_OPT = typer.Option(
    None,
    '--package',
    '-p',
    help='Package name or directory (repeatable). Defaults to all packages.',
)


@app.command()
def run(
    ctx: typer.Context,
    package: Optional[List[str]] = PACKAGE_OPT,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    args = SimpleNamespace(package=package or [])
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


def _iter_targets(root: Path, selections: List[str]) -> Iterable[Path]:
    """Return iter targets."""
    candidates = list(iter_package_pyprojects(root))
    if not selections:
        return candidates

    normalized = {item.strip().lower() for item in selections if item.strip()}
    targets: List[Path] = []
    missing = []

    for path in candidates:
        name = path.parent.name.lower()
        if name in normalized:
            targets.append(path)

    for selection in normalized:
        if not any(selection == path.parent.name.lower() for path in candidates):
            missing.append(selection)

    if missing:
        raise ValueError(f'Unknown package(s): {", ".join(sorted(missing))}')

    return targets


def _run(args: SimpleNamespace) -> int:
    """Run."""
    root = repo_root()
    internal_order = load_ecosystem_order(root)
    failures: List[Path] = []

    for pyproject in _iter_targets(root, args.package):
        expected = render_pyproject(pyproject, internal_order)
        existing = read_text_optional(pyproject, encoding='utf-8-sig')
        if existing != expected:
            failures.append(pyproject)

    if failures:
        emit_line('pyproject.toml layout mismatches detected:')
        for failure in failures:
            emit_line(f'- {failure}')
        return 1

    emit_line('All pyproject layouts match the SSOT formatter.')
    return 0


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
