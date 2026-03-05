"""Check GitHub/GitLab CI template logic consistency."""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from typing import Dict
from typing import List
from typing import Tuple

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
TEMPLATE_PATHS: Dict[str, Path] = {
    'github': Path('.config/ci/github-actions.yml.template'),
    'gitlab': Path('.config/ci/gitlab-ci.yml.template'),
}
SHARED_REQUIRED_TOKENS = (
    'DI_EFFECT_POLICY_MODE',
    'DI_EFFECT_POLICY_CHANGED_ONLY',
    'DI_EFFECT_POLICY_DOCS_CHANGED_ONLY',
    'python -m scripts.run.run_policy --mode',
    'python -m scripts.checks.check_cross_platform_compat --report-path var/reports/compliance/cross-platform-compat.json',
    'python -m scripts.maintenance.discover_refactor_opportunities',
    'python -m scripts.maintenance.discover_skill_opportunities',
    'var/artifacts/refactor',
    'var/artifacts/skills',
    'python -m pre_commit run --all-files --hook-stage manual --color always',
    'python -m pre_commit run gitleaks --all-files --hook-stage manual --color always',
    'python -m scripts.run.run_doc_checks',
    'python -m scripts.run.run_architecture_graphs',
    'python -m scripts.run.run_tests',
    'python -m scripts.run.run_benchmarks',
    'python -m scripts.benchmarks.compare --fail',
)

# ============================================================================
# Helpers
# ============================================================================


def _load_templates(root: Path) -> Tuple[Dict[str, str], List[str]]:
    """Load template text content and collect load issues."""
    contents: Dict[str, str] = {}
    issues: List[str] = []
    for provider, rel_path in TEMPLATE_PATHS.items():
        full_path = root / rel_path
        if not full_path.is_file():
            issues.append(f'Missing CI template: {rel_path.as_posix()}')
            continue
        try:
            contents[provider] = read_text(full_path, encoding='utf-8-sig')
        except OSError as exc:
            issues.append(f'Failed to read template {rel_path.as_posix()}: {exc}')
    return contents, issues


def _collect_issues(root: Path) -> List[str]:
    """Collect template consistency issues."""
    contents, issues = _load_templates(root)
    if issues:
        return issues

    for token in SHARED_REQUIRED_TOKENS:
        missing = [
            provider for provider, content in sorted(contents.items()) if token not in content
        ]
        if missing:
            joined = ', '.join(missing)
            issues.append(f'Missing shared CI token in {joined}: "{token}"')
    return issues


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    root = repo_root()
    issues = _collect_issues(root)
    if issues:
        emit_line('CI template consistency issues detected:', file=sys.stderr)
        for issue in issues:
            emit_line(f'- {issue}', file=sys.stderr)
        return 1
    emit_line('CI template consistency check passed.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
