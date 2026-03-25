#!/usr/bin/env python
"""Fail when tracked OpenSpec capability-local profiles drift from live specs."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List

from di_effect_tooling.cli.output import emit_line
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


def _collect_issues() -> List[str]:
    """Return capability-profile consistency issues."""
    root = repo_root()
    try:
        live_catalog = read_live_capability_catalog(root)
        profiles = load_openspec_capability_profiles(root)
    except (TypeError, ValueError) as exc:
        return [str(exc)]
    return validate_capability_profiles(
        profiles,
        live_capabilities=live_catalog,
        root=root,
    )


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    issues = _collect_issues()
    if issues:
        emit_line('OpenSpec capability profile drift detected:')
        for issue in issues:
            emit_line('- {0}'.format(issue))
        return 1
    emit_line('OpenSpec capability profile check passed.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
