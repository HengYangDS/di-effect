"""Solutions Layer: Minimal WSGI example for orchestration.

Architecture Layer: Solutions (Application Scenarios)
Scenario: WSGI health and metadata endpoint for factor services
Reference: ADR-035 (Orchestration adapter contract)

Run: python -m examples.orchestration.web_flask
"""

# ============================================================================
# Imports
# ============================================================================

from examples.orchestration._web_flask.app import app
from examples.orchestration._web_flask.runner import run_web_flask_demo

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'app',
    'run_web_flask_demo',
]

# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Exercise the app without a server."""
    return run_web_flask_demo()


if __name__ == '__main__':
    raise SystemExit(main())
