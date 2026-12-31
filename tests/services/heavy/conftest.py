"""Session fixture of the heavy service tests: the OrbStack Kubernetes cluster."""

# ============================================================================
# Imports
# ============================================================================

import subprocess
import time
from collections.abc import Iterator
from pathlib import Path

import pytest

# ============================================================================
# Test Data
# ============================================================================

KUBERNETES_TEST = "test_the_team_provisions_apply_to_kubernetes"
KUBECTL_ENV = {
    "PATH": "/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin",
    "HOME": str(Path("~").expanduser()),
}


# ============================================================================
# Private Helpers
# ============================================================================


def _cluster_ready() -> bool:
    return (
        subprocess.run(
            ["kubectl", "get", "namespaces", "-o", "name"],
            capture_output=True,
            text=True,
            timeout=180,
            env=KUBECTL_ENV,
            check=False,
        ).returncode
        == 0
    )


def _orbctl(*args: str) -> None:
    subprocess.run(
        ["orbctl", *args],
        capture_output=True,
        text=True,
        timeout=300,
        env=KUBECTL_ENV,
        check=False,
    )


# ============================================================================
# Fixtures
# ============================================================================


@pytest.fixture(scope="session", autouse=True)
def kubernetes_cluster(request: pytest.FixtureRequest) -> Iterator[None]:
    """Start the OrbStack cluster before any stack when the Kubernetes test runs, stop it after.

    Starting or stopping the cluster restarts the Docker engine and stops running containers,
    so the fixture starts the cluster before the Docker stacks of the session are created and
    stops it after their teardown. A cluster that was already running is left as it was.
    """
    if not any(item.name == KUBERNETES_TEST for item in request.session.items):
        yield
        return
    if _cluster_ready():
        yield
        return
    _orbctl("start", "k8s")
    deadline = time.monotonic() + 240
    while time.monotonic() < deadline:
        if _cluster_ready():
            break
        time.sleep(3)
    else:
        _orbctl("stop", "k8s")
        pytest.fail("the OrbStack Kubernetes cluster did not answer within 240 s")
    try:
        yield
    finally:
        _orbctl("stop", "k8s")
