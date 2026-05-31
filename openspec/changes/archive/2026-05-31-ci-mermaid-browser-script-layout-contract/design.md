# Design: CI Mermaid Browser Script Layout Contract

---

## Context

The previous resource-guard change created a tracked script boundary for hosted Mermaid browser
bootstrap. That fixed hosted runner resource behavior, but left one governance projection stale:
`.config/tooling/repo/config_layout.toml` still enumerated the old CI script set.

The right owner is the existing config-layout policy. Adding a parallel exception or weakening the
layout check would create a second authority for `.config/ci/scripts`, so this change updates the
policy and its snapshot test directly.

## Approach

- Register `.config/ci/scripts/install_mermaid_browser.sh` in `ci.required_files`.
- Register `install_mermaid_browser.sh` in `[ci.subdirs.scripts].allowed_files`.
- Update the config-layout unit test so the exact script tuple reflects the governed inventory.
- Add an OpenSpec scenario under the hosted Mermaid browser bootstrap requirement so future script
  boundaries must remain registered in config-layout policy.

## Validation Shape

The focused regression proof is the config-layout unit test that failed remotely. The broader proof
keeps the previously touched CI runtime projection tests in the same focused run because they own
the script call order that introduced this script boundary.
