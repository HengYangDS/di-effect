"""Service test of the three team provisions applied from one policy list."""

# ============================================================================
# Imports
# ============================================================================

import base64
import contextlib
import json
import subprocess
from collections.abc import Mapping
from typing import Protocol
from typing import cast

import httpx

from di_effect_adapters.database.dolphindb.sessions.factory import create_dolphindb_session
from di_effect_governance.catalog.openmetadata import openmetadata_client
from di_effect_governance.policy.declaration import PolicyList
from di_effect_governance.policy.declaration import PolicyRule
from di_effect_governance.policy.dolphindb_provisioning import apply_dolphindb_groups
from di_effect_governance.policy.kubernetes_provisioning import apply_kubernetes_namespaces
from di_effect_governance.policy.native_owners import KUBERNETES_TEAM_ANNOTATION
from di_effect_governance.policy.native_owners import dolphindb_group_grants
from di_effect_governance.policy.native_owners import kubernetes_namespaces
from di_effect_governance.policy.native_owners import openmetadata_teams
from di_effect_governance.policy.openmetadata_provisioning import apply_openmetadata_teams
from tests.services.heavy.conftest import KUBECTL_ENV

# ============================================================================
# Test Data
# ============================================================================

TEAM = "Quant Team"
NATIVE_NAME = "di-team-quant-team"
RESOURCE = "dfs://governance_e2e/pt"
POLICY_VERSION = "2026-12-31.e2e"
ADMIN_EMAIL = "admin@open-metadata.org"
ADMIN_PASSWORD = "admin"  # noqa: S105 - the default of the throwaway server the fixture starts


# ============================================================================
# Private Helpers
# ============================================================================


class _RawSession(Protocol):
    """The DolphinDB client methods the provisioner and the cleanup call."""

    def run(self, script: str) -> object: ...

    def close(self) -> None: ...


class _Kubectl:
    """Kubectl runner that applies one manifest from standard input."""

    def apply(self, manifest: str) -> str:
        process = subprocess.run(
            ["kubectl", "apply", "-f", "-"],
            input=manifest,
            capture_output=True,
            text=True,
            timeout=120,
            env=KUBECTL_ENV,
            check=False,
        )
        if process.returncode != 0:
            raise RuntimeError(process.stderr.strip())
        return process.stdout


def _kubectl(*args: str, stdin: str | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["kubectl", *args],
        input=stdin,
        capture_output=True,
        text=True,
        timeout=180,
        env=KUBECTL_ENV,
        check=False,
    )


def _policy() -> PolicyList:
    return PolicyList(
        version=POLICY_VERSION,
        rules=(
            PolicyRule(
                rule_id="quant-reads-bars",
                subject="agent:research",
                team=TEAM,
                actions=("read",),
                resource=RESOURCE,
            ),
        ),
    )


# ============================================================================
# Tests
# ============================================================================


def test_the_team_provisions_apply_to_dolphindb_and_openmetadata(
    integration_stack: Mapping[str, str], openmetadata_url: str
) -> None:
    policy = _policy()
    with httpx.Client(base_url=f"{openmetadata_url}/api", timeout=60) as anonymous:
        login = anonymous.post(
            "/v1/users/login",
            json={
                "email": ADMIN_EMAIL,
                "password": base64.b64encode(ADMIN_PASSWORD.encode()).decode(),
            },
        )
        assert login.status_code == 200, login.text[:300]
        token = login.json()["accessToken"]
    endpoint = f"127.0.0.1:{integration_stack['DI_EFFECT_IT_DOLPHINDB_PORT']}"
    dolphin = cast(
        "_RawSession",
        create_dolphindb_session(
            endpoint,
            user=integration_stack["DI_EFFECT_IT_DOLPHINDB_USER"],
            password=integration_stack["DI_EFFECT_IT_DOLPHINDB_PASSWORD"],
        ),
    )
    try:
        dolphin.run(
            f'db = database("{RESOURCE.rsplit("/", 1)[0]}", VALUE, 1 2); '
            't = table(1 2 as id); db.createPartitionedTable(t, "pt", "id").append!(t)'
        )
        groups = dolphindb_group_grants(policy)
        first = apply_dolphindb_groups(dolphin, groups)
        assert first.created == (NATIVE_NAME,)
        assert [(grant.privilege, grant.resource) for grant in first.granted] == [
            ("TABLE_READ", RESOURCE)
        ]
        second = apply_dolphindb_groups(dolphin, groups)
        assert (second.created, second.existing) == ((), (NATIVE_NAME,))

        with openmetadata_client(openmetadata_url, token) as client:
            try:
                teams = openmetadata_teams(policy)
                first = apply_openmetadata_teams(client, teams)
                assert first.created == (NATIVE_NAME,)
                second = apply_openmetadata_teams(client, teams)
                assert (second.created, second.existing) == ((), (NATIVE_NAME,))
                team = client.get(f"/v1/teams/name/{NATIVE_NAME}").json()
                assert team["displayName"] == TEAM
                assert team["teamType"] == "Group"
            finally:
                with contextlib.suppress(Exception):
                    client.delete(f"/v1/teams/name/{NATIVE_NAME}", params={"hardDelete": "true"})
    finally:
        with contextlib.suppress(Exception):
            dolphin.run(f'dropDatabase("{RESOURCE.rsplit("/", 1)[0]}")')
        with contextlib.suppress(Exception):
            dolphin.run(f'deleteGroup("{NATIVE_NAME}")')
        with contextlib.suppress(Exception):
            dolphin.close()


def test_the_team_provisions_apply_to_kubernetes() -> None:
    try:
        manifests = kubernetes_namespaces(_policy())
        first = apply_kubernetes_namespaces(_Kubectl(), manifests)
        assert first.created == (NATIVE_NAME,)
        second = apply_kubernetes_namespaces(_Kubectl(), manifests)
        assert (second.created, second.unchanged) == ((), (NATIVE_NAME,))
        annotation = _kubectl(
            "get", "namespace", NATIVE_NAME, "-o", "jsonpath={.metadata.annotations}"
        )
        assert json.loads(annotation.stdout)[KUBERNETES_TEAM_ANNOTATION] == TEAM
    finally:
        _kubectl("delete", "namespace", NATIVE_NAME, "--ignore-not-found")
