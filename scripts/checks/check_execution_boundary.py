"""Validate host-vs-Docker execution boundary enforcement."""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence

from di_effect_compat.toml import tomllib
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.execution_boundary_policy import CI_PIPELINE_PATH
from di_effect_tooling.repo.execution_boundary_policy import CI_PIPELINE_REQUIRED_MARKERS
from di_effect_tooling.repo.execution_boundary_policy import DOCKER_GATE_DEFAULT_SERVICE
from di_effect_tooling.repo.execution_boundary_policy import DOCKER_GATE_SERVICES
from di_effect_tooling.repo.execution_boundary_policy import DOCKER_REQUIRED_RECIPES
from di_effect_tooling.repo.execution_boundary_policy import JUSTFILE_PATH
from di_effect_tooling.repo.execution_boundary_policy import PRE_COMMIT_HOOK_PATH
from di_effect_tooling.repo.execution_boundary_policy import PRE_COMMIT_REQUIRED_MARKERS
from di_effect_tooling.repo.execution_boundary_policy import PRE_PUSH_HOOK_PATH
from di_effect_tooling.repo.execution_boundary_policy import PRE_PUSH_REQUIRED_MARKERS
from di_effect_tooling.repo.execution_boundary_policy import RECIPE_DOCKER_SERVICE_MAP
from di_effect_tooling.repo.execution_boundary_policy import UNATTENDED_GIT_POLICY_PATH
from di_effect_tooling.repo.execution_boundary_policy import UNATTENDED_POLICY_EXPECTED
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

_ = bootstrap_script(Path(__file__))

_RECIPE_RE = re.compile(r'^([A-Za-z0-9][A-Za-z0-9_-]*)(?:\s+[^:]*)?:\s*$')
_HOST_PYTHON_RE = re.compile(r'^\s*@?\s*python(?:\s|$)')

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
        if line.startswith((' ', '\t')):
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
        'docker-gate-up' in command or 'docker-gate-exec' in command or 'docker compose' in command
    )


def _command_uses_expected_service(command: str, expected_service: str) -> bool:
    """Return True when command targets the expected docker service.

    Args:
        command (str): Normalized recipe command line.
        expected_service (str): Expected docker gate service.

    Returns:
        bool: True when service routing is explicit and matches expectation.
    """
    normalized = command.replace('"', "'")
    if 'docker compose' in normalized:
        return expected_service in normalized

    explicit_service: Optional[str] = None
    named_match = re.search(r"service='([^']+)'", normalized)
    if named_match is not None:
        explicit_service = named_match.group(1)
    else:
        positional_match = re.search(r'\bdocker-gate-(?:up|exec)\s+([^\s]+)', normalized)
        if positional_match is not None:
            candidate = positional_match.group(1).strip("'")
            if candidate and not candidate.startswith('args='):
                explicit_service = candidate

    if explicit_service is None:
        return expected_service == DOCKER_GATE_DEFAULT_SERVICE
    return explicit_service == expected_service


def _check_justfile_boundary(root: Path) -> List[str]:
    """Validate Docker-first recipe boundary in justfile."""
    justfile = root / JUSTFILE_PATH
    if not justfile.is_file():
        return [f'missing justfile: {JUSTFILE_PATH.as_posix()}']
    content = read_text(justfile, encoding='utf-8-sig')
    recipes = _parse_justfile_recipes(content)

    issues: List[str] = []
    for mapped_recipe in RECIPE_DOCKER_SERVICE_MAP:
        if mapped_recipe not in DOCKER_REQUIRED_RECIPES:
            issues.append(
                f'execution-boundary recipe service map references non-required recipe: {mapped_recipe}'
            )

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
        if not any(
            _uses_docker_gate(command) or _is_delegated_just_call(command) for command in commands
        ):
            issues.append(f'justfile recipe not routed through docker/just delegation: {recipe}')
            continue
        expected_service = RECIPE_DOCKER_SERVICE_MAP.get(recipe, DOCKER_GATE_DEFAULT_SERVICE)
        if expected_service not in DOCKER_GATE_SERVICES:
            issues.append(
                f'execution-boundary recipe service map uses unknown service: {recipe} -> {expected_service}'
            )
            continue
        if not any(
            _command_uses_expected_service(command, expected_service) for command in commands
        ):
            issues.append(
                'justfile recipe not routed to expected docker service: '
                f'{recipe} -> {expected_service}'
            )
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
        for token in PRE_COMMIT_REQUIRED_MARKERS:
            if token not in content:
                issues.append(f'pre-commit missing marker: {token}')
    if not pre_push.is_file():
        issues.append(f'missing hook: {PRE_PUSH_HOOK_PATH.as_posix()}')
    else:
        content = read_text(pre_push, encoding='utf-8-sig')
        for token in PRE_PUSH_REQUIRED_MARKERS:
            if token not in content:
                issues.append(f'pre-push missing marker: {token}')
    return issues


def _check_ci_pipeline_boundary(root: Path) -> List[str]:
    """Validate CI pipeline local Docker-gate enforcement markers."""
    path = root / CI_PIPELINE_PATH
    if not path.is_file():
        return [f'missing script: {CI_PIPELINE_PATH.as_posix()}']
    content = read_text(path, encoding='utf-8-sig')
    issues: List[str] = []
    for token in CI_PIPELINE_REQUIRED_MARKERS:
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
    for key, expected in UNATTENDED_POLICY_EXPECTED.items():
        actual = payload.get(key)
        if actual != expected:
            issues.append(
                f'unattended git policy mismatch: {key}={actual!r}, expected {expected!r}'
            )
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


def main(argv: Optional[Sequence[str]] = None) -> int:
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
