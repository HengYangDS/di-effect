# Documentation Portal

This guide captures the portal setup work that complements the SSOT roadmap. It focuses on the
Sphinx/Read the Docs pipeline, versioning conventions, search, and API reference generation.

---

## Scope

- Sphinx site configuration and build commands.
- Versioning conventions for tagged releases.
- Search configuration and optional integrations.
- API reference generation from docstrings.

---

## Versioning

- Release versions come from Git tags (for example, `v0.3.0`).
- Read the Docs builds versions per tag; the repo does not store versioned copies under `docs/`.
- For local previews, build the docs from the tag you want to validate.

---

## Search

- Sphinx builds a local search index for the HTML site by default.
- Optional: wire Algolia DocSearch for hosted search (external configuration).
- Keep anchors stable by using consistent headings and avoiding renames.

---

## API Reference

- Autodoc is enabled in `docs/conf.py`.
- API entry point: `docs/api/index.rst`.
- Run `python -m scripts.run.run_docs` to build the API reference locally.

---

## CI Integration

- CI workflows are currently disabled; run doc checks locally (`run_doc_checks`,
  `check_doc_metrics`, or RUN-01).
- Linkcheck remains a scheduled-only job when CI is re-enabled.
