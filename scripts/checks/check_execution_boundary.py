"""Validate host-vs-Docker execution boundary enforcement."""

# ============================================================================
# Imports
# ============================================================================

import re
import sys
from pathlib import Path
from typing import Dict
from typing import List
from typing import Sequence
from typing import Tuple

from di_effect_compat.toml import tomllib
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

JUSTFILE_PATH = Path('justfile')
PRE_COMMIT_HOOK_PATH = Path('.githooks/pre-commit')
PRE_PUSH_HOOK_PATH = Path('.githooks/pre-push')
CI_PIPELINE_PATH = Path('scripts/run/run_ci_pipeline.py')
UNATTENDED_GIT_POLICY_PATH = Path('.config/tooling/agents/git.unattended.toml')

DOCKER_REQUIRED_RECIPES = (
    'policy',
    'lint',
    'type-check',
    'ty-check',
    'format',
    'format-check',
    'precommit-fast',
    'precommit-all',
    'ci',
    'ci-fast',
    'ci-strict',
    'ci-autofix',
    'ci-autopilot-detect',
    'ci-autopilot-sync',
    'gitleaks',
    'cross-platform-check',
    'cross-platform-fix',
    'ci-prepare-github',
    'ci-prepare-gitlab',
    'ci-templates-check',
    'ci-templates-consistency',
    'collab-health',
    'collab-autofix',
    'autonomous-daily',
    'autonomous-weekly',
    'refactor-opportunities',
    'refactor-opportunities-sync',
    'test',
    'test-fast',
    'test-changed',
    'test-changed-fast',
    'test-unit',
    'test-integration',
    'test-e2e',
    'test-property',
    'test-allure',
    'matrix',
    'tox-matrix-docker',
    'tox-matrix-docker-args',
    'test-benchmark',
    'benchmark-baseline',
    'benchmark-compare',
    'docs',
    'doc-checks-fast',
    'examples',
    'data-platform',
    'agentic-quick',
    'agentic-standard',
    'agentic-hardening',
    'markdown-compact-metrics-check',
    'markdown-compact-metrics-fix',
    'style-opportunities',
    'style-opportunities-apply',
    'ci-emulators-check',
    'ci-emulators',
    'ci-emulators-github',
    'ci-emulators-gitlab',
    'ci-emulators-matrix',
    'ci-emulators-github-matrix',
    'ci-emulators-gitlab-matrix',
    'act',
    'act-args',
    'gitlab-ci-local',
    'gitlab-ci-local-args',
)

_RECIPE_RE = re.compile(r'^([A-Za-z0-9][A-Za-z0-9_-]*)(?:\s+[^:]*)?:\s*$')
_HOST_PYTHON_RE = re.compile(r'^\s*@?\s*python(?:\s|$)')

_UNATTENDED_POLICY_EXPECTED = {
    'branch_strategy': 'task',
    'auto_include_unrelated': True,
    'auto_include_untracked': True,
    'auto_commit': True,
    'auto_push': False,
}


# ============================================================================
# Helpers
# ============================================================================


def _parse_justfile_recipes(text: str) -> Dict[str, List[str]]:
    """Parse justfile recipes into a name->body-lines mapping."""
    recipes: Dict[str, List[str]] = {}
    current_name = ''
    for line in text.splitlines():
        match = _RECIPE_RE.match(line)
        if match is not None:
            current_name = match.group(1)
            recipes.setdefault(current_name, [])
            continue
        if not current_name:
            continue
        if line.startswith(' ') or line.startswith('\t'):
            recipes[current_name].append(line)
            continue
        current_name = ''
    return recipes


def _command_lines(lines: Sequence[str]) -> List[str]:
    """Return normalized command lines from recipe body."""
    commands: List[str] = []
    for line in lines:
        stripped = line.strip()
        if not stripped or stripped.startswith('#'):
            continue
        commands.append(stripped)
    return commands


def _is_delegated_just_call(command: str) -> bool:
    """Return True when command delegates to another just recipe."""
    return command.startswith('just ')


def _uses_docker_gate(command: str) -> bool:
    """Return True when command executes via docker gate."""
    return (
        'docker-gate-up' in command
        or 'docker-gate-exec' in command
        or 'docker compose' in command
    )


