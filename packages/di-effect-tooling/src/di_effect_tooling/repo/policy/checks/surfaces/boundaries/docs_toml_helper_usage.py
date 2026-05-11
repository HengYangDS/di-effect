"""DocOS TOML-helper usage issue collection.

Responsibility: own the docs-specific policy surface for direct TOML parser usage checks.
Usage: import from docs command surfaces or policy orchestration that validates DocOS readers.
Boundary: repository scanning plus issue collection only; CLI/report emission stays elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Iterable
from typing import List
from typing import Set

from di_effect_tooling.repo.python_ast.toml_usage import collect_direct_toml_parser_usage_issues

# ============================================================================
# Types and Constants
# ============================================================================

DOCS_TOML_HELPER_CHECK_TITLE = 'docs TOML helper usage'
_DOCS_TOML_HELPER_TARGET_GLOBS = (
    'packages/di-effect-stdlib/src/di_effect_stdlib/config/loaders/formats/toml.py',
    'packages/di-effect-tooling/src/di_effect_tooling/docs/**/*.py',
    'packages/di-effect-tooling/src/di_effect_tooling/docs/checks/commands/*.py',
    'packages/di-effect-tooling/src/di_effect_tooling/repo/compliance/reporting/format_migration.py',
    'packages/di-effect-tooling/src/di_effect_tooling/docs/automation/auto_blocks/**/*.py',
)
_DOCS_TOML_HELPER_ALLOWED_DIRECT_TOML_PATHS = frozenset(
    {
        Path('packages/di-effect-stdlib/src/di_effect_stdlib/config/loaders/formats/toml.py'),
    }
)
DOCS_TOML_HELPER_HINT = (
    'replace direct TOML parsing with '
    'di_effect_stdlib.config.loaders.formats.toml.load_toml_mapping or '
    'di_effect_stdlib.config.loaders.formats.toml.load_optional_toml_mapping'
)

# ============================================================================
# Public API
# ============================================================================


def collect_docs_toml_helper_usage_issues(root: Path) -> List[str]:
    """Collect direct TOML-parser usage issues from DocOS reader surfaces."""
    return collect_direct_toml_parser_usage_issues(
        root,
        target_paths=_iter_target_paths(root),
        allowed_paths=_DOCS_TOML_HELPER_ALLOWED_DIRECT_TOML_PATHS,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _iter_target_paths(root: Path) -> Iterable[Path]:
    seen: Set[Path] = set()
    for pattern in _DOCS_TOML_HELPER_TARGET_GLOBS:
        for path in sorted(root.glob(pattern)):
            rel_path = path.relative_to(root)
            if rel_path in _DOCS_TOML_HELPER_ALLOWED_DIRECT_TOML_PATHS or rel_path in seen:
                continue
            seen.add(rel_path)
            yield path
