# Proposal: close-design-prep-terminal-absorption

---

## Why

The retained `task/kernel-convergence-design-prep` worktree has served as a quarry for terminal
dual-rail design, coordination hardening, storage health, and extraction-ledger work. Keeping it as
an unbounded dirty worktree after its material has been classified creates repeated context load,
recurring empty sibling residue, and ambiguity between current py36+ LTS truth and P312 target
design.

---

## What Changes

In scope:

- Add a terminal absorption plan for the retained design-prep ledger so all 1389 dirty paths have a
  disposition account.
- Add a tracked planning document that records the extracted useful facts, py36 candidate queue,
  post-LTS deferred pack, and final retirement criteria.
- Implement `di-effect repo cleanup worktree-residue` so empty repo-named sibling residue can be
  audited and removed safely instead of repeatedly rediscovered by coordination status.
- Keep P312 target material non-executable under current py36+ LTS.

Out of scope:

- Wholesale merging dirty design-prep files.
- Promoting Python 3.12+, Pants, Dagger, SeaTunnel, OpenMetadata, or terminal package topology to
  current support.
- Force-removing the retained dirty design-prep worktree without preservation evidence.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `control-plane-coordination`: subject=design-prep-terminal-coordination; reuse=extend;
  change=retained design-prep quarry gains terminal disposition accounting and safe sibling residue
  cleanup; facet:lifecycle=runtime,archive; facet:surface=cli,schema
- `kernel`: subject=p312-deferred-lts-boundary; reuse=extend; change=current LTS keeps design-prep
  terminal material as dispositioned evidence rather than executable P312 support;
  facet:lifecycle=validation,archive; facet:surface=schema
- `data-platform`: subject=data-platform-deferred-design-pack; reuse=extend;
  change=quant/data-platform target material from design-prep remains deferred pack evidence until
  governed activation; facet:lifecycle=validation,archive; facet:surface=schema

---

## Impact

- Affected code/tests:

  - `di_effect_tooling.repo.cleanup.worktree_residue`
  - `di_effect_tooling.repo.cleanup.cli.worktree_residue`
  - `di_effect_tooling.repo.task_branch.design_prep_terminal`
  - `di_effect_tooling.repo.task_branch.cli.design_prep_terminal`
  - command-plane registry extensions
  - focused unit tests

- Interfaces, migrations, or operational risks:

  - Worktree residue cleanup is dry-run by default and only removes paths classified
    `safe_to_delete` when `--apply` is explicit.
  - Design-prep terminal planning is read-only and writes only a coordination report.
