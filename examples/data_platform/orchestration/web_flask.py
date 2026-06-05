"""Data-platform WSGI orchestration example.

Responsibility:
    Demonstrate local health and metadata endpoints for a factor-service shaped WSGI app.
Usage:
    Run with ``di-effect repo workflow data-platform examples --example
    examples.data_platform.orchestration.web_flask``.
Boundary:
    Minimal WSGI smoke only; web servers, deployment, and provider orchestration stay outside.
"""

# ============================================================================
# Imports
# ============================================================================

from examples.data_platform.orchestration._web_flask.runner import run_web_flask_demo

# ============================================================================
# Main
# ============================================================================


def main() -> object:
    """Run the example."""
    return run_web_flask_demo()


# ============================================================================
# Entrypoint
# ============================================================================

if __name__ == '__main__':
    raise SystemExit(main())
