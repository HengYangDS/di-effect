"""Tests for the runnable gateway service."""

# ============================================================================
# Imports
# ============================================================================

import contextlib
import datetime as dt
import json
import os
import select
import ssl
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from collections.abc import Iterator
from pathlib import Path

import pytest
from cryptography import x509
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID

from di_effect_governance.policy.declaration import PolicyList
from di_effect_governance.policy.gateway_http.service import GatewayService
from di_effect_governance.policy.gateway_http.service import build_service
from di_effect_governance.policy.gateway_http.service import main
from di_effect_governance.policy.gateway_http.service import parse_args
from tests.unit.di_effect_governance.test_gateway_edge import AUDIENCE
from tests.unit.di_effect_governance.test_gateway_edge import _key
from tests.unit.di_effect_governance.test_gateway_edge import _policy
from tests.unit.di_effect_governance.test_gateway_edge import _Provider
from tests.unit.di_effect_governance.test_gateway_edge import _token

# ============================================================================
# Private Helpers
# ============================================================================


@pytest.fixture
def provider() -> Iterator[_Provider]:
    server = _Provider()
    yield server
    server.close()


def _policy_file(tmp_path: Path) -> Path:
    path = tmp_path / "policy.json"
    path.write_text(json.dumps(_policy().to_payload()), encoding="utf-8")
    return path


def _args(provider: _Provider, policy_file: Path, *extra: str) -> list[str]:
    return [
        "--issuer",
        provider.base,
        "--audience",
        AUDIENCE,
        "--policy",
        str(policy_file),
        *extra,
    ]


# ============================================================================
# Tests
# ============================================================================


def test_a_policy_list_round_trips_through_its_payload_and_refuses_bad_payloads() -> None:
    policy = _policy()
    assert PolicyList.from_payload(policy.to_payload()) == policy
    rule = policy.rules[0].to_payload()
    with pytest.raises(ValueError, match="unknown policy list key"):
        PolicyList.from_payload({"version": "v", "rules": (), "extra": 1})
    with pytest.raises(ValueError, match="unknown policy rule key"):
        PolicyList.from_payload({"version": "v", "rules": ({**rule, "extra": 1},)})
    with pytest.raises(TypeError):
        PolicyList.from_payload({"version": "v", "rules": "not-a-list"})
    with pytest.raises(TypeError):
        PolicyList.from_payload({"version": "v", "rules": ({**rule, "actions": "read"},)})


def test_policy_rule_payload_validation_refuses_bad_rules_and_keeps_obligations() -> None:
    rule = _policy().rules[0].to_payload()
    with pytest.raises(TypeError, match="policy rule payload"):
        PolicyList.from_payload({"version": "v", "rules": ("not-a-mapping",)})
    with pytest.raises(ValueError, match="rule_id"):
        PolicyList.from_payload(
            {"version": "v", "rules": ({k: v for k, v in rule.items() if k != "rule_id"},)}
        )
    with pytest.raises(TypeError, match="conditions"):
        PolicyList.from_payload({"version": "v", "rules": ({**rule, "conditions": None},)})
    with pytest.raises(ValueError, match="unknown condition"):
        PolicyList.from_payload(
            {"version": "v", "rules": ({**rule, "conditions": {"colour": "red"}},)}
        )
    with pytest.raises(ValueError, match="expires_at"):
        PolicyList.from_payload(
            {"version": "v", "rules": ({**rule, "conditions": {"expires_at": "not-a-date"}},)}
        )
    loaded = PolicyList.from_payload(
        {"version": "v", "rules": ({**rule, "obligations": ["mask-columns"]},)}
    )
    assert loaded.rules[0].obligations == ("mask-columns",)


