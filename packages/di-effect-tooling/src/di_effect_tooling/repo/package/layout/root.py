"""Package root-layout scan helpers.

Responsibility: scan tracked package layout surfaces for root-level layout violations.
Usage: import from package-owned CLI surfaces and deployment preflight checks.
Boundary: package-layout validation only; policy loading and root-guidance rules live in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Optional
from typing import Set
from typing import Tuple

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.repo.package.inventory.loading import collect_package_records_strict
from di_effect_tooling.repo.package.layout.guidance import collect_packages_root_guidance_issues
from di_effect_tooling.repo.package.layout.policy import load_package_data_layout_policy
from di_effect_tooling.repo.package.release_history import PACKAGE_RELEASE_HISTORY_CHANGELOG_PATH
from di_effect_tooling.repo.package.release_history import (
    PACKAGE_RELEASE_HISTORY_FORBIDDEN_ROOT_FILE_STEMS,
)
from di_effect_tooling.repo.package.release_history import package_root_release_history_requirements
from di_effect_tooling.repo.package.release_history_root import (
    PACKAGE_ROOT_README_MISSING_RELEASE_HISTORY_MESSAGE,
)
from di_effect_tooling.repo.package.release_history_root import PACKAGE_ROOT_RELEASE_HISTORY_HINT
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

CHECK_TITLE = 'Package root layout'
PACKAGE_ROOT_LAYOUT_HINT = f'{PACKAGE_ROOT_RELEASE_HISTORY_HINT}, and do not create same-name flat module/package shadow pairs under package src trees'

# ============================================================================
# Public API
# ============================================================================


def collect_package_root_layout_issues(root: Optional[Path] = None) -> List[str]:
    """Return package-root layout issues."""
    base = root or repo_root()
    policy = load_package_data_layout_policy(base if root is not None else None)
    issues = collect_packages_root_guidance_issues(base)
    for package in collect_package_records_strict(base):
        issues.extend(
            _collect_forbidden_root_file_issues(
                package.directory,
                base,
                forbidden_root_files=policy.forbidden_root_files,
                forbidden_root_file_stems=policy.forbidden_root_file_stems,
            )
        )
        issues.extend(
            _collect_readme_release_history_issues(
                package.directory,
                base,
            )
        )
        issues.extend(
            _collect_shadow_pair_issues(
                package.module_path,
                base,
                python_module_suffixes=policy.python_module_suffixes,
            )
        )
    return sorted(issues)


# ============================================================================
# Private Helpers
# ============================================================================


def _collect_forbidden_root_file_issues(
    package_dir: Path,
    base: Path,
    *,
    forbidden_root_files: Tuple[str, ...],
    forbidden_root_file_stems: Tuple[str, ...],
) -> List[str]:
    issues: List[str] = []
    seen_rel_paths: Set[str] = set()
    if not package_dir.is_dir():
        return issues
    forbidden_names = {token.casefold() for token in forbidden_root_files if token.strip()}
    forbidden_stems = {token.casefold() for token in forbidden_root_file_stems if token.strip()}
    for candidate in sorted(package_dir.iterdir(), key=lambda item: item.name.casefold()):
        if not candidate.is_file():
            continue
        matches_forbidden_name = candidate.name.casefold() in forbidden_names
        matches_forbidden_stem = candidate.stem.casefold() in forbidden_stems
        if not matches_forbidden_name and not matches_forbidden_stem:
            continue
        rel = candidate.relative_to(base).as_posix()
        normalized_rel = rel.casefold()
        if normalized_rel in seen_rel_paths:
            continue
        seen_rel_paths.add(normalized_rel)
        issues.append(_render_forbidden_root_file_issue(candidate.name, rel))
    return issues


def _collect_readme_release_history_issues(
    package_dir: Path,
    base: Path,
) -> List[str]:
    readme_path = package_dir / 'README.md'
    rel = readme_path.relative_to(base).as_posix()
    if not readme_path.is_file():
        return [f'{rel}: {PACKAGE_ROOT_README_MISSING_RELEASE_HISTORY_MESSAGE}']
    try:
        payload = read_text(readme_path, encoding='utf-8')
    except UnicodeDecodeError:
        return [f'{rel}: package root README must be UTF-8 text']

    issues: List[str] = []
    matched_lines: List[str] = []
    for target, canonical_line in package_root_release_history_requirements():
        if canonical_line in payload:
            matched_lines.append(canonical_line)
            continue
        if target in payload:
            issues.append(
                f'{rel}: package README must include canonical release-history line {canonical_line!r}'
            )
            continue
        issues.append(f'{rel}: package README must link to {target}')

    if len(matched_lines) > 1 and not _lines_appear_in_order(payload, matched_lines):
        issues.append(
            f'{rel}: package README must list canonical release-history lines in changelog-then-hub order'
        )
    return issues


def _collect_shadow_pair_issues(
    module_root: Path,
    base: Path,
    *,
    python_module_suffixes: Tuple[str, ...],
) -> List[str]:
    issues: List[str] = []
    seen_pairs: Set[Tuple[str, str]] = set()
    if not module_root.is_dir():
        return issues
    suffixes = {token.casefold() for token in python_module_suffixes if token.strip()}
    if not suffixes:
        return issues
    directories = [module_root]
    directories.extend(sorted(path for path in module_root.rglob('*') if path.is_dir()))
    for directory in directories:
        files = {
            candidate.stem.casefold(): candidate
            for candidate in directory.iterdir()
            if candidate.is_file() and candidate.suffix.casefold() in suffixes
        }
        packages = {
            candidate.name.casefold(): candidate / '__init__.py'
            for candidate in directory.iterdir()
            if candidate.is_dir() and (candidate / '__init__.py').is_file()
        }
        for token in sorted(set(files).intersection(packages)):
            module_path = files[token]
            package_init_path = packages[token]
            rel_module = module_path.relative_to(base).as_posix()
            rel_package = package_init_path.relative_to(base).as_posix()
            pair = (rel_module.casefold(), rel_package.casefold())
            if pair in seen_pairs:
                continue
            seen_pairs.add(pair)
            issues.append(_render_shadow_pair_issue(rel_module, rel_package))
    return issues


def _render_forbidden_root_file_issue(filename: str, rel_path: str) -> str:
    release_history_stems = {
        token.casefold() for token in PACKAGE_RELEASE_HISTORY_FORBIDDEN_ROOT_FILE_STEMS
    }
    if Path(filename).stem.casefold() in release_history_stems:
        return f'{rel_path}: package release history must live in {PACKAGE_RELEASE_HISTORY_CHANGELOG_PATH}'
    return f'{rel_path}: forbidden package-root file {filename}'


def _render_shadow_pair_issue(module_rel_path: str, package_init_rel_path: str) -> str:
    return (
        f'{module_rel_path}: same-name flat module/package shadow pair with {package_init_rel_path}; delete the flat module and '
        'keep the semantic package boundary only'
    )


def _lines_appear_in_order(text: str, lines: List[str]) -> bool:
    position = -1
    for line in lines:
        current = text.find(line)
        if current <= position:
            return False
        position = current
    return True
