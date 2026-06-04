# Design

## Problem

The previous closeout needed manual intervention because the GitLab runner kept old Python image
containers alive while dependency bootstrap retried slow external downloads. The durable defect is
not that a network request can fail; it is that CI template bootstrap still allows important network
choices to live in scattered inline shell snippets.

## Decision

1. Python package bootstrap remains owned by `.config/ci/scripts/install_python_dependencies.sh`.
   The helper exports `PIP_INDEX_URL` and `UV_DEFAULT_INDEX` from one CI input
   (`DI_EFFECT_CI_PYTHON_INDEX_URL`) and passes `--default-index` to `uv pip install`. GitLab hosted
   templates and local emulators set that input explicitly because the local runner topology
   benefits from the configured mirror. Hosted GitHub can override or inherit the default PyPI
   index.
1. Release-binary bootstrap moves to `.config/ci/scripts/install_ci_binary_tool.sh`. The helper
   accepts tool name, version, archive name, URL, archive kind, archive member, and binary name. It
   downloads through `download_file.sh` into `var/cache/ci-tools`, extracts or copies into
   `var/tools/ci/tools`, and links the executable into `var/tools/ci/bin`.
1. Hosted CI templates use the helper for `actionlint`, `taplo`, `shfmt`, and `gitleaks`. GitLab
   dependency cache includes `var/cache/ci-tools`, so retrying a job or running the next job on the
   same ref can reuse the archive. GitHub uses the same helper and stable binary path so the
   template surface stays aligned even when cache behavior differs by provider.
1. GitLab default proof lanes, including the local emulator, use the non-slim `python:3.12` runtime
   image. The default proof path must not cold-depend on apt network bootstrap just to obtain git or
   CA certificates before repo-owned checks can run.

## Alternatives Rejected

- **Only warm runner images**: useful operationally, but not repo-governed and invisible to commit
  gates.
- **Add per-tool scripts for every binary**: repeats the same cache/download/extract semantics.
- **Hardcode PyPI mirror inside uv commands only**: fixes the observed runner but leaves pip and uv
  with split authority.
- **Keep the local GitLab emulator on `python:3.12-slim`**: preserves a smaller image but makes the
  local parity proof depend on apt availability before it can test repo bootstrap behavior.
