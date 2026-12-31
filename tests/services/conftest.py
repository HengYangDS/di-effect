"""Fixtures of the service tests: the repository's Compose stacks on free host ports.

Every stack runs as a Compose project of its own, named for this run, so that two runs on one
machine cannot collide. A stack that does not become healthy fails the tests that ask for it;
nothing here skips and nothing falls back to a double.
"""

# ============================================================================
# Imports
# ============================================================================

import contextlib
import datetime as dt
import json
import secrets
import shutil
import socket
import ssl
import tempfile
import time
import urllib.error
import urllib.request
import uuid
from collections.abc import Iterable
from collections.abc import Iterator
from collections.abc import Mapping
from dataclasses import dataclass
from ipaddress import IPv4Address
from pathlib import Path

import httpx
import pytest
from cryptography import x509
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID
from testcontainers.compose import DockerCompose

from di_effect_stdlib.config.loaders.formats.dotenv import load_env_file
from tests.unit.di_effect_governance.test_gateway_edge import AUDIENCE
from tests.unit.di_effect_governance.test_gateway_edge import _key
from tests.unit.di_effect_governance.test_gateway_edge import _policy
from tests.unit.di_effect_governance.test_gateway_edge import _Provider
from tests.unit.di_effect_governance.test_gateway_edge import _token

# ============================================================================
# Test Data
# ============================================================================

ROOT = Path(__file__).resolve().parents[2]
HEAVY_TESTS = Path(__file__).resolve().parent / "heavy"
INTEGRATION_COMPOSE = "tools/integration/docker-compose.integration.yml"
INTEGRATION_ENV = "tools/integration/integration.env"
OPENMETADATA_COMPOSE = "tools/openmetadata/docker-compose.openmetadata.yml"
OPENMETADATA_PORT = "DI_EFFECT_IT_OPENMETADATA_PORT"
OPENMETADATA_DB_ROOT_PASSWORD = "DI_EFFECT_IT_OPENMETADATA_DB_ROOT_PASSWORD"
OPENMETADATA_READY_S = 300
COLLECTOR_COMPOSE = "tools/observability/docker-compose.collector.yml"
COLLECTOR_PORT = "DI_EFFECT_IT_COLLECTOR_PORT"
COLLECTOR_HEALTH_PORT = "DI_EFFECT_IT_COLLECTOR_HEALTH_PORT"
COLLECTOR_OUTPUT = "DI_EFFECT_IT_COLLECTOR_OUTPUT"
COLLECTOR_READY_S = 60
GATEWAY_COMPOSE = "tools/gateway/docker-compose.gateway.yml"
GATEWAY_PORT = "DI_EFFECT_IT_GATEWAY_PORT"
GATEWAY_CONFIG = "DI_EFFECT_IT_GATEWAY_CONFIG"
GATEWAY_ISSUER = "DI_EFFECT_IT_GATEWAY_ISSUER"
GATEWAY_AUDIENCE = "DI_EFFECT_IT_GATEWAY_AUDIENCE"
GATEWAY_READY_S = 120


@dataclass(frozen=True)
class GatewayStack:
    """The running gateway stack over TLS: URL, signed bearer token, certificate and container."""

    url: str
    bearer: str
    certificate: Path
    user: str
    entrypoint: tuple[str, ...]
    published_host_ips: tuple[str, ...]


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
    build: bool = False,
) -> Iterator[DockerCompose]:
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
            ROOT,
            compose_file_name=compose_file,
            env_file=env_files,
            profiles=profiles,
            build=build,
        ) as compose:
            yield compose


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
    values = load_env_file(str(ROOT / INTEGRATION_ENV))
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
def openmetadata_url(tmp_path_factory: pytest.TempPathFactory) -> Iterator[str]:
    """Start the OpenMetadata stack and yield the server's base URL once its API answers.

    The database's root password is generated for the run and lives only in the environment of
    the Compose project.
    """
    values = _free_ports([OPENMETADATA_PORT])
    values[OPENMETADATA_DB_ROOT_PASSWORD] = secrets.token_urlsafe(18)
    with _stack(OPENMETADATA_COMPOSE, values, tmp_path_factory.mktemp("compose")):
        url = f"http://127.0.0.1:{values[OPENMETADATA_PORT]}"
        _wait_for(f"{url}/api/v1/system/version", OPENMETADATA_READY_S)
        yield url


@pytest.fixture(scope="session")
def collector(tmp_path_factory: pytest.TempPathFactory) -> Iterator[tuple[str, Path]]:
    """Start the Collector and yield its OTLP/HTTP base URL and the file it writes.

    The output directory is created for this run and opened to the image's user, which is not the
    user who runs the tests.
    """
    output = tmp_path_factory.mktemp("collector")
    output.chmod(0o777)  # noqa: S103 - the Collector runs as another user and writes here
    values = _free_ports([COLLECTOR_PORT, COLLECTOR_HEALTH_PORT])
    values[COLLECTOR_OUTPUT] = str(output)
    with _stack(COLLECTOR_COMPOSE, values, tmp_path_factory.mktemp("compose")):
        _wait_for(f"http://127.0.0.1:{values[COLLECTOR_HEALTH_PORT]}/", COLLECTOR_READY_S)
        yield f"http://127.0.0.1:{values[COLLECTOR_PORT]}", output / "telemetry.jsonl"


