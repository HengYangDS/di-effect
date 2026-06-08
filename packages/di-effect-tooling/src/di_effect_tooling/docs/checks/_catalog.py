"""Internal command catalog and planning contracts for documentation checks.

Responsibility: centralize docs-check command identifiers, thresholds, and shared type aliases for sibling helpers.
Usage: import from sibling docs-check planning, scope, governance, and content helpers.
Boundary: internal constants and lightweight planning contracts only; no command execution or filesystem mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Callable
from collections.abc import Sequence
from typing import TypedDict

from di_effect_tooling.repo.policy.contracts.root_guidance import ROOT_GUIDANCE_DOC_TARGETS

# ============================================================================
# Types and Constants
# ============================================================================

_CONTENT_DOC_FORMAT = 'doc-format'
_CONTENT_MARKDOWN_LINE_BREAKS = 'markdown-line-breaks'
_CONTENT_MARKDOWN_MATH_FORMULAS = 'markdown-math-formulas'
_CONTENT_MARKDOWN_REFERENCE_LABELS = 'reference-labels'
_CONTENT_NATIVE_MARKDOWN = 'native-markdown'
_CONTENT_DOC_ANCHORS = 'doc-anchors'
_CONTENT_HEADING_NUMBERING = 'heading-numbering'
_CONTENT_DOC_SIDECARS = 'doc-sidecars'
_CONTENT_MARKDOWN_STRUCTURE = 'markdown-structure'
_CONTENT_MERMAID_LABEL_LENGTH = 'mermaid-label-length'
_CONTENT_DOC_IMPORTS = 'doc-imports'
_CONTENT_DOC_MODULES = 'doc-modules'
_CONTENT_TOML_HELPER_USAGE = 'toml-helper-usage'
_CONTENT_LYCHEE_LINK_PROBE = 'link-probe'
_QUALITY_DOC_DEPTH = 'doc-depth'
_QUALITY_DOC_FRESHNESS = 'doc-freshness'
_QUALITY_SSOT_METADATA = 'ssot-metadata'
_QUALITY_MARKDOWN_FORMAT = 'markdown-format'
_QUALITY_MARKDOWN_FORMAT_IDEMPOTENCE = 'markdown-format-idempotence'
_QUALITY_MARKDOWN_LINT = 'markdown-lint'
_QUALITY_DOC_METRICS = 'doc-metrics'
_QUALITY_NO_CJK = 'no-cjk'
_QUALITY_DOC_SIZE = 'doc-size'
_QUALITY_DOC_UNIQUENESS = 'doc-uniqueness'
_MARKDOWN_EOF = 'normalize.markdown.eof'
_MARKDOWN_FILENAME_CASING = 'filename-casing'
_OPAQUE_STAGE_MARKERS = 'di_effect_tooling.repo.policy.checks.cli.governance.language.stage_markers'
_DOC_AUTO_BLOCKS = 'auto-blocks'
_DOC_REFERENCE_BREAKS = 'normalize.markdown.reference-breaks'
_DOC_COMPACT_METRICS = 'normalize.markdown.compact-metrics'
_DOC_NAMING = 'naming'
_DOC_PATH_GUIDANCE = 'path-guidance'
_DOC_STRUCTURE_BOUNDARIES = 'structure-boundaries'
_DOC_REGISTRY = 'registry-validation'
_DOC_ORPHAN = 'registry-orphans'
_DOC_CONTRACTS = 'contracts'
_ACTIVE_DOC_SPEC_LINKS = 'active-doc-links'
_AGENT_BACKEND_CONTRACT = 'di_effect_tooling.repo.control_plane.checks.guidance.backend'
_AGENT_GUIDE_CONTRACT = 'di_effect_tooling.repo.control_plane.checks.guidance.guide'
_MARKDOWN_FORMAT_RUN = 'di_effect_tooling.docs.quality.markdown.formatting'
_VALE_RUN = 'di_effect_tooling.docs.quality.prose.vale'
_DOCS_LINKCHECK = 'di_effect_tooling.docs.cli.build'
_LYCHEE_CONFIG = '.config/tooling/docs/lychee.toml'
_MAX_INLINE_DOC_COUNT = 200
_LYCHEE_EXCLUDED_PATH_PARTS = frozenset(
    {
        '.git',
        '.tox',
        '.venv',
        '_generated',
        'build',
        'dist',
        'node_modules',
        'var',
        'venv',
    }
)
_DOC_PATH_GUIDANCE_EXACT_PATHS = frozenset(ROOT_GUIDANCE_DOC_TARGETS)
_DOC_PATH_GUIDANCE_PREFIXES = (
    'docs/',
    'examples/',
    'openspec/',
    'rules/',
    'skills/',
    'tools/',
)
_AGENT_BACKEND_CONTRACT_EXACT_PATHS = frozenset({'AGENTS.md', 'README.md'})
_AGENT_BACKEND_CONTRACT_PREFIXES = (
    'docs/',
    'openspec/changes/',
    'openspec/specs/',
    'rules/',
    'skills/',
    'tools/mcp/',
)
_AGENT_GUIDE_CONTRACT_EXACT_PATHS = frozenset({'AGENTS.md', 'rules/README.md'})
_AGENT_GUIDE_CONTRACT_PREFIXES = ('rules/agents/',)
ScopeCommandBuilder = Callable[[Sequence[str]], list[str]]
OptionalInt = int | None
OptionalBool = bool | None
OptionalStr = str | None

# ============================================================================
# Public API
# ============================================================================


class Step(TypedDict):
    """Normalized documentation-check step."""

    label: str
    command: list[str]
