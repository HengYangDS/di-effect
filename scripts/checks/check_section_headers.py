"""Root-critical section-governance entrypoint."""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_tooling.cli.check_reporting import emit_check_error
from di_effect_tooling.cli.check_reporting import emit_check_usage
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.repo.section_governance.policy import SECTION_GOVERNANCE_CONFIG_DEFAULT_PATH
from di_effect_tooling.repo.section_governance.policy import (
    SECTION_GOVERNANCE_ROOT_CRITICAL_PROFILE,
)
from di_effect_tooling.repo.section_governance.policy import resolve_env_policy_defaults

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

# ============================================================================
# Helpers
# ============================================================================


def _parse_args(argv: Sequence[str]) -> Tuple[bool, List[str], int]:
    """Parse CLI arguments."""
    tokens = [token for token in argv if token]
    if any(token in {'-h', '--help'} for token in tokens):
        emit_check_usage(
            'Section headers',
            usage='python -m scripts.checks.check_section_headers [--check|--fix] [PATH ...]',
            description='Root config section governance check (root-critical profile).',
        )
        return False, [], 0

    fix = False
    paths: List[str] = []
    unsupported: List[str] = []
    for token in tokens:
        if token == '--fix':
            fix = True
            continue
        if token == '--check':
            fix = False
            continue
        if token.startswith('-'):
            unsupported.append(token)
            continue
        paths.append(token)

    if unsupported:
        emit_check_error(
            'Section headers',
            reason='unsupported option(s): {0}'.format(' '.join(sorted(set(unsupported)))),
        )
        return False, [], 2
    return fix, paths, 0


def _build_governance_args(root: Path, *, fix: bool, paths: Sequence[str]) -> List[str]:
    """Build delegated governance checker arguments."""
    _env_exceptions_default, _env_trend_baseline_default, env_root_profile = (
        resolve_env_policy_defaults()
    )
    args = [
        '--fix' if fix else '--check',
        '--config',
        (root / SECTION_GOVERNANCE_CONFIG_DEFAULT_PATH).as_posix(),
        '--profile',
        env_root_profile or SECTION_GOVERNANCE_ROOT_CRITICAL_PROFILE,
    ]
    args.extend(paths)
    return args


def _run_governance(argv: Sequence[str]) -> int:
    """Run delegated section governance checker."""
    from scripts.checks import check_section_governance

    return check_section_governance.main(argv)


# ============================================================================
# Main
# ============================================================================


def main(argv: Optional[Sequence[str]] = None) -> int:
    """Run root-critical governance check by delegating to section governance checker."""
    raw_args = list(argv if argv is not None else sys.argv[1:])
    fix, paths, code = _parse_args(raw_args)
    if code != 0:
        return code
    if any(token in {'-h', '--help'} for token in raw_args):
        return 0
    root = repo_root()
    delegated_args = _build_governance_args(root, fix=fix, paths=paths)
    return _run_governance(delegated_args)


if __name__ == '__main__':
    raise SystemExit(main())
