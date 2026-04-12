"""Check that DocOS readers use canonical TOML mapping helpers only."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Iterable
from typing import List
from typing import Set

from di_effect_tooling.cli.check_reporting import emit_check_failure_report
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.repo.toml_parser_usage import collect_direct_toml_parser_usage_issues

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
CHECK_TITLE = 'docs TOML helper usage'
TARGET_GLOBS = (
    'packages/di-effect-stdlib/src/di_effect_stdlib/config/loaders/files.py',
    'packages/di-effect-tooling/src/di_effect_tooling/docs/**/*.py',
    'scripts/docs/**/*.py',
    'scripts/checks/check_doc*.py',
    'scripts/checks/check_machine_doc_schema.py',
    'scripts/checks/check_stable_path_integrity.py',
    'scripts/maintenance/update_doc_auto_blocks.py',
    'scripts/maintenance/format_migration_audit.py',
)
ALLOWED_DIRECT_TOML_PATHS = {
    Path('packages/di-effect-stdlib/src/di_effect_stdlib/config/loaders/files.py'),
}
HELPER_HINT = (
    'replace direct TOML parsing with '
    'di_effect_stdlib.config.loaders.files.load_toml_mapping or '
    'di_effect_stdlib.config.loaders.files.load_optional_toml_mapping'
)

# ============================================================================
# Private Helpers
# ============================================================================


def _iter_target_paths(root: Path) -> Iterable[Path]:
    """Yield DocOS Python files guarded by this check."""
    seen: Set[Path] = set()
    for pattern in TARGET_GLOBS:
        for path in sorted(root.glob(pattern)):
            rel_path = path.relative_to(root)
            if rel_path in ALLOWED_DIRECT_TOML_PATHS or rel_path in seen:
                continue
            seen.add(rel_path)
            yield path


def _collect_issues(root: Path) -> List[str]:
    """Collect direct TOML-parser usage issues from DocOS readers."""
    return collect_direct_toml_parser_usage_issues(
        root,
        target_paths=_iter_target_paths(root),
        allowed_paths=ALLOWED_DIRECT_TOML_PATHS,
    )


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    root = repo_root()
    issues = _collect_issues(root)
    if issues:
        emit_check_failure_report(
            CHECK_TITLE,
            issues=issues,
            hint=HELPER_HINT,
        )
        return 1
    emit_check_success(CHECK_TITLE)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
