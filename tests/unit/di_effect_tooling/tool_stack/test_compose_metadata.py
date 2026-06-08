"""Tests for di_effect_tooling.repo.tool_stack.compose.identity."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.tool_stack.compose.identity as module

# ============================================================================
# Tests
# ============================================================================


def test_compose_declared_name_prefers_explicit_compose_name(tmp_path: Path) -> None:
    compose_path = tmp_path / 'tools' / 'demo' / 'docker-compose.demo.yml'
    compose_path.parent.mkdir(parents=True, exist_ok=True)
    compose_path.write_text(
        '# comment\n\nname: demo-stack\nservices:\n  app:\n    image: demo:latest\n',
        encoding='utf-8',
    )

    assert (
        module.compose_declared_name('tools/demo/docker-compose.demo.yml', root=tmp_path)
        == 'demo-stack'
    )


def test_compose_project_name_falls_back_when_compose_name_is_missing(tmp_path: Path) -> None:
    compose_path = tmp_path / 'tools' / 'demo' / 'docker-compose.demo.yml'
    compose_path.parent.mkdir(parents=True, exist_ok=True)
    compose_path.write_text(
        'services:\n  app:\n    image: demo:latest\n',
        encoding='utf-8',
    )

    assert (
        module.compose_project_name(
            'tools/demo/docker-compose.demo.yml',
            fallback='di-effect-demo',
            root=tmp_path,
        )
        == 'di-effect-demo'
    )


def test_compose_declared_images_preserves_order_and_dedupes(tmp_path: Path) -> None:
    compose_path = tmp_path / 'tools' / 'demo' / 'docker-compose.demo.yml'
    compose_path.parent.mkdir(parents=True, exist_ok=True)
    compose_path.write_text(
        'services:\n  app:\n    image: "demo:latest" # inline comment\n  worker:\n    image: demo:latest\n  cache:\n    image: \'redis:7\''
        '\n',
        encoding='utf-8',
    )

    assert module.compose_declared_images('tools/demo/docker-compose.demo.yml', root=tmp_path) == (
        'demo:latest',
        'redis:7',
    )


def test_autonomy_gate_image_uses_primary_compose_and_cross_checks_temporal(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    autonomy_compose = tmp_path / 'tools' / 'autonomy' / 'docker-compose.autonomy-dev.yml'
    temporal_compose = tmp_path / 'tools' / 'autonomy' / 'docker-compose.temporal.yml'
    autonomy_compose.parent.mkdir(parents=True, exist_ok=True)
    autonomy_compose.write_text(
        'name: di-effect-autonomy\nx-build:\n  image: demo-gate:local\n',
        encoding='utf-8',
    )
    temporal_compose.write_text(
        'name: di-effect-temporal\nservices:\n  db:\n    image: postgres:17\n  worker:\n    image: demo-gate:local'
        '\n',
        encoding='utf-8',
    )
    monkeypatch.setattr(
        module, 'AUTONOMY_COMPOSE_REL', 'tools/autonomy/docker-compose.autonomy-dev.yml'
    )
    monkeypatch.setattr(
        module, 'TEMPORAL_COMPOSE_REL', 'tools/autonomy/docker-compose.temporal.yml'
    )

    assert module.autonomy_gate_image(root=tmp_path) == 'demo-gate:local'


def test_autonomy_gate_image_rejects_primary_compose_with_multiple_images(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    autonomy_compose = tmp_path / 'tools' / 'autonomy' / 'docker-compose.autonomy-dev.yml'
    temporal_compose = tmp_path / 'tools' / 'autonomy' / 'docker-compose.temporal.yml'
    autonomy_compose.parent.mkdir(parents=True, exist_ok=True)
    autonomy_compose.write_text(
        'name: di-effect-autonomy\nservices:\n  gate-a:\n    image: demo-gate-a:local\n  gate-b:\n    image: demo-gate-b:local'
        '\n',
        encoding='utf-8',
    )
    temporal_compose.write_text(
        'name: di-effect-temporal\nservices:\n  worker:\n    image: demo-gate-a:local\n',
        encoding='utf-8',
    )
    monkeypatch.setattr(
        module, 'AUTONOMY_COMPOSE_REL', 'tools/autonomy/docker-compose.autonomy-dev.yml'
    )
    monkeypatch.setattr(
        module, 'TEMPORAL_COMPOSE_REL', 'tools/autonomy/docker-compose.temporal.yml'
    )

    with pytest.raises(RuntimeError, match='exactly one gate image'):
        module.autonomy_gate_image(root=tmp_path)
