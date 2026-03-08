"""Changed-file classification and CLI-scope flag derivation."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional

from di_effect_tooling.cli.inventory import is_cli_script
from di_effect_tooling.repo.layout import CLI_PACKAGE
from di_effect_tooling.repo.layout import COMPAT_PACKAGE
from di_effect_tooling.repo.layout import CORE_PACKAGE
from di_effect_tooling.repo.layout import DATA_PACKAGE
from di_effect_tooling.repo.layout import DOCS_DIRNAME
from di_effect_tooling.repo.layout import EXAMPLES_DIRNAME
from di_effect_tooling.repo.layout import PACKAGES_DIRNAME
from di_effect_tooling.repo.layout import SCRIPTS_DIRNAME
from di_effect_tooling.repo.layout import TOOLS_DIRNAME
from scripts.run.policy.constants import CLI_TOOLING_PATHS
from scripts.run.policy.constants import TEXT_SUFFIXES

# ============================================================================
# Public API
# ============================================================================


def normalize_changed(paths: List[str]) -> List[str]:
    """Normalize changed file paths to slash-separated form."""
    return _normalize_changed(paths)


def has_prefix(paths: List[str], prefixes: List[str]) -> bool:
    """Return whether any path starts with any prefix."""
    return _has_prefix(paths, prefixes)


def has_suffix(paths: List[str], suffixes: List[str]) -> bool:
    """Return whether any path ends with any suffix."""
    return _has_suffix(paths, suffixes)


def is_text_path(path: str) -> bool:
    """Return True when path belongs to configured text suffixes."""
    return _is_text_path(path)


def build_change_flags(paths: List[str]) -> Dict[str, bool]:
    """Build policy flags from changed paths."""
    return _build_change_flags(paths)


def is_cli_script_path(path: str) -> bool:
    """Return True when path points to a scripts/tools Python file."""
    return _is_cli_script_path(path)


def is_cli_script_file(path: Path) -> bool:
    """Return True when path exists and is a file."""
    return _is_cli_script_file(path)


def collect_cli_smoke_targets(root: Path, changed_files: Optional[List[str]]) -> List[str]:
    """Return changed CLI targets for smoke/completions checks."""
    return _collect_cli_smoke_targets(root, changed_files)


def has_missing_cli_scripts(root: Path, normalized: List[str]) -> bool:
    """Return whether changed-set contains removed CLI scripts."""
    return _has_missing_cli_scripts(root, normalized)


def resolve_cli_change_flags(root: Path, changed_files: Optional[List[str]]) -> Dict[str, bool]:
    """Derive CLI-specific flags for changed-only policy runs."""
    return _resolve_cli_change_flags(root, changed_files)


# ============================================================================
# Helpers
# ============================================================================


def _normalize_changed(paths: List[str]) -> List[str]:
    """Normalize changed file paths to slash-separated form."""
    return [Path(path).as_posix() for path in paths]


def _has_prefix(paths: List[str], prefixes: List[str]) -> bool:
    """Return whether any path starts with any prefix."""
    return any(path.startswith(prefix) for path in paths for prefix in prefixes)


def _has_suffix(paths: List[str], suffixes: List[str]) -> bool:
    """Return whether any path ends with any suffix."""
    return any(path.endswith(suffix) for path in paths for suffix in suffixes)


def _is_text_path(path: str) -> bool:
    """Return True when path belongs to configured text suffixes."""
    return any(path.endswith(suffix) for suffix in TEXT_SUFFIXES)


def _build_change_flags(paths: List[str]) -> Dict[str, bool]:
    """Build policy flags from changed paths."""
    normalized = _normalize_changed(paths)
    flags: Dict[str, bool] = {
        'packages': _has_prefix(normalized, [f'{PACKAGES_DIRNAME}/']),
        'scripts': _has_prefix(normalized, [f'{SCRIPTS_DIRNAME}/']),
        'tools': _has_prefix(normalized, [f'{TOOLS_DIRNAME}/']),
        'tests': _has_prefix(normalized, ['tests/']),
        'specs': _has_prefix(normalized, ['specs/']),
        'changes': _has_prefix(normalized, ['changes/']),
        'core': _has_prefix(normalized, [f'{PACKAGES_DIRNAME}/{CORE_PACKAGE}/']),
        'compat': _has_prefix(normalized, [f'{PACKAGES_DIRNAME}/{COMPAT_PACKAGE}/']),
        'data': _has_prefix(normalized, [f'{PACKAGES_DIRNAME}/{DATA_PACKAGE}/']),
        'cli': _has_prefix(
            normalized,
            [
                f'{SCRIPTS_DIRNAME}/',
                f'{TOOLS_DIRNAME}/',
                f'{PACKAGES_DIRNAME}/{CLI_PACKAGE}/',
            ],
        ),
        'examples': _has_prefix(normalized, [f'{EXAMPLES_DIRNAME}/']),
        'docs': _has_prefix(normalized, [f'{DOCS_DIRNAME}/']),
        'docs_ssot': _has_prefix(normalized, [f'{DOCS_DIRNAME}/ssot/']),
        'planning': _has_prefix(normalized, [f'{DOCS_DIRNAME}/ssot/planning/']),
        'idea': _has_prefix(normalized, ['.idea/']) or _has_suffix(normalized, ['.iml']),
        'ide_config': _has_prefix(normalized, ['.config/ide/'])
        or _has_suffix(normalized, ['.iml'])
        or 'scripts/sync/sync_ide_settings.py' in normalized,
        'config': _has_prefix(normalized, ['.config/'])
        or _has_suffix(normalized, ['.pre-commit-config.yaml'])
        or 'scripts/checks/check_config_layout.py' in normalized,
        'requirements': _has_prefix(normalized, ['requirements'])
        or _has_suffix(normalized, ['.lock']),
        'pyproject': _has_suffix(normalized, ['pyproject.toml']),
        'python': _has_suffix(normalized, ['.py']),
        'text': any(_is_text_path(path) for path in normalized),
        'markdown': _has_suffix(normalized, ['.md']),
        'resources': _has_prefix(normalized, ['resources/']),
        'docs_ssot_md': any(
            path.startswith(f'{DOCS_DIRNAME}/ssot/') and path.endswith('.md') for path in normalized
        ),
        'docs_ssot_adr': any(
            path.startswith(f'{DOCS_DIRNAME}/ssot/adr/') and path.endswith('.md')
            for path in normalized
        ),
        'toml': _has_suffix(normalized, ['.toml']),
        'lint_config': _has_prefix(normalized, ['.config/lint/']),
        'ci_templates': _has_prefix(normalized, ['.config/ci/', '.github/', '.gitlab/'])
        or '.gitlab-ci.yml' in normalized,
        'mcp': _has_prefix(
            normalized,
            [
                '.ai/mcp/',
                'tools/mcp/',
                'packages/di-effect-tooling/src/di_effect_tooling/mcp/',
                'packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/',
            ],
        ),
        'quality_inventory': any(
            path.startswith(
                (
                    'scripts/checks/',
                    'scripts/run/',
                    'scripts/generate/',
                    '.config/lint/',
                    'docs/_generated/quality_tooling_inventory.',
                )
            )
            or path == '.pre-commit-config.yaml'
            or path == 'justfile'
            or path == '.config/tooling/repo/lint_gates.toml'
            for path in normalized
        ),
        'governance_reporting': any(
            path.startswith(
                (
                    'docs/ssot/',
                    'scripts/checks/check_section_governance.py',
                    'scripts/generate/generate_governance_mapping.py',
                    'scripts/maintenance/generate_governance_scorecard.py',
                    'scripts/generate/generate_quality_tool_inventory.py',
                    'scripts/checks/check_quality_tooling_inventory.py',
                    'docs/_generated/governance_',
                )
            )
            or path == '.config/tooling/repo/lint_gates.toml'
            for path in normalized
        ),
        'ty_baseline': 'rules/lint/baselines/ty-baseline.json' in normalized,
    }
    flags['policy'] = flags['data']
    return flags


def _is_cli_script_path(path: str) -> bool:
    """Return True when path points to a scripts/tools Python file."""
    return path.startswith((f'{SCRIPTS_DIRNAME}/', f'{TOOLS_DIRNAME}/')) and path.endswith('.py')


def _is_cli_script_file(path: Path) -> bool:
    """Return True when path exists and is a file."""
    return path.exists() and path.is_file()


def _collect_cli_smoke_targets(root: Path, changed_files: Optional[List[str]]) -> List[str]:
    """Return changed CLI targets for smoke/completions checks."""
    if not changed_files:
        return []
    normalized = _normalize_changed(changed_files)
    targets: List[str] = []
    seen = set()
    cli_prefix = f'{PACKAGES_DIRNAME}/{CLI_PACKAGE}/'
    if any(path.startswith(cli_prefix) for path in normalized):
        package_target = f'{PACKAGES_DIRNAME}/{CLI_PACKAGE}'
        seen.add(package_target)
        targets.append(package_target)
    for path in normalized:
        if not _is_cli_script_path(path):
            continue
        full_path = (root / Path(path)).resolve()
        if not _is_cli_script_file(full_path):
            continue
        if not is_cli_script(full_path):
            continue
        if path in seen:
            continue
        seen.add(path)
        targets.append(path)
    return targets


def _has_missing_cli_scripts(root: Path, normalized: List[str]) -> bool:
    """Return whether changed-set contains removed CLI scripts."""
    for path in normalized:
        if not _is_cli_script_path(path):
            continue
        full_path = (root / Path(path)).resolve()
        if not full_path.exists():
            return True
    return False


def _resolve_cli_change_flags(root: Path, changed_files: Optional[List[str]]) -> Dict[str, bool]:
    """Derive CLI-specific flags for changed-only policy runs."""
    flags: Dict[str, bool] = {
        'cli_apps': False,
        'cli_inventory': False,
        'cli_completions': False,
        'cli_smoke': False,
    }
    if not changed_files:
        return flags
    normalized = _normalize_changed(changed_files)
    cli_tooling_changed = any(path in CLI_TOOLING_PATHS for path in normalized)
    cli_targets = _collect_cli_smoke_targets(root, changed_files)
    missing_cli_scripts = _has_missing_cli_scripts(root, normalized)
    cli_apps = bool(cli_targets) or missing_cli_scripts
    flags['cli_apps'] = cli_apps
    flags['cli_inventory'] = cli_apps or cli_tooling_changed
    flags['cli_completions'] = cli_apps or cli_tooling_changed
    flags['cli_smoke'] = bool(cli_targets)
    return flags
