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
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

REQUIRED_FILES = (
    'tools/agentic/docker-compose.agentic-tools.yml',
    'tools/agentic/README.md',
    'tools/agentic/Dockerfile',
    'docs/ssot/planning/02/08_AGENTIC_TOOLCHAIN_RUNTIME_STACK.md',
    '.config/env/tools/.env.tools.example',
)

REQUIRED_DOCKERFILE_TOKENS = (
    'AS agentic-openspec',
    'AS agentic-taskmaster',
    'AS agentic-speckitty',
    'AS agentic-specfact',
    'AS agentic-gsd',
    '@fission-ai/openspec',
    'task-master-ai',
    'spec-kitty-cli',
)

FORBIDDEN_DOCKERFILE_TOKENS = (
    'tools/autonomy/scripts',
    'entrypoint.sh',
)

REQUIRED_COMPOSE_TOKENS = (
    'services:',
    'openspec:',
    'taskmaster:',
    'speckitty:',
    'specfact:',
    'gsd:',
    'image: di-effect-agentic-openspec:local',
    'image: di-effect-agentic-taskmaster:local',
    'image: di-effect-agentic-speckitty:local',
    'image: di-effect-agentic-specfact:local',
    'image: di-effect-agentic-gsd:local',
    'target: agentic-openspec',
    'target: agentic-taskmaster',
    'target: agentic-speckitty',
    'target: agentic-specfact',
    'target: agentic-gsd',
)

FORBIDDEN_COMPOSE_TOKENS = (
    'AUTONOMY_REPO_ROOT',
    'DI_EFFECT_IN_DOCKER_GATE',
)

REQUIRED_ENV_KEYS = (
    'DI_EFFECT_AGENTIC_OPENSPEC_VERSION=',
    'DI_EFFECT_AGENTIC_TASKMASTER_VERSION=',
    'DI_EFFECT_AGENTIC_SPEC_KITTY_VERSION=',
    'DI_EFFECT_SPECFACT_PIP_REF=',
    'DI_EFFECT_SPECFACT_REQUIRED=',
    'DI_EFFECT_GSD_PIP_REF=',
    'DI_EFFECT_GSD_REQUIRED=',
)

# ============================================================================
# Helpers
# ============================================================================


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
        for token in REQUIRED_DOCKERFILE_TOKENS:
            if token not in dockerfile_text:
                issues.append('tools/agentic/Dockerfile missing required token: {0}'.format(token))
        for token in FORBIDDEN_DOCKERFILE_TOKENS:
            if token in dockerfile_text:
                issues.append(
                    'tools/agentic/Dockerfile contains forbidden token: {0}'.format(token)
                )

    compose_path = root / 'tools/agentic/docker-compose.agentic-tools.yml'
    if compose_path.is_file():
        compose_text = read_text(compose_path, encoding='utf-8-sig')
        for token in REQUIRED_COMPOSE_TOKENS:
            if token not in compose_text:
                issues.append(
                    'tools/agentic/docker-compose.agentic-tools.yml missing token: {0}'.format(
                        token
                    )
                )
        for token in FORBIDDEN_COMPOSE_TOKENS:
            if token in compose_text:
                issues.append(
                    'tools/agentic/docker-compose.agentic-tools.yml contains forbidden token: {0}'.format(
                        token
                    )
                )

    env_path = root / '.config/env/tools/.env.tools.example'
    if env_path.is_file():
        env_text = read_text(env_path, encoding='utf-8-sig')
        for key in REQUIRED_ENV_KEYS:
            if key not in env_text:
                issues.append(
                    '.config/env/tools/.env.tools.example missing key: {0}'.format(key.rstrip('='))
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