def test_the_service_serves_http_requests_on_a_real_socket(
    provider: _Provider, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    private, jwk = _key("key-1")
    provider.keys = [jwk]
    service = build_service(parse_args(_args(provider, _policy_file(tmp_path), "--port", "0")))
    server = service.server()
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        base = f"http://127.0.0.1:{server.server_address[1]}"
        bearer = "Bearer " + _token(private, "key-1", provider.base)
        request = urllib.request.Request(
            base + "/tables?purpose=research&candidate=curated.bars&candidate=curated.secret",
            headers={"Authorization": bearer},
        )
        with urllib.request.urlopen(request, timeout=10) as response:
            assert response.status == 200
            assert json.loads(response.read()) == {"tables": ["curated.bars"]}
        with pytest.raises(urllib.error.HTTPError) as raised:
            urllib.request.urlopen(base + "/tables?purpose=research", timeout=10)
        assert raised.value.code == 401
        raised.value.close()
        assert capsys.readouterr().err == ""
    finally:
        server.shutdown()
        server.server_close()


def test_the_module_entrypoint_runs_as_a_process_and_answers_over_http(
    provider: _Provider, tmp_path: Path
) -> None:
    private, jwk = _key("key-1")
    provider.keys = [jwk]
    process = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "di_effect_governance.policy.gateway_http.service",
            *_args(provider, _policy_file(tmp_path), "--port", "0"),
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    try:
        assert process.stdout is not None
        assert process.stderr is not None
        line = process.stdout.readline()
        assert line, process.stderr.read()
        listening = json.loads(line)["listening"]
        request = urllib.request.Request(
            f"{listening}/tables?purpose=research&candidate=curated.bars",
            headers={"Authorization": "Bearer " + _token(private, "key-1", provider.base)},
        )
        with urllib.request.urlopen(request, timeout=10) as response:
            assert response.status == 200
            assert json.loads(response.read()) == {"tables": ["curated.bars"]}
    finally:
        process.terminate()
        process.wait(timeout=10)
        assert process.stdout is not None
        assert process.stderr is not None
        process.stdout.close()
        process.stderr.close()


def test_invalid_service_configuration_is_refused(provider: _Provider, tmp_path: Path) -> None:
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps({"version": "v", "rules": (), "extra": 1}), encoding="utf-8")
    with pytest.raises(ValueError, match="unknown policy list key"):
        build_service(parse_args(_args(provider, bad)))
    not_object = tmp_path / "list.json"
    not_object.write_text("[]", encoding="utf-8")
    with pytest.raises(TypeError, match="JSON object"):
        build_service(parse_args(_args(provider, not_object)))
    service = build_service(parse_args(_args(provider, _policy_file(tmp_path))))
    with pytest.raises(ValueError):
        GatewayService(edge=service.edge, port=70000)
    with pytest.raises(ValueError):
        GatewayService(edge=service.edge, port=True)
    with pytest.raises(ValueError):
        GatewayService(edge=service.edge, host="")
    with pytest.raises(ValueError, match="IPv6"):
        GatewayService(edge=service.edge, host="::1")
    assert GatewayService(edge=service.edge, host=" 127.0.0.1 ").host == "127.0.0.1"
    with pytest.raises(ValueError, match="leeway"):
        build_service(parse_args(_args(provider, _policy_file(tmp_path), "--leeway", "-1")))
    with pytest.raises(ValueError, match="timeout"):
        build_service(parse_args(_args(provider, _policy_file(tmp_path), "--timeout", "0")))


def test_main_reports_configuration_errors_as_one_line(
    provider: _Provider, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps({"version": "v", "rules": (), "extra": 1}), encoding="utf-8")
    assert main(_args(provider, bad)) == 2
    assert "unknown policy list key" in capsys.readouterr().err
    assert main(_args(provider, tmp_path / "missing.json")) == 2
    assert "No such file" in capsys.readouterr().err


def _children_of(pid: int) -> list[int]:
    """Return the process ids whose parent is the given process id."""
    table = subprocess.run(
        ["ps", "-A", "-o", "pid=,ppid="], capture_output=True, text=True, check=True
    ).stdout
    children: list[int] = []
    for row in table.splitlines():
        parts = row.split()
        if len(parts) == 2 and int(parts[1]) == pid:
            children.append(int(parts[0]))
    return children


