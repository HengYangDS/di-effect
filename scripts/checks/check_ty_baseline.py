"""Check ty baseline integrity and non-regression policy.

Responsibility: enforce schema, ordering, and growth policy for ty baseline.
Usage: python -m scripts.checks.check_ty_baseline [--changed-only]
Boundary: validates tracked baseline artifact only.
"""

# ============================================================================
# Imports
# ============================================================================

import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence
from typing import Set
from typing import Tuple

from di_effect_stdlib.config.env import get_env_bool
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.git.commands import git_changed_files
from di_effect_tooling.git.commands import resolve_diff_base
from di_effect_tooling.process.commands import run_command
from di_effect_tooling.repo.paths.formatting import normalize_path
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.repo.ty_baseline_policy import TY_BASELINE_ALLOW_INCREASE_ENV
from di_effect_tooling.repo.ty_baseline_policy import TY_BASELINE_DEFAULT_PATH

# ============================================================================
# Config
# ============================================================================

DEFAULT_BASELINE = Path(TY_BASELINE_DEFAULT_PATH)
ALLOW_INCREASE_ENV = TY_BASELINE_ALLOW_INCREASE_ENV

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Check ty baseline integrity and non-regression policy.', add_completion=False
)


@app.command()
def run(
    ctx: typer.Context,
    baseline: str = typer.Option(
        str(DEFAULT_BASELINE),
        '--baseline',
        help='Ty baseline JSON path.',
    ),
    changed_only: bool = typer.Option(
        False,
        '--changed-only',
        help='Only enforce growth policy when baseline is changed.',
    ),
    base: Optional[str] = typer.Option(
        None,
        '--base',
        help='Git base ref used for changed-only and growth comparison.',
    ),
    head: Optional[str] = typer.Option(
        None,
        '--head',
        help='Git head ref used for changed-only and growth comparison.',
    ),
    fail_on_increase: bool = typer.Option(
        True,
        '--fail-on-increase/--allow-increase',
        help='Fail when baseline entry count grows versus base ref.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run ty baseline policy checks."""
    args = SimpleNamespace(
        baseline=baseline,
        changed_only=changed_only,
        base=base,
        head=head,
        fail_on_increase=fail_on_increase,
    )
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    root = repo_root()
    baseline_path = normalize_path(Path(str(args.baseline)), root)
    if not baseline_path.exists():
        emit_line(f'Ty baseline not found: {baseline_path.as_posix()}')
        return 1

    payload = _load_json(baseline_path)
    if payload is None:
        return 1
    diagnostics = _extract_diagnostics(payload, baseline_path)
    if diagnostics is None:
        return 1

    issues = _validate_diagnostics(diagnostics)
    if issues:
        emit_line('Ty baseline policy violations:')
        for issue in issues:
            emit_line(f'- {issue}')
        return 1

    baseline_rel = baseline_path.relative_to(root).as_posix()
    if args.changed_only and not _is_changed(
        root,
        baseline_rel,
        base=args.base,
        head=args.head,
    ):
        emit_line('Ty baseline unchanged; baseline policy check passed.')
        return 0

    if args.fail_on_increase and not get_env_bool(ALLOW_INCREASE_ENV, default=False):
        growth_issue = _check_growth(
            root,
            baseline_rel,
            current_count=len(diagnostics),
            base=args.base,
        )
        if growth_issue:
            emit_line(growth_issue)
            return 1

    emit_line(
        'Ty baseline policy check passed (entries={0}).'.format(
            len(diagnostics),
        )
    )
    return 0


# ============================================================================
# Helpers
# ============================================================================


def _load_json(path: Path) -> Optional[object]:
    """Load JSON payload from disk."""
    try:
        return json.loads(path.read_text(encoding='utf-8'))
    except OSError as exc:
        emit_line(f'Unable to read {path.as_posix()}: {exc}')
        return None
    except ValueError as exc:
        emit_line(f'Unable to parse JSON {path.as_posix()}: {exc}')
        return None


def _extract_diagnostics(payload: object, path: Path) -> Optional[List[Dict[str, Any]]]:
    """Extract diagnostics list from baseline payload."""
    if not isinstance(payload, dict):
        emit_line(f'Ty baseline must be a JSON object: {path.as_posix()}')
        return None
    diagnostics = payload.get('diagnostics')
    if not isinstance(diagnostics, list):
        emit_line(f'Ty baseline missing diagnostics list: {path.as_posix()}')
        return None
    entries: List[Dict[str, Any]] = []
    for item in diagnostics:
        if isinstance(item, dict):
            entries.append(item)
    return entries


def _validate_diagnostics(diagnostics: Sequence[Dict[str, Any]]) -> List[str]:
    """Validate baseline entries and ordering."""
    issues: List[str] = []
    seen: Set[Tuple[str, int, int, str, str]] = set()
    keys: List[Tuple[str, int, int, str, str]] = []
    for index, item in enumerate(diagnostics):
        key = _coerce_key(item)
        if key is None:
            issues.append(f'diagnostics[{index}] is missing required fields or invalid types')
            continue
        if key in seen:
            issues.append(
                f'duplicate baseline entry: {key[0]}:{key[1]}:{key[2]} {key[3]}[{key[4]}]'
            )
            continue
        seen.add(key)
        keys.append(key)
    if keys != sorted(keys):
        issues.append('baseline diagnostics must be sorted by path/line/column/severity/rule')
    return issues


def _coerce_key(item: Dict[str, Any]) -> Optional[Tuple[str, int, int, str, str]]:
    """Normalize one baseline entry to a comparable key."""
    try:
        return (
            str(item['path']),
            int(item['line']),
            int(item['column']),
            str(item['severity']),
            str(item['rule']),
        )
    except (KeyError, TypeError, ValueError):
        return None


def _is_changed(
    root: Path,
    baseline_rel: str,
    *,
    base: Optional[str],
    head: Optional[str],
) -> bool:
    """Return True when baseline path is part of changed files set."""
    resolved_base = resolve_diff_base(root, base)
    changed = git_changed_files(root, base=resolved_base, head=head)
    if changed is None:
        return False
    return baseline_rel in {str(item).replace('\\', '/') for item in changed}


def _check_growth(
    root: Path,
    baseline_rel: str,
    *,
    current_count: int,
    base: Optional[str],
) -> Optional[str]:
    """Compare current baseline count against base ref snapshot."""
    resolved_base = resolve_diff_base(root, base)
    if not resolved_base:
        return None
    result = run_command(
        ['git', 'show', f'{resolved_base}:{baseline_rel}'],
        cwd=root,
        check=False,
        capture_output=True,
    )
    if result.returncode != 0:
        return None
    try:
        previous_payload = json.loads(result.stdout or '')
    except ValueError:
        return None
    previous = _extract_diagnostics(previous_payload, Path(baseline_rel))
    if previous is None:
        return None
    previous_count = len(previous)
    if current_count <= previous_count:
        return None
    return (
        'Ty baseline grew from {0} to {1}. Refuse increase by default. '
        'Set {2}=1 to override intentionally.'.format(
            previous_count,
            current_count,
            ALLOW_INCREASE_ENV,
        )
    )


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
