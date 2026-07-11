"""Tests for the agentic OpenSpec runtime supply contract."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.repo.runtime.checks.cli.agentic_toolchain as agentic_toolchain
from di_effect_tooling.repo.runtime.paths.root import resolve_repo_root

# ============================================================================
# Tests
# ============================================================================


def test_agentic_openspec_supply_is_exactly_pinned_to_1_6_0() -> None:
    root = resolve_repo_root(__file__)

    assert agentic_toolchain.REQUIRED_OPENSPEC_VERSION == '1.6.0'
    assert 'ARG OPENSPEC_VERSION=1.6.0' in (root / 'tools/agentic/Dockerfile').read_text(
        encoding='utf-8'
    )
    assert 'DI_EFFECT_AGENTIC_OPENSPEC_VERSION=1.6.0' in (
        root / '.config/env/tools/.env.tools.example'
    ).read_text(encoding='utf-8')
    assert agentic_toolchain._collect_issues(root) == []  # noqa: SLF001


def test_agentic_toolchain_reports_stale_openspec_environment_pin(tmp_path: Path) -> None:
    dockerfile = tmp_path / 'tools/agentic/Dockerfile'
    dockerfile.parent.mkdir(parents=True)
    dockerfile.write_text(
        'FROM python:3.12-slim AS agentic-base\n'
        'FROM agentic-base AS agentic-openspec\n'
        'ARG OPENSPEC_VERSION=1.6.0\n'
        'RUN npm install --global "@fission-ai/openspec@${OPENSPEC_VERSION}"\n',
        encoding='utf-8',
    )
    compose = tmp_path / 'tools/agentic/docker-compose.agentic-tools.yml'
    compose.write_text(
        'services:\n'
        '  openspec:\n'
        '    image: di-effect-agentic-openspec:local\n'
        '    build:\n'
        '      target: agentic-openspec\n',
        encoding='utf-8',
    )
    (tmp_path / 'tools/agentic/README.md').write_text('OpenSpec\n', encoding='utf-8')
    env = tmp_path / '.config/env/tools/.env.tools.example'
    env.parent.mkdir(parents=True)
    env.write_text('DI_EFFECT_AGENTIC_OPENSPEC_VERSION=1.4.1\n', encoding='utf-8')
    for path in (
        'docs/operations/blueprint/bp-002-local-first-pluggable-architecture.md',
        'docs/operations/blueprint/bp-004-implementation-program-and-residue-erasure.md',
    ):
        target = tmp_path / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text('current\n', encoding='utf-8')

    assert agentic_toolchain._collect_issues(tmp_path) == [  # noqa: SLF001
        '.config/env/tools/.env.tools.example must set DI_EFFECT_AGENTIC_OPENSPEC_VERSION=1.6.0'
    ]
