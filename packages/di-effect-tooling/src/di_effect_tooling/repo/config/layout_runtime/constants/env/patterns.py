"""Config env parsing and validation regex constants.

Responsibility: own reusable regexes for env and compose inspection.
Usage: import from config env checks and env inspection helpers.
Boundary: regex constants only; path constants live in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

import re

# ============================================================================
# Types and Constants
# ============================================================================

TOOLS_COMPOSE_ENV_REF_PATTERN = re.compile(r'(?<!\$)\$\{([A-Z0-9_]+)(?::-[^}]*)?\}')
TOOLS_ENV_INLINE_DEFAULT_PATTERN = re.compile(r'(?<!\$)\$\{([A-Z0-9_]+):-([^}]*)\}')
TOOLS_ENV_JINJA_ENV_VAR_PATTERN = re.compile(r'env_var\(\s*[\'\"]([A-Z0-9_]+)[\'\"]\s*\)')
TOOLS_ENV_JINJA_ENV_VAR_DEFAULT_PATTERN = re.compile(r'env_var\(\s*[\'\"]([A-Z0-9_]+)[\'\"]\s*,')
COMPOSE_NUMERIC_HOST_PORT_PATTERN = re.compile(r'^-\s*[\'\"]?(\d+):(\d+)[\'\"]?\s*$')
HOST_PORT_VALUE_PATTERN = re.compile(r'^([^:]+):(\d+)$')
MSSQL_DSN_SERVER_PATTERN = re.compile(r'(?:^|;)Server=([^;,]+)(?:,(\d+))?(?:;|$)', re.IGNORECASE)
ENV_DEMO_PASSWORD_URL_PATTERN = re.compile(r'://[^:@/\s]+:password@', re.IGNORECASE)
ENV_DEMO_PASSWORD_DSN_PATTERN = re.compile(r'(?:^|[;])PWD=password(?:[;]|$)', re.IGNORECASE)
ENV_SECTION_SEPARATOR_RE = re.compile(r'^#\s*=+\s*$')
ENV_SECTION_TITLE_RE = re.compile(r'^#\s+(.+?)\s*$')
TOOLS_PYTHON_ENV_DEFAULT_PATTERNS = (
    re.compile(r'get_env\(\s*[\'\"]([A-Z0-9_]+)[\'\"]\s*,\s*default\s*=\s*[\'\"][^\'\"]+[\'\"]'),
    re.compile(r'get_env\(\s*[\'\"]([A-Z0-9_]+)[\'\"]\s*,\s*default\s*=\s*(?:True|False)'),
    re.compile(r'get_env_int\(\s*[\'\"]([A-Z0-9_]+)[\'\"]\s*,\s*default\s*=\s*-?\d+'),
)
