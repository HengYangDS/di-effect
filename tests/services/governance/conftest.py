"""Fixtures of the governance-chain service test: the Zitadel stack on loopback."""

# ============================================================================
# Imports
# ============================================================================

import secrets
import shutil
import tempfile
import time
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

import httpx
import pytest

from tests.services.conftest import _free_ports
from tests.services.conftest import _stack

# ============================================================================
# Test Data
# ============================================================================

ZITADEL_COMPOSE = "tools/governance/docker-compose.zitadel.yml"
ZITADEL_PORT = "DI_EFFECT_IT_ZITADEL_PORT"
ZITADEL_BOOTSTRAP = "DI_EFFECT_IT_ZITADEL_BOOTSTRAP"
ZITADEL_DB_PASSWORD = "DI_EFFECT_IT_ZITADEL_DB_PASSWORD"
ZITADEL_MASTERKEY = "DI_EFFECT_IT_ZITADEL_MASTERKEY"
ZITADEL_MASTERKEY_VALUE = "MasterkeyNeedsToHave32Characters"
ZITADEL_READY_S = 300


@dataclass(frozen=True)
class ZitadelStack:
    """The running Zitadel stack: its issuer URL and the first instance's admin token."""

    base: str
    pat: str


# ============================================================================
# Fixtures
# ============================================================================


@pytest.fixture(scope="session")
def zitadel(tmp_path_factory: pytest.TempPathFactory) -> Iterator[ZitadelStack]:
    """Start the Zitadel stack and yield its issuer URL and the admin token it wrote.

    The bootstrap directory sits in the system temporary directory with mode 0777, so the
    container's user can write the personal access token into it on a host whose pytest
    basetemp is private. The token is a throwaway credential of a loopback-only instance and
    other local users can read it until teardown removes the directory. The stack and the
    directory are removed at teardown.
    """
    bootstrap = Path(tempfile.mkdtemp(prefix="di-effect-zitadel-"))
    bootstrap.chmod(0o777)  # noqa: S103 - the container writes the admin token here
    try:
        values = _free_ports([ZITADEL_PORT])
        values[ZITADEL_BOOTSTRAP] = str(bootstrap)
        values[ZITADEL_DB_PASSWORD] = secrets.token_urlsafe(18)
        values[ZITADEL_MASTERKEY] = ZITADEL_MASTERKEY_VALUE
        with _stack(ZITADEL_COMPOSE, values, tmp_path_factory.mktemp("compose")):
            base = f"http://localhost:{values[ZITADEL_PORT]}"
            pat = _wait_for_zitadel(base, bootstrap / "admin.pat")
            yield ZitadelStack(base=base, pat=pat)
    finally:
        shutil.rmtree(bootstrap, ignore_errors=True)


def _wait_for_zitadel(base: str, pat_path: Path) -> str:
    """Wait for the readiness endpoint, the admin token file and the management API."""
    deadline = time.monotonic() + ZITADEL_READY_S
    last: object = None
    pat = ""
    while time.monotonic() < deadline:
        try:
            if pat_path.is_file():
                pat = pat_path.read_text(encoding="utf-8").strip()
            if pat and httpx.get(f"{base}/debug/ready", timeout=5).status_code == 200:
                response = httpx.post(
                    f"{base}/management/v1/projects/_search",
                    headers={"Authorization": f"Bearer {pat}"},
                    json={},
                    timeout=10,
                )
                if response.status_code == 200:
                    return pat
                last = response.status_code
        except (OSError, httpx.HTTPError) as error:
            last = error
        time.sleep(2)
    pytest.fail(f"{base} did not answer its management API within {ZITADEL_READY_S} s: {last}")
    raise AssertionError("unreachable")
