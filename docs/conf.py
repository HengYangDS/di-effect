"""Sphinx configuration for di-effect documentation."""

project = "di-effect"
author = "di-effect"
release = "dev"
version = release

extensions = [
    "myst_parser",
]

templates_path = ["_templates"]
exclude_patterns = ["_build", "Thumbs.db", ".DS_Store"]

source_suffix = {
    ".rst": "restructuredtext",
    ".md": "markdown",
}

root_doc = "index"
master_doc = "index"

html_theme = "sphinx_rtd_theme"
html_static_path = ["_static"]

suppress_warnings = ["toc.not_included"]