@pytest.fixture(scope="session")
def gateway(tmp_path_factory: pytest.TempPathFactory) -> Iterator[GatewayStack]:
    """Build and start the gateway stack over TLS and yield its URL and a signed token.

    The configuration directory sits in the system temporary directory with mode 0755, so the
    container's user 10001 can traverse it on a host whose pytest basetemp is private. It holds
    a self-signed certificate, its key and a policy list; the stub provider binds every interface
    and advertises ``host.docker.internal`` so the container fetches its discovery document and
    key set through the host gateway.
    """
    config = Path(tempfile.mkdtemp(prefix="di-effect-gateway-"))
    config.chmod(0o755)
    try:
        cert, _key_path = _self_signed(config)
        (config / "policy.json").write_text(json.dumps(_policy().to_payload()), encoding="utf-8")
        (config / "policy.json").chmod(0o644)
        private, jwk = _key("key-1")
        provider = _Provider(host="0.0.0.0", advertised_host="host.docker.internal")  # noqa: S104
        provider.keys = [jwk]
        try:
            values = _free_ports([GATEWAY_PORT])
            values[GATEWAY_CONFIG] = str(config)
            values[GATEWAY_ISSUER] = provider.base
            values[GATEWAY_AUDIENCE] = AUDIENCE
            with _stack(
                GATEWAY_COMPOSE, values, tmp_path_factory.mktemp("compose"), build=True
            ) as compose:
                url = f"https://127.0.0.1:{values[GATEWAY_PORT]}"
                _wait_for_https(url, cert, GATEWAY_READY_S)
                info = compose.get_container("gateway").get_container_info()
                assert info is not None
                assert info.Config is not None
                assert info.HostConfig is not None
                bindings = (info.HostConfig.PortBindings or {}).get("8443/tcp") or []
                bearer = "Bearer " + _token(private, "key-1", provider.base)
                yield GatewayStack(
                    url=url,
                    bearer=bearer,
                    certificate=cert,
                    user=info.Config.User or "",
                    entrypoint=tuple(info.Config.Entrypoint or ()),
                    published_host_ips=tuple(binding.HostIp or "" for binding in bindings),
                )
        finally:
            provider.close()
    finally:
        shutil.rmtree(config, ignore_errors=True)


def _self_signed(tmp_path: Path) -> tuple[Path, Path]:
    """Write a self-signed certificate for 127.0.0.1 and its key into ``tmp_path``.

    Both files get mode 0644 because the container's user 10001 reads them through the mount.
    """
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "localhost")])
    now = dt.datetime.now(dt.UTC)
    cert = (
        x509.CertificateBuilder()
        .subject_name(name)
        .issuer_name(name)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - dt.timedelta(minutes=1))
        .not_valid_after(now + dt.timedelta(days=1))
        .add_extension(
            x509.SubjectAlternativeName(
                [x509.DNSName("localhost"), x509.IPAddress(IPv4Address("127.0.0.1"))]
            ),
            critical=False,
        )
        .sign(key, hashes.SHA256())
    )
    cert_path = tmp_path / "cert.pem"
    key_path = tmp_path / "key.pem"
    cert_path.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    key_path.write_bytes(
        key.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.PKCS8,
            serialization.NoEncryption(),
        )
    )
    cert_path.chmod(0o644)
    key_path.chmod(0o644)
    return cert_path, key_path


def _wait_for_https(url: str, certificate: Path, seconds: float) -> None:
    """Return once `url` answers 401 over TLS; fail when it does not within `seconds`."""
    context = ssl.create_default_context(cafile=str(certificate))
    deadline = time.monotonic() + seconds
    last: object = None
    while time.monotonic() < deadline:
        try:
            urllib.request.urlopen(url + "/tables?purpose=research", timeout=10, context=context)
        except urllib.error.HTTPError as error:
            last = error.code
            error.close()
            if error.code == 401:
                return
        except (OSError, urllib.error.URLError) as error:
            last = error
        time.sleep(2)
    pytest.fail(f"{url} did not answer 401 over TLS within {seconds} s; last answer: {last}")


def _wait_for(url: str, seconds: float) -> None:
    """Return once `url` answers 200; fail the fixture when it does not within `seconds`."""
    deadline = time.monotonic() + seconds
    last: object = None
    while time.monotonic() < deadline:
        try:
            response = httpx.get(url, timeout=10)
        except httpx.HTTPError as error:
            last = error
        else:
            if response.status_code == httpx.codes.OK:
                return
            last = response.status_code
        time.sleep(2)
    pytest.fail(f"{url} did not answer within {seconds} s; last answer: {last}")