def _check_justfile_boundary(root: Path) -> List[str]:
    """Validate Docker-first recipe boundary in justfile."""
    justfile = root / JUSTFILE_PATH
    if not justfile.is_file():
        return [f'missing justfile: {JUSTFILE_PATH.as_posix()}']
    content = read_text(justfile, encoding='utf-8-sig')
    recipes = _parse_justfile_recipes(content)

    issues: List[str] = []
    for recipe in DOCKER_REQUIRED_RECIPES:
        body = recipes.get(recipe)
        if body is None:
            issues.append(f'justfile recipe missing: {recipe}')
            continue
        commands = _command_lines(body)
        if not commands:
            issues.append(f'justfile recipe has no commands: {recipe}')
            continue
        if any(_HOST_PYTHON_RE.match(command) for command in commands):
            issues.append(f'justfile recipe uses host python directly: {recipe}')
        if not any(_uses_docker_gate(command) or _is_delegated_just_call(command) for command in commands):
            issues.append(f'justfile recipe not routed through docker/just delegation: {recipe}')
    return issues


def _check_hook_boundary(root: Path) -> List[str]:
    """Validate pre-commit/pre-push docker-boundary markers."""
    issues: List[str] = []
    pre_commit = root / PRE_COMMIT_HOOK_PATH
    pre_push = root / PRE_PUSH_HOOK_PATH
    if not pre_commit.is_file():
        issues.append(f'missing hook: {PRE_COMMIT_HOOK_PATH.as_posix()}')
    else:
        content = read_text(pre_commit, encoding='utf-8-sig')
        required = (
            'DOCKER_GATE_SERVICE',
            '_ensure_docker_gate',
            'DI_EFFECT_ALLOW_HOST_GATES',
            '_run_with_index_lock_retry',
        )
        for token in required:
            if token not in content:
                issues.append(f'pre-commit missing marker: {token}')
    if not pre_push.is_file():
        issues.append(f'missing hook: {PRE_PUSH_HOOK_PATH.as_posix()}')
    else:
        content = read_text(pre_push, encoding='utf-8-sig')
        required = (
            'DOCKER_GATE_SERVICE',
            '_ensure_docker_gate',
            'DI_EFFECT_PRE_PUSH_STRICT',
            '--check-hosted-templates',
        )
        for token in required:
            if token not in content:
                issues.append(f'pre-push missing marker: {token}')
    return issues


def _check_ci_pipeline_boundary(root: Path) -> List[str]:
    """Validate CI pipeline local Docker-gate enforcement markers."""
    path = root / CI_PIPELINE_PATH
    if not path.is_file():
        return [f'missing script: {CI_PIPELINE_PATH.as_posix()}']
    content = read_text(path, encoding='utf-8-sig')
    required = (
        '_enforce_docker_gate_policy',
        'DI_EFFECT_ALLOW_HOST_GATES',
        'DI_EFFECT_IN_DOCKER_GATE',
        'Local CI pipeline must run inside Docker gate.',
    )
    issues: List[str] = []
    for token in required:
        if token not in content:
            issues.append(f'run_ci_pipeline missing marker: {token}')
    return issues


def _check_unattended_git_policy(root: Path) -> List[str]:
    """Validate unattended agent git policy for branch/auto-include discipline."""
    path = root / UNATTENDED_GIT_POLICY_PATH
    if not path.is_file():
        return [f'missing unattended git policy: {UNATTENDED_GIT_POLICY_PATH.as_posix()}']
    try:
        payload = tomllib.loads(read_text(path, encoding='utf-8-sig'))
    except Exception as exc:  # noqa: BLE001
        return [f'failed to parse unattended git policy: {exc}']
    if not isinstance(payload, dict):
        return ['unattended git policy must be a TOML object']
    issues: List[str] = []
    for key, expected in _UNATTENDED_POLICY_EXPECTED.items():
        actual = payload.get(key)
        if actual != expected:
            issues.append(f'unattended git policy mismatch: {key}={actual!r}, expected {expected!r}')
    return issues


def _collect_issues(root: Path) -> List[str]:
    """Collect all execution-boundary issues."""
    issues: List[str] = []
    issues.extend(_check_justfile_boundary(root))
    issues.extend(_check_hook_boundary(root))
    issues.extend(_check_ci_pipeline_boundary(root))
    issues.extend(_check_unattended_git_policy(root))
    return issues


# ============================================================================
# Main
# ============================================================================


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entrypoint."""
    _ = argv
    root = repo_root()
    issues = _collect_issues(root)
    if issues:
        emit_line('Execution boundary violations:')
        for issue in issues:
            emit_line(f'- {issue}')
        return 1
    emit_line('Execution boundary check passed.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
