"""Validate Docker-first runtime contract for external agentic tools."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Optional
from typing import Sequence

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.env import TOOLS_ENV_EXAMPLE_REL
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.repo.tool_stack_defaults import AGENTIC_COMPOSE_REL

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

REQUIRED_FILES = (
    AGENTIC_COMPOSE_REL,
    'tools/agentic/README.md',
    'tools/agentic/Dockerfile',
    'docs/planning/cutover/co-006-agentic-toolchain-runtime-stack.md',
    TOOLS_ENV_EXAMPLE_REL,
)

REQUIRED_DOCKERFILE_TOKENS = (
    'AS agentic-openspec',
    '@fission-ai/openspec',
)

REQUIRED_DOCKER_STAGES = (
    'agentic-base',
    'agentic-openspec',
)

FORBIDDEN_DOCKERFILE_TOKENS = (
    'tools/autonomy/scripts',
    'entrypoint.sh',
    'task-master-ai',
)

REQUIRED_COMPOSE_TOKENS = (
    'services:',
    'openspec:',
    'image: di-effect-agentic-openspec:local',
    'target: agentic-openspec',
)

REQUIRED_COMPOSE_SERVICES = (
    'openspec',
)

FORBIDDEN_COMPOSE_TOKENS = (
    'AUTONOMY_REPO_ROOT',
    'DI_EFFECT_IN_DOCKER_GATE',
    'taskmaster:',
    'gsd:',
)

REQUIRED_ENV_KEYS = (
    'DI_EFFECT_AGENTIC_OPENSPEC_VERSION=',
)

# ============================================================================
# Helpers
# ============================================================================


def _extract_docker_stages(dockerfile_text: str) -> Sequence[str]:
    """Extract named Docker build stages from a Dockerfile."""
    stages: List[str] = []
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
    """Extract top-level service names from docker-compose text."""
    services: List[str] = []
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


def _collect_issues(root: Path, *, targets: Optional[Sequence[str]] = None) -> List[str]:
    """Collect runtime contract issues."""
    selected = tuple(targets or REQUIRED_FILES)
    issues: List[str] = []

    for rel_path in selected:
        if not (root / rel_path).is_file():
            issues.append('missing required file: {0}'.format(rel_path))

    dockerfile_path = root / 'tools/agentic/Dockerfile'
    if dockerfile_path.is_file():
        dockerfile_text = read_text(dockerfile_path, encoding='utf-8-sig')
        docker_stages = set(_extract_docker_stages(dockerfile_text))
        missing_docker_stages = sorted(set(REQUIRED_DOCKER_STAGES) - docker_stages)
        for stage in missing_docker_stages:
            issues.append('tools/agentic/Dockerfile missing required stage: {0}'.format(stage))
        unexpected_docker_stages = sorted(docker_stages - set(REQUIRED_DOCKER_STAGES))
        for stage in unexpected_docker_stages:
            issues.append('tools/agentic/Dockerfile contains unexpected stage: {0}'.format(stage))
        for token in REQUIRED_DOCKERFILE_TOKENS:
            if token not in dockerfile_text:
                issues.append('tools/agentic/Dockerfile missing required token: {0}'.format(token))
        for token in FORBIDDEN_DOCKERFILE_TOKENS:
            if token in dockerfile_text:
                issues.append(
                    'tools/agentic/Dockerfile contains forbidden token: {0}'.format(token)
                )

    compose_path = root / AGENTIC_COMPOSE_REL
    if compose_path.is_file():
        compose_text = read_text(compose_path, encoding='utf-8-sig')
        compose_services = set(_extract_compose_services(compose_text))
        missing_compose_services = sorted(set(REQUIRED_COMPOSE_SERVICES) - compose_services)
        for service in missing_compose_services:
            issues.append(
                '{0} missing required service: {1}'.format(
                    AGENTIC_COMPOSE_REL,
                    service
                )
            )
        unexpected_compose_services = sorted(compose_services - set(REQUIRED_COMPOSE_SERVICES))
        for service in unexpected_compose_services:
            issues.append(
                '{0} contains unexpected service: {1}'.format(
                    AGENTIC_COMPOSE_REL,
                    service
                )
            )
        for token in REQUIRED_COMPOSE_TOKENS:
            if token not in compose_text:
                issues.append(
                    '{0} missing token: {1}'.format(
                        AGENTIC_COMPOSE_REL,
                        token
                    )
                )
        for token in FORBIDDEN_COMPOSE_TOKENS:
            if token in compose_text:
                issues.append(
                    '{0} contains forbidden token: {1}'.format(
                        AGENTIC_COMPOSE_REL,
                        token
                    )
                )

    env_path = root / TOOLS_ENV_EXAMPLE_REL
    if env_path.is_file():
        env_text = read_text(env_path, encoding='utf-8-sig')
        for key in REQUIRED_ENV_KEYS:
            if key not in env_text:
                issues.append(
                    '{0} missing key: {1}'.format(TOOLS_ENV_EXAMPLE_REL, key.rstrip('='))
                )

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
        emit_line('Agentic toolchain runtime contract violations:')
        for issue in issues:
            emit_line('- {0}'.format(issue))
        return 1
    emit_line('Agentic toolchain runtime contract check passed.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
