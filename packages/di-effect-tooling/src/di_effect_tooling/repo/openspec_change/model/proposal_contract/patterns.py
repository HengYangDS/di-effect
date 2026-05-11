"""Proposal capability contract parsing patterns."""

# ============================================================================
# Imports
# ============================================================================

import re

from di_effect_tooling.repo.openspec_change.metadata.capabilities import (
    MODIFIED_CAPABILITIES_SECTION,
)
from di_effect_tooling.repo.openspec_change.metadata.capabilities import NEW_CAPABILITIES_SECTION

# ============================================================================
# Types and Constants
# ============================================================================

CAPABILITY_SECTION_RE = re.compile(
    rf'(?ms)^#{{2,3}}\s+(?P<title>{re.escape(NEW_CAPABILITIES_SECTION)}|{re.escape(MODIFIED_CAPABILITIES_SECTION)})\s*$'
    r'(?P<body>.*?)(?=^#{2,3}\s+|\Z)'
)
CAPABILITY_BULLET_RE = re.compile(
    r'(?m)^-\s+(?:`(?P<quoted>[a-z0-9][a-z0-9-]*)`|(?P<plain>[a-z0-9][a-z0-9-]*))'
    r'(?:\s*:\s*(?P<meta>.+))?$'
)
PRIMARY_INVARIANT_RE = re.compile(
    r'primary invariant\s*=\s*(?P<value>[^;]+?)(?:\s*;|$)',
    re.IGNORECASE,
)
SUBJECT_RE = re.compile(
    r'subject\s*=\s*`?(?P<value>[a-z0-9][a-z0-9._/-]*)`?(?:\s*;|$)',
    re.IGNORECASE,
)
REUSE_RE = re.compile(
    r'reuse\s*=\s*(?P<value>[^;]+?)(?:\s*;|$)',
    re.IGNORECASE,
)
CHANGE_RE = re.compile(
    r'change\s*=\s*(?P<value>[^;]+?)(?:\s*;|$)',
    re.IGNORECASE,
)
REASON_RE = re.compile(
    r'reason\s*=\s*(?P<value>[^;]+?)(?:\s*;|$)',
    re.IGNORECASE,
)
FACET_METADATA_RE = re.compile(
    r'facet:(?P<axis>[a-z0-9][a-z0-9-]*)\s*=\s*(?P<values>[^;]+?)(?:\s*;|$)',
    re.IGNORECASE,
)
