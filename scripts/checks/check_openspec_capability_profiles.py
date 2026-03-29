#!/usr/bin/env python
"""Fail when tracked OpenSpec capability-local profiles drift from live specs."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Tuple

from di_effect_tooling.cli.check_reporting import emit_check_error
from di_effect_tooling.cli.check_reporting import emit_check_failure_report
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.openspec_capability_profiles import load_openspec_capability_profiles
from di_effect_tooling.repo.openspec_capability_profiles import validate_capability_profiles
from di_effect_tooling.repo.openspec_taxonomy import read_live_capability_catalog
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

# ============================================================================
# Helpers
# ============================================================================


def _collect_validation_state(root: Path) -> Tuple[List[str], int, int]:
    """Return capability-profile issues plus summary counts."""
    live_catalog = read_live_capability_catalog(root)
    profiles = load_openspec_capability_profiles(root)
    issues = validate_capability_profiles(
        profiles,
        live_capabilities=live_catalog,
        root=root,
    )
    return issues, len(profiles), len(live_catalog)


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    root = repo_root()
    try:
        issues, profile_count, capability_count = _collect_validation_state(root)
    except (TypeError, ValueError) as exc:
        emit_check_error('OpenSpec capability profiles', reason=str(exc))
        return 2
    if issues:
        emit_check_failure_report(
            'OpenSpec capability profiles',
            rows=[
                ('Profiles', profile_count),
                ('Live capabilities', capability_count),
            ],
            issues=issues,
            hint=(
                'update capability.toml files and family metadata so tracked profiles align with '
                'the live capability catalog'
            ),
            issue_title='Alignment issues',
        )
        return 1
    emit_check_success(
        'OpenSpec capability profiles',
        detail='all tracked profiles align with the live capability catalog',
    )
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
