# Tasks

## 1. Move the tool pins

- [x] 1.1 Raise `uv` to 0.13.10 in `.config/mise/config.toml` and its lock `.config/mise/mise.lock`; done when
      `mise install --locked` installs it and `uv --version` reads 0.13.10 in the lane.
- [x] 1.2 Raise `import-linter` to 2.17, `ruff` to 0.17.6 and `ty` to 0.0.112 in the group `check`, and answer
      what the new releases report; done when `ruff check`, `ruff format --check`, `ty check` over the package
      sources and `lint-imports` pass in the lane.

## 2. Relock the workspace

- [x] 2.1 Relock `uv.lock` in two passes (upgrade without the extra `openmetadata` and its conflicts, then lock
      with both restored), and state the method beside the conflicts in `pyproject.toml`; done when
      `uv lock --check` passes, no package's newest locked version is lower than in `4f52848d1`'s lock, only
      the seven packages named in the design keep a second version for the `openmetadata` resolution, and
      `openmetadata-ingestion` is at 2.1.1.0.

## 3. Check the whole

- [x] 3.1 Run the thirteen gates that run alone (`config-quality`, `source-integrity`, `openspec`,
      `docs-registry`, `schemas`, `markdown-links`, `prose`, `dependency-declarations`, `import-contracts`,
      `lint`, `types`, `source-format`, `markdown-lint`) on the lane's working tree; done when all thirteen
      pass on the tree that is committed.
