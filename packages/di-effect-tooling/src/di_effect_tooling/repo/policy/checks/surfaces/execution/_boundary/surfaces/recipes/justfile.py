"""Justfile execution-boundary scanner.

Responsibility: validate Docker-first routing for governed justfile recipes.
Usage: import from execution-boundary orchestration or focused surface tests.
Boundary: justfile reads and policy validation only; no command execution.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from typing import List
from typing import Optional
from typing import Sequence

import di_effect_tooling.repo.policy.checks.surfaces.execution._boundary.policy.loading as boundary_policy
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.repo.justfile.parsing import parse_justfile_recipes

# ============================================================================
# Types and Constants
# ============================================================================

_HOST_PYTHON_RE = re.compile(r'^\s*@?\s*python(?:\s|$)')

# ============================================================================
# Public API
# ============================================================================


def collect_justfile_boundary_issues(root: Path) -> List[str]:
    """Validate Docker-first recipe routing in the tracked justfile."""
    justfile = root / boundary_policy.JUSTFILE_PATH
    if not justfile.is_file():
        return [f'missing justfile: {boundary_policy.JUSTFILE_PATH.as_posix()}']
    recipes = parse_justfile_recipes(read_text(justfile, encoding='utf-8'))

    issues = _collect_recipe_service_map_issues()
    for recipe in boundary_policy.DOCKER_REQUIRED_RECIPES:
        issues.extend(_collect_required_recipe_issues(recipe, recipes.get(recipe)))
    return issues


# ============================================================================
# Private Helpers
# ============================================================================


def _collect_recipe_service_map_issues() -> List[str]:
    issues: List[str] = []
    for mapped_recipe in boundary_policy.RECIPE_DOCKER_SERVICE_MAP:
        if mapped_recipe in boundary_policy.DOCKER_REQUIRED_RECIPES:
            continue
        issues.append(
            f'execution-boundary recipe service map references non-required recipe: {mapped_recipe}'
        )
    return issues


def _collect_required_recipe_issues(recipe: str, body: Optional[List[str]]) -> List[str]:
    if body is None:
        return [f'justfile recipe missing: {recipe}']
    commands = [line for line in body if line and not line.lstrip().startswith('#')]
    if not commands:
        return [f'justfile recipe has no commands: {recipe}']

    issues: List[str] = []
    if any(_HOST_PYTHON_RE.match(command) for command in commands):
        issues.append(f'justfile recipe uses host python directly: {recipe}')
    issues.extend(_collect_recipe_routing_issues(recipe, commands))
    return issues


def _collect_recipe_routing_issues(recipe: str, commands: Sequence[str]) -> List[str]:
    if not any(
        _uses_docker_gate(command) or _is_delegated_just_call(command) for command in commands
    ):
        return [f'justfile recipe not routed through docker/just delegation: {recipe}']

    expected_service = boundary_policy.RECIPE_DOCKER_SERVICE_MAP.get(
        recipe,
        boundary_policy.DOCKER_GATE_DEFAULT_SERVICE,
    )
    if expected_service not in boundary_policy.DOCKER_GATE_SERVICES:
        return [
            'execution-boundary recipe service map uses unknown service: '
            f'{recipe} -> {expected_service}'
        ]
    if any(_command_uses_expected_service(command, expected_service) for command in commands):
        return []
    return [
        f'justfile recipe not routed to expected docker service: {recipe} -> {expected_service}'
    ]


def _is_delegated_just_call(command: str) -> bool:
    return command.startswith('just ')


def _uses_docker_gate(command: str) -> bool:
    return (
        'docker-gate-up' in command or 'docker-gate-exec' in command or 'docker compose' in command
    )


def _command_uses_expected_service(command: str, expected_service: str) -> bool:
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
        return expected_service == boundary_policy.DOCKER_GATE_DEFAULT_SERVICE
    return explicit_service == expected_service
