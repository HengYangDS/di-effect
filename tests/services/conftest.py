"""Fixtures of the service tests: the repository's Compose stacks on free host ports.

Every stack runs as a Compose project of its own, named for this run, so that two runs on one
machine cannot collide. A stack that does not become healthy fails the tests that ask for it;
nothing here skips and nothing falls back to a double.
"""

# ============================================================================
# Imports
# ============================================================================

import contextlib
import socket
import uuid
from collections.abc import Iterable
from collections.abc import Iterator
from collections.abc import Mapping
from pathlib import Path

import pytest
from testcontainers.compose import DockerCompose

from di_effect_stdlib.config.loaders.formats.dotenv import load_env_file_fallback

# ============================================================================
# Test Data
# ============================================================================

ROOT = Path(__file__).resolve().parents[2]
HEAVY_TESTS = Path(__file__).resolve().parent / "heavy"
INTEGRATION_COMPOSE = "tools/integration/docker-compose.integration.yml"
INTEGRATION_ENV = "tools/integration/integration.env"
LINEAGE_COMPOSE = "tools/lineage/docker-compose.marquez.yml"
MARQUEZ_PORT = "DI_EFFECT_IT_MARQUEZ_PORT"

# ============================================================================
# Private Helpers
# ============================================================================


def _free_ports(names: Iterable[str]) -> dict[str, str]:
    """Return one free loopback TCP port for each name."""
    with contextlib.ExitStack() as stack:
        sockets = {name: stack.enter_context(socket.socket()) for name in names}
        for sock in sockets.values():
            sock.bind(("127.0.0.1", 0))
        return {name: str(sock.getsockname()[1]) for name, sock in sockets.items()}


@contextlib.contextmanager
def _stack(
    compose_file: str,
    values: Mapping[str, str],
    run_dir: Path,
    *,
    env_file: str | None = None,
    profiles: list[str] | None = None,
) -> Iterator[None]:
    """Run one Compose file as a project of this run, with ``values`` in the environment.

    Compose lets the calling environment win over an env file, so the exported values are the
    ones the services publish and the tests connect to. The project name travels in an env file
    of its own, because each stack needs a different one. Leaving the context removes the
    project's containers, volumes and network, also when the start or a test failed.
    """
    project = f"di-effect-services-{uuid.uuid4().hex[:8]}"
    project_env = run_dir / f"{project}.env"
    project_env.write_text(f"COMPOSE_PROJECT_NAME={project}\n", encoding="utf-8")
    env_files = [*([env_file] if env_file else []), str(project_env)]
    with pytest.MonkeyPatch.context() as patch:
        patch.delenv("COMPOSE_PROJECT_NAME", raising=False)
        for name, value in values.items():
            patch.setenv(name, value)
        with DockerCompose(
            ROOT, compose_file_name=compose_file, env_file=env_files, profiles=profiles
        ):
            yield


# ============================================================================
# Fixtures
# ============================================================================


@pytest.fixture(scope="session")
def integration_stack(
    request: pytest.FixtureRequest, tmp_path_factory: pytest.TempPathFactory
) -> Iterator[Mapping[str, str]]:
    """Start the integration stack and yield its ``DI_EFFECT_IT_*`` values.

    The values are the stack's env file with a free host port for every ``*_PORT`` name; they
    are exported for the session. DolphinDB (profile ``heavy``) starts only when a collected
    test lies under ``heavy/``.
    """
    values = load_env_file_fallback(str(ROOT / INTEGRATION_ENV))
    values.update(_free_ports(name for name in values if name.endswith("_PORT")))
    heavy = any(item.path.is_relative_to(HEAVY_TESTS) for item in request.session.items)
    with _stack(
        INTEGRATION_COMPOSE,
        values,
        tmp_path_factory.mktemp("compose"),
        env_file=INTEGRATION_ENV,
        profiles=["heavy"] if heavy else None,
    ):
        yield values


@pytest.fixture(scope="session")
def marquez_url(tmp_path_factory: pytest.TempPathFactory) -> Iterator[str]:
    """Start the lineage stack and yield the base URL of the Marquez API."""
    values = _free_ports([MARQUEZ_PORT])
    with _stack(LINEAGE_COMPOSE, values, tmp_path_factory.mktemp("compose")):
        yield f"http://127.0.0.1:{values[MARQUEZ_PORT]}"
