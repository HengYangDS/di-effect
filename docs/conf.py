"""Sphinx configuration for di-effect documentation.

Responsibility: define the tracked Sphinx build configuration for repository docs.
Usage: imported by Sphinx as the ``conf.py`` entrypoint for documentation builds.
Boundary: performs deterministic local config setup only; no network access or shell execution.
"""

# ============================================================================
# Imports
# ============================================================================

import os
import re
import warnings

from sphinx.deprecation import RemovedInSphinx80Warning

# ============================================================================
# Bootstrap
# ============================================================================

warnings.filterwarnings('ignore', category=RemovedInSphinx80Warning)

# ============================================================================
# Types and Constants
# ============================================================================

DOCS_REPO_URL_ENV = 'DI_EFFECT_DOCS_REPO_URL'
DOCS_LINKCHECK_IGNORE_ENV = 'DI_EFFECT_DOCS_LINKCHECK_IGNORE'
_URL_PATTERN_SPLIT_RE = re.compile(r':(?=https?://)')
project = 'di-effect'
author = 'di-effect'
release = 'dev'
version = release
extensions = [
    'myst_parser',
    'sphinx.ext.autodoc',
    'sphinx.ext.autosummary',
    'sphinx.ext.napoleon',
    'sphinx.ext.viewcode',
    'sphinxcontrib.mermaid',
    'sphinx_design',
    'sphinx_copybutton',
]
autodoc_typehints = 'description'
autodoc_member_order = 'bysource'
napoleon_google_docstring = True
napoleon_numpy_docstring = True
myst_enable_extensions = [
    'colon_fence',
    'substitution',
    'tasklist',
    'fieldlist',
    'deflist',
]
myst_fence_as_directive = ['mermaid']
myst_heading_anchors = 6
myst_heading_slug_func = 'myst_parser.mdit_to_docutils.base.default_slugify'
mermaid_init_js = 'mermaid.initialize({startOnLoad:true});'
copybutton_prompt_text = r'>>> |\.\.\. |\$ '
copybutton_prompt_is_regexp = True
templates_path = ['_templates']
exclude_patterns = [
    '_build',
    '_meta',
    '_generated/catalog_nav.rst',
    'api/_autosummary/*',
    'Thumbs.db',
    '.DS_Store',
]
source_suffix = {
    '.rst': 'restructuredtext',
    '.md': 'markdown',
}
root_doc = 'index'
master_doc = 'index'
html_theme = 'furo'
html_static_path = ['_static']
html_permalinks_icon = '#'
html_theme_options = {
    'navigation_with_keys': True,
}
suppress_warnings = [
    'toc.not_included',
    'myst.xref_missing',
]
linkcheck_report_timeouts_as_broken = True

# ============================================================================
# Public API
# ============================================================================


def setup(app: object) -> None:
    """Apply final Sphinx app configuration hooks."""
    _ = app


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_docs_repo_url() -> str:
    """Resolve the repository URL without hardcoding one hosting provider."""
    env_url = os.getenv(DOCS_REPO_URL_ENV, '').strip()
    if env_url:
        return env_url

    ci_project_url = os.getenv('CI_PROJECT_URL', '').strip()
    if ci_project_url:
        return ci_project_url

    github_server = os.getenv('GITHUB_SERVER_URL', '').strip()
    github_repository = os.getenv('GITHUB_REPOSITORY', '').strip()
    if github_server and github_repository:
        return '{}/{}'.format(github_server.rstrip('/'), github_repository)
    return ''


def _resolve_linkcheck_ignore() -> list:
    """Resolve optional linkcheck ignore patterns from environment variables."""
    raw = os.getenv(DOCS_LINKCHECK_IGNORE_ENV, '').strip()
    if not raw:
        return []
    if ';' in raw:
        tokens = raw.split(';')
    elif os.pathsep == ':' and '://' in raw:
        tokens = _URL_PATTERN_SPLIT_RE.split(raw)
    else:
        tokens = raw.split(os.pathsep)

    patterns = []
    for token in tokens:
        pattern = token.strip()
        if pattern and pattern not in patterns:
            patterns.append(pattern)
    return patterns


# ============================================================================
# Module State
# ============================================================================

_docs_repo_url = _resolve_docs_repo_url()
if _docs_repo_url:
    html_theme_options['footer_icons'] = [
        {
            'name': 'Repository',
            'url': _docs_repo_url,
            'html': '<span>repo</span>',
            'class': '',
        },
    ]
linkcheck_ignore = _resolve_linkcheck_ignore()
