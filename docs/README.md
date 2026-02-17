# Docs

The documentation entry point is `docs/index.rst` (Sphinx + MyST).
The SSOT corpus lives under `docs/ssot/`.
Independent research notes live under `docs/research/`.

Build the site with RUN-16 (`python -m scripts.run.run_docs`) after installing
`docs/requirements.txt` (install helper, not SSOT). Output goes to
`var/artifacts/docs/html/` and is not committed to the repo.
