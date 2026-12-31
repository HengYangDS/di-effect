"""Service test of the governance chain: Zitadel, claims webhook, gateway and audit store."""

# ============================================================================
# Imports
# ============================================================================

import base64
import json
import ssl
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler
from http.server import ThreadingHTTPServer
from pathlib import Path

import httpx
import pytest

from di_effect_governance.identity.zitadel_actions import action_claims_response
from di_effect_governance.identity.zitadel_actions import verify_action_signature
from di_effect_governance.policy.audit_store import AuditStore
from di_effect_governance.policy.declaration import PolicyList
from di_effect_governance.policy.declaration import PolicyRule
from di_effect_governance.policy.zitadel_configuration import ZitadelApp
from di_effect_governance.policy.zitadel_configuration import ZitadelExecution
from di_effect_governance.policy.zitadel_configuration import ZitadelTarget
from di_effect_governance.policy.zitadel_configuration import apply_zitadel_configuration
from tests.services.conftest import _self_signed
from tests.services.conftest import _wait_for_https
from tests.services.governance.conftest import ZitadelStack

# ============================================================================
# Test Data
# ============================================================================

ORGANIZATION = "di-governance-e2e"
PROJECT = "di-governance"
APP = "gateway"
TARGET = "claims"
FUNCTION = "preaccesstoken"
KIND_CLAIM = "urn:di-effect:principal_kind"
TEAM_CLAIM = "urn:zitadel:iam:user:resourceowner:id"
POLICY_VERSION = "2026-12-31.e2e"
ALLOWED_TABLE = "curated.bars"
DENIED_TABLE = "curated.secret"
PURPOSE = "research"
TABLES = f"/tables?purpose={PURPOSE}&candidate={ALLOWED_TABLE}&candidate={DENIED_TABLE}"


# ============================================================================
# Private Helpers
# ============================================================================


def _decode_jwt(token: str) -> dict[str, object]:
    part = token.split(".")[1]
    part += "=" * (-len(part) % 4)
    decoded = json.loads(base64.urlsafe_b64decode(part))
    assert isinstance(decoded, dict)
    return decoded


class _Webhook:
    """Actions v2 claims endpoint that verifies the Zitadel signature before answering."""

    def __init__(self) -> None:
        self.signing_key = ""
        self.calls: list[str] = []
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self) -> None:
                length = int(self.headers.get("Content-Length", 0))
                body = self.rfile.read(length)
                payload = json.loads(body or b"{}")
                try:
                    verify_action_signature(
                        body,
                        self.headers.get("Zitadel-Signature", ""),
                        outer.signing_key,
                        now=time.time(),
                    )
                except Exception:  # noqa: BLE001 - any refusal answers 401
                    self.send_response(401)
                    self.send_header("Content-Length", "0")
                    self.end_headers()
                    return
                outer.calls.append(str(payload.get("function", "")))
                out = json.dumps(action_claims_response(payload)).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(out)))
                self.end_headers()
                self.wfile.write(out)

            def log_message(self, format: str, *args: object) -> None:  # noqa: A002, ARG002
                return None

        self.server = ThreadingHTTPServer(("0.0.0.0", 0), Handler)  # noqa: S104 - reached from the container
        self.port = self.server.server_address[1]
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def close(self) -> None:
        self.server.shutdown()
        self.server.server_close()


