"""Check pyproject.toml layout against the SSOT formatter."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace
from typing import Iterable
from typing import List
from typing import Optional

from di_effect_stdlib.io.text import read_text_optional
from di_effect_tooling.cli.check_reporting import emit_check_error
from di_effect_tooling.cli.check_reporting import emit_check_failure_report
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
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
    """Run the command."""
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
    try:
        targets = list(_iter_targets(root, args.package))
        internal_order = load_ecosystem_order(root)
    except (TypeError, ValueError) as exc:
        emit_check_error('Pyproject.toml layout', reason=str(exc))
        return 2

    failures: List[str] = []

    try:
        for pyproject in targets:
            expected = render_pyproject(pyproject, internal_order)
            existing = read_text_optional(pyproject, encoding='utf-8-sig')
            if existing != expected:
                failures.append(pyproject.relative_to(root).as_posix())
    except (TypeError, ValueError) as exc:
        emit_check_error('Pyproject.toml layout', reason=str(exc))
        return 2

    if failures:
        emit_check_failure_report(
            'Pyproject.toml layout',
            rows=[('Packages', len(targets))],
            issues=failures,
            hint='run the SSOT pyproject formatter to restore canonical ordering and layout',
            issue_title='Mismatched files',
        )
        return 1

    emit_check_success(
        'Pyproject.toml layout',
        detail='all package pyproject files match the SSOT formatter',
    )
    return 0


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
