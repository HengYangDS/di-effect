# GitLab CI Failure Triage

- **Status**: Active
- **Last Updated**: 2026-04-17
- **Reference map**: [CI Contract](ci-contract.md)

Use this runbook when hosted GitLab CI disagrees with local validation, when `dev` and `master`
show different hosted outcomes, or when one hosted job fails after a same-SHA sibling job already
passed.

See also: [CI Execution Checklist](ci-checklist.md).

## Scope

- Project: `cfi-data-foundation/di-effect`
- Primary hosted refs: `dev`, `master`
- Primary hosted surface: GitLab pipelines and jobs
- Current project runner family: `orbstack-linux-arm64-docker`

This runbook is repository-specific. Commands below assume repo root and working `glab`
authentication.

---

## First Principle: Compare the SHA Before the Branch

Never treat `dev` green and `master` red as a branch semantic problem until both refs are proven to
point at the same commit.

```bash
git fetch origin dev master
git rev-parse dev master origin/dev origin/master

REPO='cfi-data-foundation/di-effect'
PROJECT='cfi-data-foundation%2Fdi-effect'

glab ci list -R "$REPO" --per-page 10
glab ci status -R "$REPO" -b dev
glab ci status -R "$REPO" -b master

glab api "projects/$PROJECT/pipelines?ref=dev&per_page=1"
glab api "projects/$PROJECT/pipelines?ref=master&per_page=1"
```

Interpretation rules:

1. If the refs are on different SHAs, compare the SHAs first and ignore old-red pipeline noise.
1. If the refs are on the same SHA, compare the failing job name and its trace before changing
   code.
1. A same-SHA mismatch can still happen because of diff/ref-sensitive logic or infrastructure
   flakiness, so branch name alone is not sufficient evidence.

---

## Core Commands

### Pipeline and job discovery

```bash
REPO='cfi-data-foundation/di-effect'
PROJECT='cfi-data-foundation%2Fdi-effect'

glab ci list -R "$REPO" --per-page 10
glab ci status -R "$REPO" -b dev
glab ci status -R "$REPO" -b master

PIPELINE_ID=1698
glab api "projects/$PROJECT/pipelines/$PIPELINE_ID/jobs"
```

### Job trace retrieval

Use `glab ci trace` for finished jobs and the raw trace API for still-running jobs.

```bash
JOB_ID=12560

glab ci trace "$JOB_ID" -R "$REPO" | tail -n 200
glab api "projects/$PROJECT/jobs/$JOB_ID/trace" | tail -n 200
glab api "projects/$PROJECT/jobs/$JOB_ID"
```

### Job retry and cancel

```bash
JOB_ID=12560
glab api -X POST "projects/$PROJECT/jobs/$JOB_ID/retry"

JOB_ID=12538
glab api -X POST "projects/$PROJECT/jobs/$JOB_ID/cancel"
```

---

## Triage Order

1. Confirm local and remote refs point at the SHAs you think they do.
1. Confirm the latest hosted pipelines for `dev` and `master`.
1. Enumerate jobs for the failing pipeline.
1. Read the failing job trace before making edits.
1. Classify the failure as one of:

   - repository correctness issue
   - OpenSpec lifecycle issue
   - archive/materialized-doc formatting drift
   - infrastructure or runner flake

1. Choose the smallest recovery action that matches the trace:

   - fix tracked files and re-push
   - archive the completed OpenSpec change
   - normalize the generated Markdown/spec file
   - cancel/retry the failed or hung job
   - restore runner availability

Do not change code just because one hosted job is red. The trace must justify the class of fix.

---

## Failure Classes and Actions

| Trace / symptom                                                                             | Meaning                                                                           | Action                                                                                                             |
| ------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------ |
| `dev` green, `master` red, but the refs are on different SHAs                               | You are comparing different code, not different branch semantics                  | Fast-forward `master` to the green `dev` SHA, push, and judge only the new `master` pipeline                       |
| `OpenSpec Change Completeness ... all tasks are complete; archive the change ...`           | The active change is complete and must leave `openspec/changes/`                  | Run `python -m scripts.maintenance.archive_openspec_change <slug> --yes`, then re-run OpenSpec checks              |
| `File ".../spec.md" is not formatted` or `end-of-file-fixer` modifies the materialized spec | Archive output is semantically correct but not normalized to repo Markdown policy | Run `python -m scripts.run.run_markdown_format <file>` and `python -m pre_commit run --files <file>`, then re-push |
| `Get "https://proxy.golang.org/...": EOF` inside `gitleaks` install                         | Hosted dependency fetch flake, not repository content failure                     | Retry the `gitleaks` job; only change code if the retry still fails with a deterministic repository finding        |
| `apt-get install ... Killed` in `tests` or `architecture`                                   | Container or host resource/infrastructure issue before the real proof starts      | Retry the failed job; if the replacement hangs silently for minutes, cancel and retry once more                    |
| Hosted job runs far longer than the sibling ref on the same SHA and produces no new trace   | Likely hung environment provisioning or stalled package install                   | Cancel the job and retry it; do not edit repository files until the replacement shows a deterministic failure      |
| Pipeline pending/reconnecting and the project runner is offline                             | Runner service is unavailable                                                     | Recover the runner first, then retry affected jobs or rerun the pipeline                                           |

Two concrete signatures observed during the 2026-04-17 stabilization run were:

1. `gitleaks` failed on `master` because Go dependency fetch returned `EOF`, while `dev` on the
   same SHA passed after a retry-equivalent rerun.
1. `architecture` and `tests` on `dev` failed before proofs started because `apt-get install`
   stalled or was `Killed`; retrying the jobs recovered the pipeline without any code change.

---

## Runner Recovery

Use runner recovery only when hosted jobs are pending/reconnecting or `glab api "runners/<id>"`
shows the runner offline.

```bash
docker ps -a | rg gitlab-runner-di-effect-orbstack
docker start gitlab-runner-di-effect-orbstack
glab api "runners/7"
```

Recovery rules:

1. Restore runner health before retrying jobs.
1. If a runner restart happens mid-pipeline, re-check each affected job status before taking any
   code action.
1. Record runner outages separately from repository regressions.

---

## Local Confirmation Before Re-push

When the trace points to repository correctness rather than infrastructure, confirm locally before
another hosted push.

```bash
openspec validate --changes
python -m scripts.checks.check_openspec_change_completeness
python -m scripts.run.run_policy --mode fast --changed-only
python -m pre_commit run --files <path>
```

Use the smaller file-scoped confirmation when the hosted failure is limited to one
materialized Markdown/spec file. Use the broader changed-only policy check when OpenSpec, CI, or
policy surfaces moved together.

---

## Retry Policy

Retry is the correct first action when the trace shows external or host-environment instability:

- network EOF while downloading dependencies
- container package installation killed by the system
- long silent package-install hangs
- runner offline or reconnecting

Retry is not the correct first action when the trace shows deterministic repository issues:

- OpenSpec completeness demands archive
- Markdown/spec formatting drift
- policy assertions against tracked files
- genuine test assertion failures

One safe heuristic:

1. If the failing job never reached repository proof execution, prefer retry.
1. If the failing job reached repository proof execution and emitted a deterministic file or
   contract finding, fix the repo first.
