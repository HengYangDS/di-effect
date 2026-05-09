"""Solutions Layer: Minimal WSGI example for orchestration.

Architecture Layer: Solutions (Application Scenarios)
Scenario: WSGI health and metadata endpoint for factor services
Reference: ADR-035 (Orchestration adapter contract)

Run: di-effect repo workflow wsgi-service --smoke-test
"""

# ============================================================================
# Imports
# ============================================================================

from examples.orchestration._web_flask.runner import run_web_flask_demo

# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Exercise the app without a server."""
    return run_web_flask_demo()


# ============================================================================
# Entrypoint
# ============================================================================

if __name__ == '__main__':
    raise SystemExit(main())