def _call(
    listening: str,
    method: str,
    path: str,
    context: ssl.SSLContext,
    token: str | None = None,
    body: dict[str, object] | None = None,
) -> tuple[int, dict[str, object]]:
    headers = {"Content-Type": "application/json"}
    if token is not None:
        headers["Authorization"] = f"Bearer {token}"
    data = None if body is None else json.dumps(body).encode()
    request = urllib.request.Request(listening + path, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(request, timeout=10, context=context) as response:
            return response.status, json.loads(response.read())
    except urllib.error.HTTPError as error:
        text = error.read()
        error.close()
        return error.code, json.loads(text or b"{}")


def _start_gateway(
    *, issuer: str, audience: str, policy: Path, cert: Path, key: Path, audit: Path
) -> tuple[subprocess.Popen[str], str]:
    process = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "di_effect_governance.policy.gateway_http.service",
            "--issuer",
            issuer,
            "--audience",
            audience,
            "--policy",
            str(policy),
            "--host",
            "127.0.0.1",
            "--port",
            "0",
            "--workers",
            "2",
            "--tls-cert",
            str(cert),
            "--tls-key",
            str(key),
            "--audit-db",
            str(audit),
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    assert process.stdout is not None
    line = process.stdout.readline()
    try:
        listening = json.loads(line)["listening"]
    except ValueError, KeyError, TypeError:
        process.terminate()
        process.wait(timeout=10)
        assert process.stderr is not None
        pytest.fail(
            f"the gateway service printed no listening line: {line!r} {process.stderr.read()[:500]}"
        )
    return process, listening


# ============================================================================
# Tests
# ============================================================================


def test_the_gateway_serves_a_zitadel_token_over_tls_and_records_audit_rows(
    zitadel: ZitadelStack, tmp_path: Path
) -> None:
    webhook = _Webhook()
    process: subprocess.Popen[str] | None = None
    try:
        with httpx.Client(
            base_url=zitadel.base,
            headers={"Authorization": f"Bearer {zitadel.pat}"},
            timeout=30,
        ) as admin:
            configuration = apply_zitadel_configuration(
                admin,
                organizations=(ORGANIZATION,),
                project=PROJECT,
                app=ZitadelApp(name=APP, redirect_uris=(zitadel.base + "/callback",)),
                target=ZitadelTarget(
                    name=TARGET, endpoint=f"http://host.docker.internal:{webhook.port}/claims"
                ),
                execution=ZitadelExecution(function=FUNCTION, target=TARGET),
            )
            assert configuration.created == (
                f"organization:{ORGANIZATION}",
                f"project:{PROJECT}",
                f"app:{APP}",
                f"target:{TARGET}",
            )
            targets = admin.post(
                "/v2/actions/targets/search",
                json={
                    "filters": [
                        {
                            "targetNameFilter": {
                                "targetName": TARGET,
                                "method": "TEXT_FILTER_METHOD_EQUALS",
                            }
                        }
                    ]
                },
            ).json()["targets"]
            assert configuration.execution_targets == (targets[0]["id"],)
            webhook.signing_key = targets[0]["signingKey"]
            orgs = admin.post(
                "/admin/v1/orgs/_search",
                json={
                    "queries": [
                        {"nameQuery": {"name": ORGANIZATION, "method": "TEXT_QUERY_METHOD_EQUALS"}}
                    ]
                },
            ).json()["result"]
            org_id = orgs[0]["id"]
            org_header = {"x-zitadel-orgid": org_id}
            machine = admin.post(
                "/management/v1/users/machine",
                headers=org_header,
                json={
                    "userName": "gateway-client",
                    "name": "Gateway Client",
                    "description": "governance chain acceptance",
                    "accessTokenType": "ACCESS_TOKEN_TYPE_JWT",
                },
            ).json()
            user_id = machine["userId"]
            secret = admin.put(
                f"/management/v1/users/{user_id}/secret", headers=org_header, json={}
            ).json()
            metadata_key = urllib.parse.quote(KIND_CLAIM, safe="")
            admin.post(
                f"/management/v1/users/{user_id}/metadata/{metadata_key}",
                headers=org_header,
                json={"value": base64.b64encode(b"service_account").decode()},
            )
            client_id, client_secret = secret["clientId"], secret["clientSecret"]

        token = ""
        claims: dict[str, object] = {}
        deadline = time.monotonic() + 60
        while time.monotonic() < deadline:
            response = httpx.post(
                f"{zitadel.base}/oauth/v2/token",
                data={
                    "grant_type": "client_credentials",
                    "scope": "openid urn:zitadel:iam:user:resourceowner",
                },
                auth=(client_id, client_secret),
                timeout=20,
            )
            assert response.status_code == 200, response.text[:300]
            token = response.json()["access_token"]
            claims = _decode_jwt(token)
            if claims.get(KIND_CLAIM) == "service_account":
                break
            time.sleep(2)
        assert claims.get(KIND_CLAIM) == "service_account"
        assert claims.get(TEAM_CLAIM) == org_id
        assert claims.get("aud") == [client_id]
        assert isinstance(claims.get("jti"), str)
        assert any(call.endswith(FUNCTION) for call in webhook.calls)
        refused = urllib.request.Request(
            f"http://127.0.0.1:{webhook.port}/claims",
            data=b"{}",
            headers={"Content-Type": "application/json", "Zitadel-Signature": "t=1,v1=00"},
            method="POST",
        )
        with pytest.raises(urllib.error.HTTPError) as raised:
            urllib.request.urlopen(refused, timeout=10)
        assert raised.value.code == 401
        raised.value.close()
        subject = str(claims["sub"])

        policy = PolicyList(
            version=POLICY_VERSION,
            rules=(
                PolicyRule(
                    rule_id="e2e-reads-bars",
                    subject=subject,
                    team=org_id,
                    actions=("discover", "read"),
                    resource=ALLOWED_TABLE,
                    conditions={"purpose": PURPOSE},
                ),
            ),
        )
        policy_path = tmp_path / "policy.json"
        policy_path.write_text(json.dumps(policy.to_payload()), encoding="utf-8")
        cert, key = _self_signed(tmp_path)
        audit_path = tmp_path / "audit.db"
        process, listening = _start_gateway(
            issuer=zitadel.base,
            audience=client_id,
            policy=policy_path,
            cert=cert,
            key=key,
            audit=audit_path,
        )
        _wait_for_https(listening, cert, 30)
        context = ssl.create_default_context(cafile=str(cert))

        status, body = _call(listening, "GET", TABLES, context, token)
        assert (status, body) == (200, {"tables": [ALLOWED_TABLE]})
        status, body = _call(
            listening,
            "POST",
            "/read",
            context,
            token,
            {"table": ALLOWED_TABLE, "purpose": PURPOSE},
        )
        assert status == 200
        assert body["table"] == ALLOWED_TABLE
        assert body["read_mode"] == "final"
        assert body["policy_version"] == POLICY_VERSION
        status, body = _call(
            listening,
            "POST",
            "/read",
            context,
            token,
            {"table": DENIED_TABLE, "purpose": PURPOSE},
        )
        assert (status, body["error"]) == (403, "access_denied")
        status, _ = _call(listening, "GET", f"/tables?purpose={PURPOSE}", context)
        assert status == 401

        process.terminate()
        process.wait(timeout=10)
        process = None

        events = AuditStore(audit_path).find(subject=subject, team=org_id)
        allows = tuple(event for event in events if event.decision == "allow")
        denies = tuple(event for event in events if event.decision == "deny")
        assert len(allows) == 1
        assert allows[0].action == "read"
        assert allows[0].matched_rule_id == "e2e-reads-bars"
        assert allows[0].read_mode == "final"
        assert allows[0].purpose == PURPOSE
        assert allows[0].policy_version == POLICY_VERSION
        assert len(denies) == 1
        assert denies[0].action == "read"
        assert denies[0].reason_code == "access_denied"
        assert denies[0].purpose == PURPOSE
    finally:
        if process is not None:
            process.terminate()
            process.wait(timeout=10)
        webhook.close()
