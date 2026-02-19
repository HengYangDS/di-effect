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

from scripts._shared._bootstrap import configure_pycache_prefix
from scripts._shared._config import CONFIG_OPTION
from scripts._shared._config import CONFIG_SECTION_OPTION
from scripts._shared._config import LOG_JSON_OPTION
from scripts._shared._config import apply_cli_options
from scripts._shared._pyproject_layout import iter_package_pyprojects
from scripts._shared._pyproject_layout import load_ecosystem_order
from scripts._shared._pyproject_layout import render_pyproject
from scripts._shared._script_utils import repo_root
from scripts._shared._typer import run_app
from scripts._shared._typer import typer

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

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))
configure_pycache_prefix(SCRIPT_ROOT)

# ============================================================================
# Helpers
# ============================================================================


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


def _iter_targets(root: Path, selections: List[str]) -> Iterable[Path]:
    """Internal helper for iter targets."""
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


def _read_text(path: Path) -> str:
    """Internal helper for read text."""
    if not path.exists():
        return ''
    return path.read_text(encoding='utf-8-sig')


def _write_text(path: Path, content: str) -> None:
    """Internal helper for write text."""
    path.write_text(content, encoding='utf-8', newline='\n')


def _run(args: SimpleNamespace) -> int:
    """Internal helper for run."""
    root = repo_root()
    internal_order = load_ecosystem_order(root)
    failures: List[Path] = []

    for pyproject in _iter_targets(root, args.package):
        expected = render_pyproject(pyproject, internal_order)
        if args.check:
            existing = _read_text(pyproject)
            if existing != expected:
                failures.append(pyproject)
            continue

        _write_text(pyproject, expected)
        print(f'Wrote {pyproject}')

    if args.check:
        if failures:
            for failure in failures:
                print(f'{failure} is out of date.', file=sys.stderr)
            return 1
        print('All pyproject layouts are up to date.')

    return 0


def main() -> int:
    return run_app(app)


# ============================================================================
# Main
# ============================================================================

if __name__ == '__main__':
    raise SystemExit(main())
