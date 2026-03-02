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

from di_effect_stdlib.io.text import read_text_optional
from di_effect_stdlib.io.text import write_text
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.packaging.pyproject_layout import iter_package_pyprojects
from di_effect_tooling.packaging.pyproject_layout import load_ecosystem_order
from di_effect_tooling.packaging.pyproject_layout import render_pyproject
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root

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
    """Run the command."""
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
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
