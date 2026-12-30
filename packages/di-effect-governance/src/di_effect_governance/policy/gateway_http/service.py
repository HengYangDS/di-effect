"""Runnable gateway service hosting the HTTP gateway edge.

Responsibility: load a policy list file, build the gateway edge and serve it on a local WSGI
server.
Usage: run `python -m di_effect_governance.policy.gateway_http.service --issuer URL --audience AUD
--policy FILE [--audit-db FILE] [--host 127.0.0.1] [--port 8080]`.
Boundary: process, argument and policy-file handling only; authentication, admission and the
audit record stay in `GatewayEdge` and `AgentReadGateway`, and the server is the standard
library's IPv4-only single-process WSGI server with no TLS termination and no access log.
"""

# ============================================================================
# Imports
# ============================================================================

import argparse
import contextlib
import json
import sys
from collections.abc import Mapping
from collections.abc import Sequence
from pathlib import Path
from typing import cast
from wsgiref.simple_server import WSGIRequestHandler
from wsgiref.simple_server import WSGIServer
from wsgiref.simple_server import make_server
from wsgiref.types import WSGIApplication

from attrs import frozen

from di_effect_governance.policy.audit import AuditLog
from di_effect_governance.policy.audit import AuditSink
from di_effect_governance.policy.audit_store import AuditStore
from di_effect_governance.policy.declaration import PolicyList
from di_effect_governance.policy.gateway import AgentReadGateway
from di_effect_governance.policy.gateway_http.edge import GatewayEdge

# ============================================================================
# Types and Constants
# ============================================================================

__all__ = ("GatewayService", "build_service", "main", "parse_args")

_PORT_RANGE = range(65536)

# ============================================================================
# Private Helpers
# ============================================================================


class _QuietHandler(WSGIRequestHandler):
    """Request handler that writes no access line, so no query string reaches stderr."""

    def log_message(self, format: str, *args: object) -> None:  # noqa: A002, ARG002
        return None


# ============================================================================
# Public API
# ============================================================================


@frozen
class GatewayService:
    """A gateway edge bound to one host and port on the standard library WSGI server."""

    edge: GatewayEdge
    host: str = "127.0.0.1"
    port: int = 8080

    def __attrs_post_init__(self) -> None:
        """Refuse a blank host or a port outside 0 to 65535."""
        if not isinstance(self.host, str) or not self.host.strip():
            raise ValueError("host must be a non-empty string")
        host = self.host.strip()
        if ":" in host:
            raise ValueError("host must be an IPv4 address or name; IPv6 is not supported")
        object.__setattr__(self, "host", host)
        if (
            not isinstance(self.port, int)
            or isinstance(self.port, bool)
            or self.port not in _PORT_RANGE
        ):
            raise ValueError("port must be an integer between 0 and 65535")

    @property
    def audit_sink(self) -> AuditSink | None:
        """Return the sink the gateway records its read decisions in."""
        return self.edge.gateway.audit

    def server(self) -> WSGIServer:
        """Return the bound WSGI server; port 0 lets the operating system choose a port."""
        return make_server(
            self.host,
            self.port,
            cast("WSGIApplication", self.edge),
            handler_class=_QuietHandler,
        )

    def serve_forever(self) -> None:
        """Print the listening address as one JSON line, then serve requests until interrupted."""
        with self.server() as server:
            address = server.server_address
            host = "127.0.0.1" if address[0] == "0.0.0.0" else address[0]  # noqa: S104
            line = {"listening": f"http://{host}:{address[1]}"}
            sys.stdout.write(json.dumps(line) + "\n")
            sys.stdout.flush()
            with contextlib.suppress(KeyboardInterrupt):
                server.serve_forever()


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    """Parse the service command line."""
    parser = argparse.ArgumentParser(
        prog="gateway-service",
        description="Serve the gateway edge over HTTP for one OIDC issuer and policy list.",
    )
    parser.add_argument("--issuer", required=True, help="OIDC issuer URL")
    parser.add_argument("--audience", required=True, help="API audience the access tokens carry")
    parser.add_argument("--policy", required=True, type=Path, help="JSON policy list file")
    parser.add_argument(
        "--audit-db",
        type=Path,
        default=None,
        help="append each read decision to this SQLite audit database",
    )
    parser.add_argument("--host", default="127.0.0.1", help="listen address")
    parser.add_argument("--port", type=int, default=8080, help="listen port; 0 picks a free port")
    parser.add_argument("--leeway", type=float, default=0.0, help="token clock leeway in seconds")
    parser.add_argument("--ttl", type=float, default=3600.0, help="JWKS cache lifetime in seconds")
    parser.add_argument(
        "--refresh-cooldown",
        type=float,
        default=30.0,
        help="seconds between key-set fetches after a failure or unknown key id",
    )
    parser.add_argument("--timeout", type=float, default=10.0, help="provider fetch timeout")
    return parser.parse_args(argv)


def build_service(args: argparse.Namespace) -> GatewayService:
    """Build the service from parsed arguments and the policy list file."""
    if args.leeway < 0:
        raise ValueError("leeway must not be negative")
    if args.timeout <= 0:
        raise ValueError("timeout must be positive")
    payload = json.loads(args.policy.read_text(encoding="utf-8"))
    if not isinstance(payload, Mapping):
        raise TypeError("policy list file must hold a JSON object")
    policy = PolicyList.from_payload(payload)
    edge = GatewayEdge(
        issuer=args.issuer,
        audience=args.audience,
        gateway=AgentReadGateway(
            policy, audit=AuditStore(args.audit_db) if args.audit_db else AuditLog()
        ),
        leeway=args.leeway,
        ttl=args.ttl,
        refresh_cooldown=args.refresh_cooldown,
        timeout=args.timeout,
    )
    return GatewayService(edge=edge, host=args.host, port=args.port)


def main(argv: Sequence[str] | None = None) -> int:
    """Run the gateway service until interrupted; report configuration errors as one line."""
    args = parse_args(argv)
    try:
        service = build_service(args)
    except (OSError, ValueError, TypeError) as exc:
        sys.stderr.write(f"gateway-service: {exc}\n")
        return 2
    service.serve_forever()
    return 0


# ============================================================================
# Entrypoint
# ============================================================================

if __name__ == "__main__":
    sys.exit(main())
