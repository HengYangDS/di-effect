# Design: promotion-readiness-pipeline

---

## Design Commitments

The readiness pipeline keeps strict push as the final authority, but moves predictable failure
discovery earlier:

```text
task proof -> archive -> closeout/replay -> promotion readiness -> strict push
```

The readiness command is fail-closed. If read-only checks have not run, the payload says promotion
is blocked and points to the strict readiness command. If host-env readiness is false, external
command gates are skipped so the readiness command does not trigger another bootstrap race.

## Host Environment Boundary

The root `di-effect` wrapper previously serialized the Python host-env reconciliation phase but not
the earlier pixi or pip bootstrap path. Concurrent help or probe commands could therefore write the
same `.pixi/envs/di-effect` tree at the same time. The wrapper now holds a worktree-local bootstrap
lock around pixi install and locked-requirements pip sync, then re-checks import readiness before
writing.

This is still a local host-env mutation boundary. It does not alter repository content, providers,
OpenSpec state, branches, or generated artifacts.

## Artifact Graph

The first graph version covers the recurrent strict-push drift surfaces:

- DocOS catalog and agent manifest.
- Runbook CLI inventory.
- Hosted CI templates.
- CLI completions.
- Repo ontology compiled view.
- Quality-tool inventory.
- OpenSpec archive layout.

Each row exposes source refs, artifact refs, generator command, check command, and the strict-push
risk. The command executes only check commands when `--run-checks` is set.

## Capsule Boundary

The global execution capsule carries compact promotion-readiness state: status, ready flag, blocker
count, bounded blocker ids, required actions, artifact graph entry count, and evidence refs. Deep
context remains behind `repo autonomy promotion-readiness --run-checks --strict`.
