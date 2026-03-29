"""Check GitHub/GitLab CI template logic consistency."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import List
from typing import Tuple

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.check_reporting import emit_check_failure_report
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.ci_template_consistency_policy import (
    CI_TEMPLATE_CONSISTENCY_GITHUB_TEMPLATE_PATH,
)
from di_effect_tooling.repo.ci_template_consistency_policy import (
    CI_TEMPLATE_CONSISTENCY_GITLAB_TEMPLATE_PATH,
)
from di_effect_tooling.repo.ci_template_consistency_policy import (
    CI_TEMPLATE_CONSISTENCY_SHARED_REQUIRED_TOKENS,
)
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
TEMPLATE_PATHS: Dict[str, Path] = {
    'github': Path(CI_TEMPLATE_CONSISTENCY_GITHUB_TEMPLATE_PATH),
    'gitlab': Path(CI_TEMPLATE_CONSISTENCY_GITLAB_TEMPLATE_PATH),
}
SHARED_REQUIRED_TOKENS = CI_TEMPLATE_CONSISTENCY_SHARED_REQUIRED_TOKENS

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
        emit_check_failure_report(
            'CI template consistency',
            rows=[('Templates', len(TEMPLATE_PATHS))],
            issues=issues,
            hint='keep GitHub and GitLab CI templates aligned on shared required governance tokens',
        )
        return 1
    emit_check_success('CI template consistency')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
