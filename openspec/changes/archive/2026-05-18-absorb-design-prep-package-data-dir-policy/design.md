# Design: absorb-design-prep-package-data-dir-policy

---

## Context

The retained design-prep `package_data_layout.toml` mixed a valid new package module directory
constraint with stale deletion of current package-root release-history constraints. Current `dev`
already enforces release-history root-file policy through `forbidden_root_files` and
`forbidden_root_file_stems`; those constraints must stay authoritative.

---

## Goals / Non-Goals

**Goals:**

- Make `forbidden_dir_names` an executable package data-layout policy.
- Reject tracked `docs/` directories under package module roots.
- Preserve current release-history package-root constraints.

**Non-Goals:**

- Copying the retained TOML wholesale.
- Removing package-root changelog/release-history protections.
- Changing wheel include behavior.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - Active change folder under `openspec/changes/`.
  - Capability delta for `package-isolation`.
  - Official archive workflow for closeout.

- Repo-local extensions retained:

  - `.config/tooling/repo/package_data_layout.toml` as the machine policy source.
  - `.config/tooling/repo/design_prep_resolutions.toml` as the retained design-prep accounting
    ledger.

---

## Decisions

- Treat `forbidden_dir_names` as optional in the parser so existing temporary policy fixtures do not
  break.
- Report only forbidden directories that contain tracked files and are not Python package
  directories.
- Keep the existing static-payload issue alongside the new forbidden-directory issue when both
  apply.

---

## Risks / Trade-offs

- Risk: a package might intentionally carry a Python package named `docs`. Mitigation: directories
  with a tracked `__init__.py` remain valid code namespaces.
- Risk: a package might intentionally carry module-local static docs. Mitigation: authored package
  docs belong in package README/release-history or repository docs; module-root docs create
  installable package payload ambiguity.
- Risk: duplicate findings for a forbidden docs directory containing static files. Mitigation: the
  two findings represent different contracts: forbidden directory naming and static payload
  placement.

---

## Migration Plan

- Add parser field and module scan check.
- Update tracked policy with `forbidden_dir_names = ["docs"]`.
- Add focused tests.
- Validate OpenSpec, unit tests, package layout gate, and design-prep reports.

---

## Open Questions

- None.
