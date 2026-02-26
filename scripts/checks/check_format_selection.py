#!/usr/bin/env python
"""Check format selection rules for conditional formats.

Exit codes:
  0: ok
  1: violations found
  2: usage error
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import Iterable
from typing import List
from typing import Set
from typing import Tuple

from di_effect_cli.output import emit_line
from scripts._shared._bootstrap import bootstrap_script
from scripts._shared._git_utils import git_ls_files
from scripts._shared._script_utils import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

ROOT_ALLOWED_FILES = {
    '.pre-commit-config.yaml',
    '.readthedocs.yml',
    'tox.ini',
}

YAML_PREFIXES = {'.config/', '.github/', 'rules/', 'tools/'}
XML_PREFIXES = {'.config/'}
INI_PREFIXES = {'.config/'}
TOOL_PREFIXES = {'.config/', '.github/', 'tools/'}

DISALLOWED_JSON = {
    '.config/ci/test-impact-map.json': 'Use .config/ci/test-impact-map.toml instead.',
    'examples/governance_and_quality/data_map_health_overrides.sample.json': (
        'Use examples/governance_and_quality/data_map_health_overrides.sample.toml instead.'
    ),
}

JSON_ALLOWED_FILES = {
    '.config/lint/markdown/mermaid.json',
    'packages/di-effect-data/src/di_effect_data/policy/registry.json',
    'resources/locks/release.lock.json',
    'resources/packs/examples/manifest.json',
    'resources/registry/resources.json',
    'rules/lint/baselines/pydoclint-baseline.json',
    'rules/lint/baselines/vale-baseline.json',
    'rules/lint/module_layout.schema.json',
    'tests/allure_categories.json',
    'tools/likec4/package.json',
    'tools/likec4/package-lock.json',
}

JSON_ALLOWED_PREFIXES = {
    'resources/schema/',
    'rules/lint/',
    'tests/snapshots/',
    'tools/likec4/',
}

EXT_ALLOWLIST: Dict[str, Set[str]] = {
    '.yaml': YAML_PREFIXES,
    '.yml': YAML_PREFIXES,
    '.xml': XML_PREFIXES,
    '.ini': INI_PREFIXES,
    '.cfg': INI_PREFIXES,
    '.json5': TOOL_PREFIXES,
    '.jsonc': TOOL_PREFIXES,
    '.hcl': TOOL_PREFIXES,
    '.cue': TOOL_PREFIXES,
    '.dhall': TOOL_PREFIXES,
    '.jsonnet': TOOL_PREFIXES,
    '.nickel': TOOL_PREFIXES,
    '.star': TOOL_PREFIXES,
    '.proto': TOOL_PREFIXES,
    '.avsc': TOOL_PREFIXES,
    '.avdl': TOOL_PREFIXES,
    '.fbs': TOOL_PREFIXES,
    '.capnp': TOOL_PREFIXES,
}

# ============================================================================
# Helpers
# ============================================================================


def _iter_candidates(root: Path) -> Iterable[Path]:
    suffixes = tuple(EXT_ALLOWLIST)
    pathspecs = [f'*{suffix}' for suffix in suffixes]
    return git_ls_files(root, pathspecs, include_untracked=True, suffixes=suffixes) or []


def _is_allowed(rel: str, ext: str) -> bool:
    if rel in ROOT_ALLOWED_FILES:
        return True
    prefixes = EXT_ALLOWLIST.get(ext)
    if not prefixes:
        return True
    return any(rel.startswith(prefix) for prefix in prefixes)


def _collect_extension_violations(root: Path) -> List[Tuple[str, str]]:
    violations: List[Tuple[str, str]] = []
    for path in _iter_candidates(root):
        try:
            rel = path.relative_to(root).as_posix()
        except ValueError:
            continue
        ext = path.suffix.lower()
        if ext not in EXT_ALLOWLIST:
            continue
        if not _is_allowed(rel, ext):
            violations.append((rel, ext))
    return violations


def _is_json_allowed(rel: str) -> bool:
    if rel in JSON_ALLOWED_FILES:
        return True
    return any(rel.startswith(prefix) for prefix in JSON_ALLOWED_PREFIXES)


def _collect_json_allowlist_violations(root: Path) -> List[str]:
    json_paths = (
        git_ls_files(
            root,
            ['*.json'],
            include_untracked=True,
            suffixes=('.json',),
        )
        or []
    )
    violations: List[str] = []
    for path in json_paths:
        try:
            rel = path.relative_to(root).as_posix()
        except ValueError:
            continue
        if rel in DISALLOWED_JSON:
            continue
        if not _is_json_allowed(rel):
            violations.append(rel)
    return violations


def _collect_json_violations(root: Path) -> List[Tuple[str, str]]:
    return [(rel, reason) for rel, reason in DISALLOWED_JSON.items() if (root / rel).exists()]


def _emit_allowed_prefixes() -> None:
    for ext, prefixes in sorted(EXT_ALLOWLIST.items()):
        prefix_list = ', '.join(sorted(prefixes)) if prefixes else '(none)'
        emit_line(f'- {ext}: {prefix_list}')


def _emit_allowed_root_files() -> None:
    for name in sorted(ROOT_ALLOWED_FILES):
        emit_line(f'- {name}')


def _emit_violations(
    violations: List[Tuple[str, str]],
    json_violations: List[Tuple[str, str]],
    json_allowlist_violations: List[str],
) -> int:
    if not violations and not json_violations and not json_allowlist_violations:
        emit_line('Format selection check passed.')
        return 0

    emit_line('Format selection violations (use TOML/JSON or tool-bound locations):')
    for rel, ext in sorted(violations):
        emit_line(f'- {rel} ({ext})')
    if json_violations:
        emit_line('')
        emit_line('JSON format violations (migrate to TOML):')
        for rel, reason in sorted(json_violations):
            emit_line(f'- {rel}: {reason}')
    if json_allowlist_violations:
        emit_line('')
        emit_line('JSON allowlist violations (move to TOML/YAML or approved location):')
        for rel in sorted(json_allowlist_violations):
            emit_line(f'- {rel}')
    emit_line('')
    emit_line('Allowed prefixes by extension:')
    _emit_allowed_prefixes()
    emit_line('')
    emit_line('Allowed root files:')
    _emit_allowed_root_files()
    emit_line('')
    emit_line('See docs/ssot/guides/reference/13_FORMAT_SELECTION_GUIDE.md for policy.')
    return 1


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    root = repo_root()
    violations = _collect_extension_violations(root)
    json_violations = _collect_json_violations(root)
    json_allowlist_violations = _collect_json_allowlist_violations(root)
    return _emit_violations(violations, json_violations, json_allowlist_violations)


if __name__ == '__main__':
    raise SystemExit(main())
