"""Check the canonical package deployment/build/install contract surfaces."""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Pattern
from typing import Sequence
from typing import Tuple

from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.packaging.requirements import parse_requirement_name
from di_effect_tooling.cli.check_reporting import emit_check_failure_report
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.dev_requirements import collect_dev_requirements
from di_effect_tooling.repo.package_artifact_defaults import PACKAGE_ARTIFACTS_ROOT
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
CHECK_TITLE = 'Package deployment contract'
REQUIRED_BUILD_FRONTEND = 'build'
TARGET_PATHS = (
    'packages/di-effect-tooling/docs/runbook-registry.md',
    'docs/operations/release/README.md',
    'docs/operations/release/gitlab-release-guide.md',
    'docs/operations/release/release-notes-v030.md',
)
FORBIDDEN_PATTERNS_BY_PATH: Dict[str, Tuple[Tuple[Pattern[str], str], ...]] = {
    'packages/di-effect-tooling/docs/runbook-registry.md': (
        (re.compile(r'packages/.+/dist/'), 'legacy package dist/ artifact path'),
        (re.compile(r'git\+[^\s`]+#subdirectory=packages/'), 'git subdirectory package install'),
    ),
    'docs/operations/release/gitlab-release-guide.md': (
        (re.compile(r'packages/.+/dist/'), 'legacy package dist/ artifact path'),
        (re.compile(r'git\+[^\s`]+#subdirectory=packages/'), 'git subdirectory package install'),
        (re.compile(r'pip install -e packages/'), 'editable package install in release surface'),
    ),
    'docs/operations/release/release-notes-v030.md': (
        (re.compile(r'packages/.+/dist/'), 'legacy package dist/ artifact path'),
        (re.compile(r'git\+[^\s`]+#subdirectory=packages/'), 'git subdirectory package install'),
        (re.compile(r'pip install -e packages/'), 'editable package install in release surface'),
    ),
}
REQUIRED_TOKENS_BY_PATH: Dict[str, Tuple[str, ...]] = {
    'packages/di-effect-tooling/docs/runbook-registry.md': (
        'python -m scripts.run.run_package_build',
        PACKAGE_ARTIFACTS_ROOT,
    ),
    'docs/operations/release/README.md': (
        'scripts.run.run_package_build',
        PACKAGE_ARTIFACTS_ROOT,
    ),
    'docs/operations/release/gitlab-release-guide.md': (
        'python -m scripts.run.run_package_build',
        PACKAGE_ARTIFACTS_ROOT,
        'build_manifest.json',
    ),
    'docs/operations/release/release-notes-v030.md': (PACKAGE_ARTIFACTS_ROOT,),
}

# ============================================================================
# Helpers
# ============================================================================


def _check_build_frontend_requirement(root: Path) -> List[str]:
    """Return issues for missing package build frontend wiring."""
    try:
        requirements = collect_dev_requirements(root)
    except (TypeError, ValueError) as exc:
        return [str(exc)]

    names = {
        parse_requirement_name(requirement)
        for requirement in requirements
        if parse_requirement_name(requirement)
    }
    if REQUIRED_BUILD_FRONTEND in names:
        return []
    return [
        'pyproject.toml: missing canonical dev requirement for package build front-end `{0}`'.format(
            REQUIRED_BUILD_FRONTEND
        )
    ]


def _scan_target_file(root: Path, rel_path: str) -> List[str]:
    """Scan one contract target file for required and forbidden deployment terms."""
    path = root / rel_path
    if not path.is_file():
        return ['missing target file: {0}'.format(rel_path)]

    issues: List[str] = []
    text = read_text(path, encoding='utf-8')
    for token in REQUIRED_TOKENS_BY_PATH.get(rel_path, ()):
        if token in text:
            continue
        issues.append('{0}: missing required contract token {1!r}'.format(rel_path, token))
    for pattern, label in FORBIDDEN_PATTERNS_BY_PATH.get(rel_path, ()):
        if pattern.search(text):
            issues.append('{0}: forbidden deployment surface {1}'.format(rel_path, label))
    return issues


def _collect_issues(root: Path) -> List[str]:
    """Collect package deployment contract issues from code and docs surfaces."""
    issues = _check_build_frontend_requirement(root)
    for rel_path in TARGET_PATHS:
        issues.extend(_scan_target_file(root, rel_path))
    return issues


# ============================================================================
# Main
# ============================================================================


def main(argv: Optional[Sequence[str]] = None) -> int:
    """CLI entrypoint."""
    _ = argv
    root = repo_root()
    issues = _collect_issues(root)
    if issues:
        emit_check_failure_report(
            CHECK_TITLE,
            issues=issues,
            hint=(
                'keep package build/install/release surfaces aligned on '
                '"python -m scripts.run.run_package_build" and '
                '"var/artifacts/packages/"'
            ),
        )
        return 1
    emit_check_success(CHECK_TITLE)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
