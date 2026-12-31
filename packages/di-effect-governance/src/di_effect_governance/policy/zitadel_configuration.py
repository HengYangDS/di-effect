"""Apply a Zitadel configuration declaration through the Zitadel HTTP APIs.

Responsibility: search each declared Organization, project, OIDC app and Actions v2 target by
name, create only what is missing and set the execution that calls the target.
Usage: pass an `httpx.Client` holding a bearer token and the declaration objects `ZitadelApp`,
`ZitadelTarget` and `ZitadelExecution`.
Boundary: creating missing named resources and setting one execution only; no update, delete,
user or metadata handling, and no connection or token handling.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from collections.abc import Sequence
from typing import TYPE_CHECKING

from attrs import frozen

if TYPE_CHECKING:
    import httpx

# ============================================================================
# Types and Constants
# ============================================================================

__all__ = (
    "ZitadelApp",
    "ZitadelConfiguration",
    "ZitadelExecution",
    "ZitadelTarget",
    "apply_zitadel_configuration",
)

_OK = 200
_MAX_NAME = 200
_NAME_METHOD = "TEXT_QUERY_METHOD_EQUALS"
_TARGET_METHOD = "TEXT_FILTER_METHOD_EQUALS"
_URL = re.compile(r"https?://\S+\Z")
_JWT_ACCESS = "OIDC_TOKEN_TYPE_JWT"


@frozen
class ZitadelApp:
    """One OIDC web application of the project."""

    name: str
    redirect_uris: tuple[str, ...]
    grant_types: tuple[str, ...] = ("OIDC_GRANT_TYPE_AUTHORIZATION_CODE",)
    access_token_type: str = _JWT_ACCESS


@frozen
class ZitadelTarget:
    """One Actions v2 rest_call target."""

    name: str
    endpoint: str
    timeout: str = "10s"
    payload_type: str = "PAYLOAD_TYPE_JSON"
    interrupt_on_error: bool = True


@frozen
class ZitadelExecution:
    """The execution that calls one target for one function."""

    function: str
    target: str


@frozen
class ZitadelConfiguration:
    """What one application created, found and set."""

    created: tuple[str, ...]
    existing: tuple[str, ...]
    execution_targets: tuple[str, ...]


# ============================================================================
# Public API
# ============================================================================


def apply_zitadel_configuration(
    client: httpx.Client,
    *,
    organizations: Sequence[str],
    project: str,
    app: ZitadelApp,
    target: ZitadelTarget,
    execution: ZitadelExecution,
) -> ZitadelConfiguration:
    """Search, create missing resources and set the execution; report created and existing."""
    org_names = tuple(_name(name, "organization") for name in organizations)
    project_name = _name(project, "project")
    _validate_app(app)
    _validate_target(target)
    _validate_execution(execution, target.name)
    created: list[str] = []
    existing: list[str] = []
    for name in org_names:
        found = _search(
            client,
            "organization search",
            "/admin/v1/orgs/_search",
            {"queries": [{"nameQuery": {"name": name, "method": _NAME_METHOD}}]},
            "result",
        )
        if found:
            existing.append(f"organization:{name}")
        else:
            _create(client, "organization create", "/management/v1/orgs", _organization(name))
            created.append(f"organization:{name}")
    project_id, was_created = _project(client, project_name)
    (created if was_created else existing).append(f"project:{project_name}")
    if _app(client, project_id, app):
        created.append(f"app:{app.name}")
    else:
        existing.append(f"app:{app.name}")
    target_id, was_created = _target(client, target)
    (created if was_created else existing).append(f"target:{target.name}")
    _create(
        client,
        "execution set",
        "/v2/actions/executions",
        {"condition": {"function": {"name": execution.function}}, "targets": [target_id]},
        method="PUT",
    )
    return ZitadelConfiguration(
        created=tuple(created), existing=tuple(existing), execution_targets=(target_id,)
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _name(value: object, label: str) -> str:
    if not isinstance(value, str):
        raise TypeError(f"{label} name must be a string")
    if not value or value != value.strip():
        raise ValueError(f"{label} name must be a non-empty string without edge spaces")
    if len(value) > _MAX_NAME or any(not char.isprintable() for char in value):
        raise ValueError(f"{label} name must be at most {_MAX_NAME} printable characters")
    return value


def _text(value: object, label: str) -> str:
    if not isinstance(value, str):
        raise TypeError(f"{label} must be a string")
    if not value.strip():
        raise ValueError(f"{label} must be a non-empty string")
    return value


def _validate_app(app: ZitadelApp) -> None:
    _name(app.name, "app")
    if not app.redirect_uris:
        raise ValueError("at least one app redirect URI is required")
    for uri in app.redirect_uris:
        if not isinstance(uri, str):
            raise TypeError("every app redirect URI must be a string")
        if not _URL.match(uri):
            raise ValueError("every app redirect URI must be an http or https URL")
    if not app.grant_types:
        raise ValueError("at least one app grant type is required")
    for item in app.grant_types:
        _text(item, "every app grant type")
    _text(app.access_token_type, "app access token type")


def _validate_target(target: ZitadelTarget) -> None:
    _name(target.name, "target")
    if not isinstance(target.endpoint, str):
        raise TypeError("target endpoint must be a string")
    if not _URL.match(target.endpoint):
        raise ValueError("target endpoint must be an http or https URL")
    _text(target.timeout, "target timeout")
    _text(target.payload_type, "target payload type")
    if not isinstance(target.interrupt_on_error, bool):
        raise TypeError("target interrupt_on_error must be a boolean")


def _validate_execution(execution: ZitadelExecution, target_name: str) -> None:
    if not isinstance(execution.function, str):
        raise TypeError("execution function must be a string")
    if not execution.function.strip():
        raise ValueError("execution function must be a non-empty string")
    if not isinstance(execution.target, str):
        raise TypeError("execution target must be a string")
    if execution.target != target_name:
        raise ValueError("execution target must be the declared target's name")


def _organization(name: str) -> dict[str, object]:
    return {"name": name, "description": name}


def _answer(response: httpx.Response, step: str) -> dict[str, object]:
    if response.status_code != _OK:
        raise RuntimeError(f"Zitadel {step} answered {response.status_code}: {response.text[:200]}")
    try:
        body = response.json()
    except ValueError as exc:
        raise TypeError(f"Zitadel {step} answered a non-JSON body") from exc
    if not isinstance(body, dict):
        raise TypeError(f"Zitadel {step} answered a non-object body")
    return body


def _search(
    client: httpx.Client, step: str, path: str, body: dict[str, object], key: str
) -> list[object]:
    found = _answer(client.post(path, json=body), step).get(key)
    if found is None:
        # Zitadel's proto3 JSON omits an empty repeated field.
        return []
    if not isinstance(found, list):
        raise TypeError(f"Zitadel {step} answered no {key} list")
    return found


def _create(
    client: httpx.Client,
    step: str,
    path: str,
    body: dict[str, object],
    *,
    method: str = "POST",
) -> dict[str, object]:
    request = client.post if method == "POST" else client.put
    return _answer(request(path, json=body), step)


def _identifier(body: dict[str, object], key: str, step: str) -> str:
    value = body.get(key)
    if not isinstance(value, str) or not value:
        raise TypeError(f"Zitadel {step} answered no string {key}")
    return value


def _project(client: httpx.Client, name: str) -> tuple[str, bool]:
    found = _search(
        client,
        "project search",
        "/management/v1/projects/_search",
        {"queries": [{"nameQuery": {"name": name, "method": _NAME_METHOD}}]},
        "result",
    )
    if found:
        return _first_id(found, "project search"), False
    body = _create(client, "project create", "/management/v1/projects", {"name": name})
    return _identifier(body, "id", "project create"), True


def _app(client: httpx.Client, project_id: str, app: ZitadelApp) -> bool:
    found = _search(
        client,
        "app search",
        f"/management/v1/projects/{project_id}/apps/_search",
        {"queries": [{"nameQuery": {"name": app.name, "method": _NAME_METHOD}}]},
        "result",
    )
    if found:
        return False
    _create(
        client,
        "app create",
        f"/management/v1/projects/{project_id}/apps/oidc",
        {
            "name": app.name,
            "redirectUris": list(app.redirect_uris),
            "responseTypes": ["OIDC_RESPONSE_TYPE_CODE"],
            "grantTypes": list(app.grant_types),
            "appType": "OIDC_APP_TYPE_WEB",
            "authMethodType": "OIDC_AUTH_METHOD_TYPE_BASIC",
            "version": "OIDC_VERSION_1_0",
            "accessTokenType": app.access_token_type,
        },
    )
    return True


def _target(client: httpx.Client, target: ZitadelTarget) -> tuple[str, bool]:
    found = _search(
        client,
        "target search",
        "/v2/actions/targets/search",
        {"filters": [{"targetNameFilter": {"targetName": target.name, "method": _TARGET_METHOD}}]},
        "targets",
    )
    if found:
        return _first_id(found, "target search"), False
    body = _create(
        client,
        "target create",
        "/v2/actions/targets",
        {
            "name": target.name,
            "restCall": {"interruptOnError": target.interrupt_on_error},
            "endpoint": target.endpoint,
            "timeout": target.timeout,
            "payloadType": target.payload_type,
        },
    )
    return _identifier(body, "id", "target create"), True


def _first_id(found: list[object], step: str) -> str:
    first = found[0]
    if not isinstance(first, dict):
        raise TypeError(f"Zitadel {step} answered a non-object entry")
    return _identifier(first, "id", step)
