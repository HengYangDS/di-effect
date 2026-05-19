"""Test-layout issue collection helpers.

Responsibility: enforce that repository tests stay nested under semantic component roots.
Usage: import from package-owned CLI surfaces or focused regression tests.
Boundary: repository issue collection only; no CLI bootstrap or terminal emission.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

# ============================================================================
# Types and Constants
# ============================================================================

CHECK_TITLE = 'Test layout'
CHECK_HINT = 'move tests under tests/<layer>/<component>/ or tests/e2e/<domain>/'
TEST_LAYER_ALLOWED_FILES: dict[str, set[str]] = {
    'unit': {'__init__.py'},
    'integration': {'__init__.py'},
    'property': {'__init__.py'},
    'e2e': {'__init__.py'},
}
NESTED_ROOT_ALLOWED_FILES: dict[Path, set[str]] = {
    Path('unit/di_effect_tooling/repo/policy/checks/cli/portability'): {'__init__.py'},
    Path('unit/di_effect_tooling/docs/checks/commands/content'): {'__init__.py'},
    Path('unit/di_effect_tooling/docs/checks/commands/content/markdown'): {'__init__.py'},
    Path('unit/di_effect_tooling/docs/checks/commands/content/mermaid'): {'__init__.py'},
    Path('unit/di_effect_tooling/docs/checks/commands/content/tooling'): {'__init__.py'},
    Path('unit/di_effect_tooling/docs/checks/commands/quality'): {'__init__.py'},
    Path('unit/di_effect_tooling/docs/checks/commands/quality/corpus'): {'__init__.py'},
    Path('unit/di_effect_tooling/docs/checks/commands/quality/governance'): {'__init__.py'},
    Path('unit/di_effect_tooling/docs/checks/commands/quality/language'): {'__init__.py'},
    Path('unit/di_effect_tooling/docs/checks/commands/quality/markdown'): {'__init__.py'},
    Path('unit/di_effect_tooling/docs/checks/commands/quality/mermaid'): {'__init__.py'},
    Path('unit/di_effect_tooling/docs/checks/commands/quality/reporting'): {'__init__.py'},
}
NESTED_ROOT_BLOCKED_PREFIXES: dict[Path, tuple[str, ...]] = {
    Path('unit/di_effect_tooling/repo/policy/checks/cli/portability'): ('test_',),
    Path('unit/di_effect_tooling/docs/checks/commands/content'): ('test_',),
    Path('unit/di_effect_tooling/docs/checks/commands/content/markdown'): ('test_',),
    Path('unit/di_effect_tooling/docs/checks/commands/content/mermaid'): ('test_',),
    Path('unit/di_effect_tooling/docs/checks/commands/content/tooling'): ('test_',),
    Path('unit/di_effect_tooling/docs/checks/commands/quality'): ('test_',),
    Path('unit/di_effect_tooling/docs/checks/commands/quality/corpus'): ('test_',),
    Path('unit/di_effect_tooling/docs/checks/commands/quality/governance'): ('test_',),
    Path('unit/di_effect_tooling/docs/checks/commands/quality/language'): ('test_',),
    Path('unit/di_effect_tooling/docs/checks/commands/quality/markdown'): ('test_',),
    Path('unit/di_effect_tooling/docs/checks/commands/quality/mermaid'): ('test_',),
    Path('unit/di_effect_tooling/docs/checks/commands/quality/reporting'): ('test_',),
}
NESTED_ROOT_BLOCKED_FILES: dict[Path, set[str]] = {
    Path('unit/di_effect_tooling'): {'test_repo_bootstrap.py'}
}

# ============================================================================
# Public API
# ============================================================================


def collect_test_layout_issues(root: Path) -> list[str] | None:
    """Collect flat-test layout issues or ``None`` when ``tests/`` is absent."""
    tests_root = root / 'tests'
    if not tests_root.exists():
        return None

    offenders: list[Path] = []
    for layer, allowed in TEST_LAYER_ALLOWED_FILES.items():
        offenders.extend(_check_layer(tests_root / layer, allowed))
    for rel_root, allowed in NESTED_ROOT_ALLOWED_FILES.items():
        offenders.extend(
            _check_layer(
                tests_root / rel_root,
                allowed,
                blocked_prefixes=NESTED_ROOT_BLOCKED_PREFIXES.get(rel_root, ()),
            )
        )
    for rel_root, blocked_files in NESTED_ROOT_BLOCKED_FILES.items():
        offenders.extend(_check_blocked_root_files(tests_root / rel_root, blocked_files))
    return [entry.relative_to(root).as_posix() for entry in offenders]


# ============================================================================
# Private Helpers
# ============================================================================


def _check_layer(
    layer_root: Path,
    allowed_files: set[str],
    *,
    blocked_prefixes: tuple[str, ...] = (),
) -> list[Path]:
    offenders: list[Path] = []
    if not layer_root.exists():
        return offenders
    for entry in sorted(layer_root.iterdir()):
        if not entry.is_file() or entry.suffix != '.py':
            continue
        if entry.name.startswith(blocked_prefixes):
            offenders.append(entry)
            continue
        if entry.name not in allowed_files:
            offenders.append(entry)
    return offenders


def _check_blocked_root_files(layer_root: Path, blocked_files: set[str]) -> list[Path]:
    offenders: list[Path] = []
    if not layer_root.exists():
        return offenders
    for filename in sorted(blocked_files):
        candidate = layer_root / filename
        if candidate.is_file():
            offenders.append(candidate)
    return offenders
