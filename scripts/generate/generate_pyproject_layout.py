"""Generate canonical pyproject.toml layout for packages."""

# ============================================================================
# Imports
# ============================================================================

import sys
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
from scripts._shared._text_io import write_text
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
    help='Generate canonical pyproject.toml layout for packages.',
    add_completion=False,
)

PACKAGE_OPTION = typer.Option(
    None,
    '--package',
    '-p',
    help='Package name or directory (repeatable). Defaults to all packages.',
)

CHECK_OPTION = typer.Option(False, '--check', help='Check whether layouts are up to date.')


@app.command()
def run(
    ctx: typer.Context,
    package: Optional[List[str]] = PACKAGE_OPTION,
    check: bool = CHECK_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    args = SimpleNamespace(package=package or [], check=check)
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
        if args.check:
            existing = read_text_optional(pyproject, encoding='utf-8-sig')
            if existing != expected:
                failures.append(pyproject)
            continue

        write_text(pyproject, expected, encoding='utf-8', newline='\n')
        emit_line(f'Wrote {pyproject}')

    if args.check:
        if failures:
            for failure in failures:
                emit_line(f'{failure} is out of date.', file=sys.stderr)
            return 1
        emit_line('All pyproject layouts are up to date.')

    return 0


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
