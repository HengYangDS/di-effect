"""Public call-oriented AST issue rule models.

Responsibility: Define reusable rule shapes for module-attribute call checks and trivial private-wrapper checks.
Usage: Import from `patterns` and policy collectors that bind AST issue rules.
Boundary: Data models only; no AST walking or filesystem behavior.
"""

# ============================================================================
# Imports
# ============================================================================

import ast
from collections.abc import Callable
from collections.abc import Set

from di_effect_foundation.runtime.attrs import frozen

# ============================================================================
# Public API
# ============================================================================


@frozen
class AttributeCallIssueRule:
    """One ``module_alias.attribute(...)`` issue rule."""

    attribute_name: str
    module_aliases: Set[str]
    issue_label: str


@frozen
class PrivateCallWrapperIssueRule:
    """One trivial private-wrapper issue rule."""

    helper_name_resolver: Callable[[ast.AST], str | None]
    issue_label_builder: Callable[[str], str]
