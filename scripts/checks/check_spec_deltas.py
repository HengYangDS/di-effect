"""Require OpenSpec capability deltas when code changes."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.git.commands import git_changed_files
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.openspec_spec_delta_audit import audit_openspec_spec_delta
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    root = repo_root()
    changed = git_changed_files(root, base=None, head=None)
    if not changed:
        emit_line('No changed files detected.')
        return 0

    audit = audit_openspec_spec_delta(root, changed)
    surface = audit.surface

    if not surface.code_touched:
        emit_line('No code changes detected.')
        return 0

    if surface.spec_touched:
        if audit.issues:
            emit_line('OpenSpec validation failed.')
            for issue in audit.issues:
                emit_line(f'- {issue}')
            return 1
        emit_line('Spec delta detected.')
        return 0

    emit_line('Spec delta required for code changes.')
    emit_line(
        'Create a change folder under openspec/changes/<slug>/ with proposal.md, tasks.md, '
        'and a delta spec under specs/<capability>/spec.md, or update a live capability spec at '
        'openspec/specs/<capability>/spec.md.'
    )
    return 1


if __name__ == '__main__':
    raise SystemExit(main())
