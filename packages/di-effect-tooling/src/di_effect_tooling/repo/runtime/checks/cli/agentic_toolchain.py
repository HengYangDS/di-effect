"""Agentic toolchain runtime contract check.

Responsibility: validate the Docker-first runtime contract for external agentic tools.
Usage: invoke via `di-effect repo check runtime agentic-toolchain`.
Boundary: reads tracked runtime files and contract tokens only; it does not modify toolchain state.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Sequence
from pathlib import Path

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.reporting.checks.root_issue_check import RootIssueCheck
from di_effect_tooling.repo.env.paths import TOOLS_ENV_EXAMPLE_REL
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.tool_stack.defaults import AGENTIC_COMPOSE_REL

# ============================================================================
# Types and Constants
# ============================================================================

CHECK_USAGE = build_command_plane_tool_text('repo.check.runtime.agentic-toolchain')
CHECK_DESCRIPTION = 'Validate the Docker-first runtime contract for external agentic tools.'
REQUIRED_OPENSPEC_VERSION = '1.6.0'
REQUIRED_FILES = (
    AGENTIC_COMPOSE_REL,
    'tools/agentic/README.md',
    'tools/agentic/Dockerfile',
    'docs/operations/blueprint/bp-002-local-first-pluggable-architecture.md',
    'docs/operations/blueprint/bp-004-implementation-program-and-residue-erasure.md',
    TOOLS_ENV_EXAMPLE_REL,
)
REQUIRED_DOCKERFILE_TOKENS = (
    'AS agentic-openspec',
    '@fission-ai/openspec',
    f'ARG OPENSPEC_VERSION={REQUIRED_OPENSPEC_VERSION}',
)
REQUIRED_DOCKER_STAGES = (
    'agentic-base',
    'agentic-openspec',
)
_FORBIDDEN_AGENT_TOOL_TOKEN_PARTS = (
    ('task', '-master-ai'),
    ('task', 'master:'),
)
FORBIDDEN_DOCKERFILE_TOKENS = (
    'tools/autonomy/bin',
    'entrypoint.sh',
    ''.join(_FORBIDDEN_AGENT_TOOL_TOKEN_PARTS[0]),
)
REQUIRED_COMPOSE_TOKENS = (
    'services:',
    'openspec:',
    'image: di-effect-agentic-openspec:local',
    'target: agentic-openspec',
)
REQUIRED_COMPOSE_SERVICES = ('openspec',)
FORBIDDEN_COMPOSE_TOKENS = (
    'AUTONOMY_REPO_ROOT',
    'DI_EFFECT_IN_DOCKER_GATE',
    ''.join(_FORBIDDEN_AGENT_TOOL_TOKEN_PARTS[1]),
    'gsd:',
)
REQUIRED_ENV_VALUES = (f'DI_EFFECT_AGENTIC_OPENSPEC_VERSION={REQUIRED_OPENSPEC_VERSION}',)

# ============================================================================
# Private Helpers
# ============================================================================


def _extract_docker_stages(dockerfile_text: str) -> Sequence[str]:
    stages: list[str] = []
    for line in dockerfile_text.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        upper = stripped.upper()
        if not upper.startswith('FROM '):
            continue
        marker = ' AS '
        marker_index = upper.find(marker)
        if marker_index < 0:
            continue
        stage = stripped[marker_index + len(marker) :].strip().split(maxsplit=1)[0]
        if stage:
            stages.append(stage)
    return tuple(stages)


def _extract_compose_services(compose_text: str) -> Sequence[str]:
    services: list[str] = []
    in_services_block = False
    for line in compose_text.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        if not in_services_block:
            if stripped == 'services:':
                in_services_block = True
            continue
        if not line.startswith('  '):
            break
        if line.startswith('    '):
            continue
        if not stripped.endswith(':'):
            continue
        services.append(stripped[:-1])
    return tuple(services)


def _collect_issues(root: Path, *, targets: Sequence[str] | None = None) -> list[str]:
    selected = tuple(targets or REQUIRED_FILES)

    issues: list[str] = [
        f'missing required file: {rel_path}'
        for rel_path in selected
        if not (root / rel_path).is_file()
    ]

    dockerfile_path = root / 'tools/agentic/Dockerfile'
    if dockerfile_path.is_file():
        dockerfile_text = read_text(dockerfile_path, encoding='utf-8')
        docker_stages = set(_extract_docker_stages(dockerfile_text))
        missing_docker_stages = sorted(set(REQUIRED_DOCKER_STAGES) - docker_stages)
        issues.extend(
            f'tools/agentic/Dockerfile missing required stage: {stage}'
            for stage in missing_docker_stages
        )
        unexpected_docker_stages = sorted(docker_stages - set(REQUIRED_DOCKER_STAGES))
        issues.extend(
            f'tools/agentic/Dockerfile contains unexpected stage: {stage}'
            for stage in unexpected_docker_stages
        )
        issues.extend(
            f'tools/agentic/Dockerfile missing required token: {token}'
            for token in REQUIRED_DOCKERFILE_TOKENS
            if token not in dockerfile_text
        )
        issues.extend(
            f'tools/agentic/Dockerfile contains forbidden token: {token}'
            for token in FORBIDDEN_DOCKERFILE_TOKENS
            if token in dockerfile_text
        )

    compose_path = root / AGENTIC_COMPOSE_REL
    if compose_path.is_file():
        compose_text = read_text(compose_path, encoding='utf-8')
        compose_services = set(_extract_compose_services(compose_text))
        missing_compose_services = sorted(set(REQUIRED_COMPOSE_SERVICES) - compose_services)
        issues.extend(
            f'{AGENTIC_COMPOSE_REL} missing required service: {service}'
            for service in missing_compose_services
        )
        unexpected_compose_services = sorted(compose_services - set(REQUIRED_COMPOSE_SERVICES))
        issues.extend(
            f'{AGENTIC_COMPOSE_REL} contains unexpected service: {service}'
            for service in unexpected_compose_services
        )
        issues.extend(
            f'{AGENTIC_COMPOSE_REL} missing token: {token}'
            for token in REQUIRED_COMPOSE_TOKENS
            if token not in compose_text
        )
        issues.extend(
            f'{AGENTIC_COMPOSE_REL} contains forbidden token: {token}'
            for token in FORBIDDEN_COMPOSE_TOKENS
            if token in compose_text
        )

    env_path = root / TOOLS_ENV_EXAMPLE_REL
    if env_path.is_file():
        env_text = read_text(env_path, encoding='utf-8')
        issues.extend(
            f'{TOOLS_ENV_EXAMPLE_REL} must set {value}'
            for value in REQUIRED_ENV_VALUES
            if value not in env_text
        )

    return issues


# ============================================================================
# Main
# ============================================================================

main = RootIssueCheck(
    'Agentic toolchain runtime contract',
    collect_issues=_collect_issues,
    hint=(
        'keep Dockerfile, compose service, env example, and runtime docs aligned with the '
        'Docker-first agentic toolchain contract'
    ),
    usage=CHECK_USAGE,
    description=CHECK_DESCRIPTION,
)
