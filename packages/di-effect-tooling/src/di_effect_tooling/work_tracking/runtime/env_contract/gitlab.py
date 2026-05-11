"""GitLab work-tracking env contract constants.

Responsibility: Define canonical GitLab env names used by work-tracking adapters and CLI workflows.
Usage: Import from GitLab-specific provider or validation code.
Boundary: Constants only; no runtime behavior.
"""

# ============================================================================
# Types and Constants
# ============================================================================

GITLAB_URL_ENV = 'DI_EFFECT_GITLAB_URL'
GITLAB_TOKEN_ENV = 'DI_EFFECT_GITLAB_TOKEN'  # noqa: S105
GITLAB_PROJECT_ID_ENV = 'DI_EFFECT_GITLAB_PROJECT_ID'
GITLAB_TIMEOUT_ENV = 'DI_EFFECT_GITLAB_TIMEOUT_SECONDS'
GITLAB_TIMEOUT_DEFAULT = 20
GITLAB_REQUIRED_ENV = (
    GITLAB_URL_ENV,
    GITLAB_TOKEN_ENV,
    GITLAB_PROJECT_ID_ENV,
)
