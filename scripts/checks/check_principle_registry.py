"""Validate governance principle and vocabulary registry structure."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.cli.check_reporting import emit_check_failure_report
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.governance_kernel.registry import GOVERNANCE_PRINCIPLES_PATH
from di_effect_tooling.repo.governance_kernel.registry import GOVERNANCE_VOCABULARY_PATH
from di_effect_tooling.repo.governance_kernel.registry import validate_governance_principle_registry
from di_effect_tooling.repo.governance_kernel.support import GOVERNANCE_KERNEL_PROFILE_PATH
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
    issues = validate_governance_principle_registry(root)
    if issues:
        emit_check_failure_report(
            'Governance Principle Registry',
            rows=[
                ('Profile', GOVERNANCE_KERNEL_PROFILE_PATH.as_posix()),
                ('Principles', GOVERNANCE_PRINCIPLES_PATH.as_posix()),
                ('Vocabulary', GOVERNANCE_VOCABULARY_PATH.as_posix()),
            ],
            issues=issues,
            hint='Run: python -m scripts.run.run_universal_gate --stage commit .config/tooling/repo/meta/principles.toml',
        )
        return 1
    emit_check_success('Governance principle registry')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
