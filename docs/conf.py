"""Sphinx configuration for di-effect documentation."""

import warnings

from sphinx.deprecation import RemovedInSphinx80Warning

warnings.filterwarnings('ignore', category=RemovedInSphinx80Warning)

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
]

autodoc_typehints = 'description'
autodoc_member_order = 'bysource'
napoleon_google_docstring = True
napoleon_numpy_docstring = True

myst_enable_extensions = ['colon_fence']
myst_heading_anchors = 6
myst_heading_slug_func = 'myst_parser.mdit_to_docutils.base.default_slugify'

templates_path = ['_templates']
exclude_patterns = ['_build', 'Thumbs.db', '.DS_Store']

source_suffix = {
    '.rst': 'restructuredtext',
    '.md': 'markdown',
}

root_doc = 'index'
master_doc = 'index'

html_theme = 'sphinx_rtd_theme'
html_static_path = ['_static']
html_permalinks_icon = '#'

suppress_warnings = [
    'toc.not_included',
    'myst.xref_missing',
    'myst.unknown',
]
linkcheck_report_timeouts_as_broken = True
linkcheck_ignore = [
    r'http://192\.168\.64\.101:18086/.*',
]


def setup(app):
    """Register a no-op Mermaid lexer to silence highlighting warnings."""
    from typing import ClassVar

    from pygments.lexer import RegexLexer
    from pygments.token import Text
    from sphinx.highlighting import lexers

    class MermaidLexer(RegexLexer):
        name = 'Mermaid'
        aliases: ClassVar = ['mermaid']
        tokens: ClassVar = {'root': [(r'.+', Text)]}

    lexers['mermaid'] = MermaidLexer()

    def _force_permalink_icon(app):  # type: ignore[no-untyped-def]
        # Override RTD's FontAwesome permalink icon so it renders without special fonts.
        app.config.html_permalinks_icon = '#'

    app.connect('builder-inited', _force_permalink_icon)
