"""Sphinx configuration for di-effect documentation.

Responsibility: define the tracked Sphinx build configuration for repository docs.
Usage: imported by Sphinx as the ``conf.py`` entrypoint for documentation builds.
Boundary: performs deterministic local config setup only; no network access or shell execution.
"""

# ============================================================================
# Imports
# ============================================================================

import json
import os
import re
import shutil
from pathlib import Path

# ============================================================================
# Types and Constants
# ============================================================================

DOCS_REPO_URL_ENV = 'DI_EFFECT_DOCS_REPO_URL'
DOCS_LINKCHECK_IGNORE_ENV = 'DI_EFFECT_DOCS_LINKCHECK_IGNORE'
MERMAID_CMD_ENV = 'DI_EFFECT_DOCS_MERMAID_CMD'
PUPPETEER_EXECUTABLE_PATH_ENV = 'PUPPETEER_EXECUTABLE_PATH'
MERMAID_CLI_NPX_PACKAGE = '@mermaid-js/mermaid-cli@11.15.0'
MERMAID_JS_VERSION = '11.15.0'
MERMAID_ELK_VERSION = '0.2.0'
REPO_ROOT = Path(__file__).resolve().parent.parent
MERMAID_CONFIG_PATH = REPO_ROOT / '.config' / 'lint' / 'markdown' / 'mermaid.json'
MERMAID_PUPPETEER_CONFIG_PATH = (
    REPO_ROOT / '.config' / 'lint' / 'markdown' / 'mermaid.puppeteer.json'
)
PUPPETEER_EXECUTABLE_CANDIDATES = (
    Path('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'),
    Path('/Applications/Chromium.app/Contents/MacOS/Chromium'),
    Path('/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge'),
    Path('/usr/bin/chromium'),
    Path('/usr/bin/chromium-browser'),
    Path('/usr/bin/google-chrome'),
    Path('/usr/bin/google-chrome-stable'),
)
_URL_PATTERN_SPLIT_RE = re.compile(r':(?=https?://)')
_ORIGINAL_MERMAID_INSTALL_JS = None


def _resolve_mermaid_cmd() -> str:
    """Resolve the Mermaid CLI command used by sphinxcontrib-mermaid."""
    env_cmd = os.getenv(MERMAID_CMD_ENV, '').strip()
    if env_cmd:
        return env_cmd
    mmdc = shutil.which('mmdc')
    if mmdc:
        return mmdc
    npx = shutil.which('npx') or 'npx'
    return f'{npx} --yes {MERMAID_CLI_NPX_PACKAGE}'


def _load_mermaid_init_config() -> dict:
    """Load the shared Mermaid renderer configuration."""
    return json.loads(MERMAID_CONFIG_PATH.read_text(encoding='utf-8'))


def _ensure_puppeteer_executable_path() -> None:
    """Point Mermaid CLI at a local browser when the environment has not chosen one."""
    if os.getenv(PUPPETEER_EXECUTABLE_PATH_ENV, '').strip():
        return
    for candidate in PUPPETEER_EXECUTABLE_CANDIDATES:
        if candidate.exists():
            os.environ[PUPPETEER_EXECUTABLE_PATH_ENV] = str(candidate)
            return


def _patch_mermaid_js_installation() -> None:
    """Keep sphinxcontrib-mermaid from adding raw-mode JavaScript for SVG output."""
    global _ORIGINAL_MERMAID_INSTALL_JS  # noqa: PLW0603
    try:
        import sphinxcontrib.mermaid as sphinx_mermaid
    except ImportError:
        return
    if _ORIGINAL_MERMAID_INSTALL_JS is None:
        _ORIGINAL_MERMAID_INSTALL_JS = sphinx_mermaid.install_js
    sphinx_mermaid.install_js = _install_mermaid_js_for_raw_output


def _install_mermaid_js_for_raw_output(
    app: object,
    pagename: object,
    templatename: object,
    context: object,
    doctree: object,
) -> None:
    """Install Mermaid JavaScript only when Sphinx emits raw Mermaid blocks."""
    if app.config.mermaid_output_format != 'raw':
        return
    if _ORIGINAL_MERMAID_INSTALL_JS is not None:
        _ORIGINAL_MERMAID_INSTALL_JS(app, pagename, templatename, context, doctree)


def _replace_mermaid_js_listener(app: object) -> None:
    """Replace already-connected Mermaid JavaScript hooks with the SVG-safe wrapper."""
    events = getattr(app, 'events', None)
    listeners_by_event = getattr(events, 'listeners', {})
    listeners = tuple(listeners_by_event.get('html-page-context', ()))
    for listener in listeners:
        if getattr(listener, 'handler', None) is _ORIGINAL_MERMAID_INSTALL_JS:
            disconnect = app.disconnect
            disconnect(listener.id)
            connect = app.connect
            connect('html-page-context', _install_mermaid_js_for_raw_output)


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
mermaid_cmd = _resolve_mermaid_cmd()
mermaid_output_format = 'svg'
mermaid_params = [
    '--puppeteerConfigFile',
    str(MERMAID_PUPPETEER_CONFIG_PATH),
    '--configFile',
    str(MERMAID_CONFIG_PATH),
]
mermaid_init_config = _load_mermaid_init_config()
mermaid_version = MERMAID_JS_VERSION
mermaid_include_elk = True
mermaid_elk_version = MERMAID_ELK_VERSION
mermaid_fullscreen = False
copybutton_prompt_text = r'>>> |\.\.\. |\$ '
copybutton_prompt_is_regexp = True
templates_path: list[str] = []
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
html_static_path: list[str] = []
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
    _ensure_puppeteer_executable_path()
    _patch_mermaid_js_installation()
    _replace_mermaid_js_listener(app)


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