def test_workers_above_one_serve_requests_from_child_processes(
    provider: _Provider, tmp_path: Path
) -> None:
    if not hasattr(os, "fork"):
        pytest.skip("workers above one need os.fork")
    private, jwk = _key("key-1")
    provider.keys = [jwk]
    process = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "di_effect_governance.policy.gateway_http.service",
            *_args(provider, _policy_file(tmp_path), "--port", "0", "--workers", "2"),
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    children: list[int] = []
    try:
        assert process.stdout is not None
        assert process.stderr is not None
        line = process.stdout.readline()
        assert line, process.stderr.read()
        listening = json.loads(line)["listening"]
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            children = _children_of(process.pid)
            if len(children) == 2:
                break
            time.sleep(0.1)
        assert len(children) == 2
        assert not select.select([process.stdout], [], [], 0.3)[0], (
            "a second listening line printed"
        )
        request = urllib.request.Request(
            f"{listening}/tables?purpose=research&candidate=curated.bars",
            headers={"Authorization": "Bearer " + _token(private, "key-1", provider.base)},
        )
        with urllib.request.urlopen(request, timeout=10) as response:
            assert response.status == 200
            assert json.loads(response.read()) == {"tables": ["curated.bars"]}
        process.terminate()
        process.wait(timeout=10)
        for child in children:
            deadline = time.monotonic() + 10
            while time.monotonic() < deadline:
                try:
                    os.kill(child, 0)
                except ProcessLookupError:
                    break
                time.sleep(0.1)
            with pytest.raises(ProcessLookupError):
                os.kill(child, 0)
    finally:
        for child in children:
            with contextlib.suppress(ProcessLookupError):
                os.kill(child, 9)
        if process.poll() is None:
            process.kill()
            process.wait(timeout=10)
        process.stdout.close()
        process.stderr.close()


def test_invalid_worker_counts_are_refused(
    provider: _Provider, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    service = build_service(parse_args(_args(provider, _policy_file(tmp_path))))
    for bad in (0, -1, True, "2", 1.5):
        with pytest.raises((ValueError, TypeError)):
            GatewayService(edge=service.edge, workers=bad)  # type: ignore[arg-type]
    assert GatewayService(edge=service.edge, workers=2).workers == 2
    monkeypatch.delattr(os, "fork", raising=False)
    with pytest.raises(ValueError, match="os.fork"):
        GatewayService(edge=service.edge, workers=2)
    assert parse_args(_args(provider, _policy_file(tmp_path))).workers == 1
    with pytest.raises(ValueError, match="workers"):
        build_service(parse_args(_args(provider, _policy_file(tmp_path), "--workers", "0")))


def _self_signed(tmp_path: Path) -> tuple[str, str]:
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
    return str(cert_path), str(key_path)


def test_tls_serves_https_requests(provider: _Provider, tmp_path: Path) -> None:
    cert, key = _self_signed(tmp_path)
    workers = ["--workers", "2"] if hasattr(os, "fork") else []
    process = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "di_effect_governance.policy.gateway_http.service",
            *_args(
                provider,
                _policy_file(tmp_path),
                "--port",
                "0",
                "--tls-cert",
                cert,
                "--tls-key",
                key,
                *workers,
            ),
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    try:
        assert process.stdout is not None
        assert process.stderr is not None
        line = process.stdout.readline()
        assert line, process.stderr.read()
        listening = json.loads(line)["listening"]
        assert listening.startswith("https://")
        if workers:
            deadline = time.monotonic() + 10
            while time.monotonic() < deadline and len(_children_of(process.pid)) != 2:
                time.sleep(0.1)
            assert len(_children_of(process.pid)) == 2
        context = ssl.create_default_context()
        context.check_hostname = False
        context.verify_mode = ssl.CERT_NONE
        with pytest.raises(urllib.error.HTTPError) as raised:
            urllib.request.urlopen(
                listening + "/tables?purpose=research", timeout=10, context=context
            )
        assert raised.value.code == 401
        raised.value.close()
    finally:
        process.terminate()
        process.wait(timeout=10)
        assert process.stdout is not None
        assert process.stderr is not None
        process.stdout.close()
        process.stderr.close()


def test_tls_configuration_errors_are_refused(
    provider: _Provider, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    service = build_service(parse_args(_args(provider, _policy_file(tmp_path))))
    with pytest.raises(ValueError, match="together"):
        GatewayService(edge=service.edge, tls_cert="cert.pem")
    with pytest.raises(ValueError, match="together"):
        GatewayService(edge=service.edge, tls_key="key.pem")
    with pytest.raises(ValueError, match="non-empty"):
        GatewayService(edge=service.edge, tls_cert=" ", tls_key="key.pem")
    missing_cert = tmp_path / "missing-cert.pem"
    missing_key = tmp_path / "missing-key.pem"
    with pytest.raises(OSError):
        build_service(
            parse_args(
                _args(
                    provider,
                    _policy_file(tmp_path),
                    "--tls-cert",
                    str(missing_cert),
                    "--tls-key",
                    str(missing_key),
                )
            )
        )
    assert (
        main(
            _args(
                provider,
                _policy_file(tmp_path),
                "--tls-cert",
                str(missing_cert),
                "--tls-key",
                str(missing_key),
            )
        )
        == 2
    )
    assert "gateway-service:" in capsys.readouterr().err
