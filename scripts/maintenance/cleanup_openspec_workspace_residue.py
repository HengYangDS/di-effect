"""Check and clean fileless OpenSpec active-change shells in the current checkout."""

# ============================================================================
# Imports
# ============================================================================

import json
from datetime import datetime
from datetime import timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional

from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.openspec_change_surface import active_change_dirs
from di_effect_tooling.repo.paths.resolution import resolve_repo_path
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

_DEFAULTS = SimpleNamespace(
    apply=False,
    strict=False,
    report_path='var/artifacts/coordination/openspec_workspace_residue_cleanup.json',
)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Check and optionally clean fileless OpenSpec active-change shell residue.',
    add_completion=False,
)


@app.command()
def run(
    ctx: typer.Context,
    apply: bool = typer.Option(
        _DEFAULTS.apply,
        '--apply',
        help='Apply cleanup actions.',
    ),
    strict: bool = typer.Option(
        _DEFAULTS.strict,
        '--strict/--no-strict',
        help='Fail check mode when residue is detected.',
    ),
    report_path: str = typer.Option(
        _DEFAULTS.report_path,
        '--report-path',
        help='Output report path.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run OpenSpec workspace residue cleanup flow."""
    args = SimpleNamespace(apply=apply, strict=strict, report_path=report_path)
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


def _run(args: SimpleNamespace) -> int:
    """Execute check or cleanup flow."""
    root = repo_root()
    mode = 'apply' if bool(args.apply) else 'check'
    before = _collect_state(root)
    actions = _apply_cleanup(root) if mode == 'apply' else []
    after = _collect_state(root)
    has_residue = _has_residue(after)
    payload = {
        'generated_at': _utc_now(),
        'mode': mode,
        'strict': bool(args.strict),
        'before': before,
        'actions': actions,
        'after': after,
        'has_residue': has_residue,
    }
    output_path = resolve_repo_path(root, str(args.report_path))
    _write_json(output_path, payload)
    emit_line(
        'OpenSpec workspace residue cleanup mode={0} residue={1} report={2}'.format(
            mode,
            has_residue,
            output_path,
        )
    )
    if mode == 'apply':
        return 0 if not has_residue else 1
    return 1 if bool(args.strict) and has_residue else 0


def _collect_state(root: Path) -> Dict[str, object]:
    """Collect fileless active-change shell residue state."""
    active_dirs = list(active_change_dirs(root))
    fileless_dirs = _fileless_active_change_dirs(root)
    return {
        'active_change_dirs': [_relative(root, path) for path in active_dirs],
        'fileless_active_change_dirs': [_relative(root, path) for path in fileless_dirs],
    }


def _fileless_active_change_dirs(root: Path) -> List[Path]:
    """Return fileless active-change shell directories under the current checkout."""
    return [folder for folder in active_change_dirs(root) if _is_fileless_dir(folder)]


def _is_fileless_dir(path: Path) -> bool:
    """Return whether the directory tree contains no files at all."""
    if not path.is_dir():
        return False
    return all(not child.is_file() for child in path.rglob('*'))


def _apply_cleanup(root: Path) -> List[str]:
    """Remove fileless active-change shell directories from the current checkout."""
    actions: List[str] = []
    for folder in _fileless_active_change_dirs(root):
        actions.extend(_remove_fileless_dir(root, folder))
    return actions


def _remove_fileless_dir(root: Path, folder: Path) -> List[str]:
    """Remove one fileless active-change shell directory and its empty children."""
    if not folder.is_dir() or not _is_fileless_dir(folder):
        return []
    actions: List[str] = []
    for child in sorted(
        (candidate for candidate in folder.rglob('*') if candidate.is_dir()),
        key=lambda candidate: len(candidate.parts),
        reverse=True,
    ):
        child.rmdir()
        actions.append('RMDIR {0}'.format(_relative(root, child)))
    folder.rmdir()
    actions.append('RMDIR {0}'.format(_relative(root, folder)))
    return actions


def _has_residue(state: Dict[str, object]) -> bool:
    """Return whether the collected state still contains fileless shell residue."""
    if not isinstance(state, dict):
        return False
    return bool(list(state.get('fileless_active_change_dirs') or []))


def _relative(root: Path, path: Path) -> str:
    """Return one slash-normalized path relative to the repo root."""
    return path.relative_to(root).as_posix()


def _write_json(path: Path, payload: Dict[str, object]) -> None:
    """Write one JSON report."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=True) + '\n', encoding='utf-8')


def _utc_now() -> str:
    """Return one UTC timestamp."""
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
