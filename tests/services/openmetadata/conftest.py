"""Fixtures of the OpenMetadata service tests: the catalog that the tests write to, as the admin set it up.

The admin creates the service, database and schema, a classification with its tag, a domain and two
people, and takes the token of the seeded `ingestion-bot`. Only then is the access configuration
narrowed: the organization's view-all rule and its default role leave, so that a person without a role
is refused. The tests act as the bot after that.
"""

# ============================================================================
# Imports
# ============================================================================

import base64
import json
import secrets
import string
from dataclasses import dataclass

import httpx
import pytest

# ============================================================================
# Test Data
# ============================================================================

ADMIN_EMAIL = "admin@open-metadata.org"
ADMIN_PASSWORD = "admin"  # noqa: S105 - the default of the throwaway server the fixture starts
SERVICE = "di_effect_proof"
DATABASE = "warehouse"
SCHEMA = "gold"
SCHEMA_FQN = f"{SERVICE}.{DATABASE}.{SCHEMA}"
OWNER = "data-steward"
READER = "reader"
JSON_PATCH = {"Content-Type": "application/json-patch+json"}

# ============================================================================
# Fixtures
# ============================================================================


@dataclass(frozen=True)
class OpenMetadataCatalog:
    """The server, the bot's token and the person without a role."""

    url: str
    bot_token: str
    reader_email: str
    reader_password: str


@pytest.fixture(scope="session")
def openmetadata(openmetadata_url: str) -> OpenMetadataCatalog:
    """Set the catalog up as the admin and return it with the bot's token."""
    with httpx.Client(base_url=f"{openmetadata_url}/api", timeout=60) as anonymous:
        admin_token = _login(anonymous, ADMIN_EMAIL, ADMIN_PASSWORD)
    with httpx.Client(
        base_url=f"{openmetadata_url}/api",
        headers={"Authorization": f"Bearer {admin_token}"},
        timeout=60,
    ) as admin:
        bot_token = _bot_token(admin)
        _person(admin, OWNER, _password())
        reader_password = _password()
        _person(admin, READER, reader_password)
        for path, body in (
            ("/v1/services/databaseServices", {"name": SERVICE, "serviceType": "Mysql"}),
            ("/v1/databases", {"name": DATABASE, "service": SERVICE}),
            ("/v1/databaseSchemas", {"name": SCHEMA, "database": f"{SERVICE}.{DATABASE}"}),
            ("/v1/classifications", {"name": "Region", "description": "Region of the data."}),
            ("/v1/tags", {"name": "cn", "classification": "Region", "description": "Mainland."}),
            (
                "/v1/domains",
                {"name": "Finance", "domainType": "Aggregate", "description": "Finance data."},
            ),
        ):
            _ok(admin.put(path, json=body))
        _narrow_access(admin)
    return OpenMetadataCatalog(
        url=openmetadata_url,
        bot_token=bot_token,
        reader_email=f"{READER}@open-metadata.org",
        reader_password=reader_password,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _ok(response: httpx.Response) -> dict:
    """Return a response's JSON body; fail the fixture with the server's message otherwise."""
    if response.is_error:
        pytest.fail(
            f"OpenMetadata answered {response.status_code} to {response.request.method} "
            f"{response.request.url.path}: {response.text[:300]}"
        )
    return response.json()


def _login(client: httpx.Client, email: str, password: str) -> str:
    """Return the access token of a person who logs in with a password."""
    encoded = base64.b64encode(password.encode()).decode()
    body = _ok(client.post("/v1/users/login", json={"email": email, "password": encoded}))
    return str(body["accessToken"])


def _bot_token(admin: httpx.Client) -> str:
    """Return the token of the seeded ingestion bot."""
    bot = _ok(admin.get("/v1/bots/name/ingestion-bot", params={"fields": "botUser"}))
    token = _ok(admin.get(f"/v1/users/token/{bot['botUser']['id']}"))
    return str(token["JWTToken"])


def _person(admin: httpx.Client, name: str, password: str) -> None:
    """Create a person who logs in with a password."""
    _ok(
        admin.post(
            "/v1/users",
            json={
                "name": name,
                "email": f"{name}@open-metadata.org",
                "password": password,
                "confirmPassword": password,
                "createPasswordType": "ADMIN_CREATE",
            },
        )
    )


def _password() -> str:
    """Return a password that the server's password policy accepts."""
    pool = string.ascii_letters + string.digits
    return "Aa1!" + "".join(secrets.choice(pool) for _ in range(14))


def _narrow_access(admin: httpx.Client) -> None:
    """Remove the organization's view-all rule and its default role."""
    policy = _ok(admin.get("/v1/policies/name/OrganizationPolicy"))
    kept = [rule for rule in policy["rules"] if "ViewAll" not in str(rule.get("name"))]
    assert len(kept) < len(policy["rules"]), "OrganizationPolicy has no view-all rule to remove"
    patch = [{"op": "replace", "path": "/rules", "value": kept}]
    _ok(admin.patch(f"/v1/policies/{policy['id']}", content=json.dumps(patch), headers=JSON_PATCH))
    team = _ok(admin.get("/v1/teams/name/Organization", params={"fields": "defaultRoles"}))
    patch = [{"op": "replace", "path": "/defaultRoles", "value": []}]
    _ok(admin.patch(f"/v1/teams/{team['id']}", content=json.dumps(patch), headers=JSON_PATCH))
