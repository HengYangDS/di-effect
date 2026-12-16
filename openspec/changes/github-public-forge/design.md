# Design: Publish on GitHub Alone

## Context

- The owner decided on 2026-12-16 that this repository becomes public on GitHub with its whole
  history, then 3,650 commits by 10 author addresses, and that GitHub is its only remote.
- DR-0052 of 2026-12-03 had ruled the opposite start: a separate public repository from one clean
  commit, with no `github` peer until it was admitted. Its own revisit condition names this case.
- The governed repositories publish to a `github` peer in the role `public_distribution`, mirrored
  with `accepted_ff`. The workflow and its generated form already exist here.

## Goals / Non-Goals

Goal: one forge, declared once, with the GitLab projection gone from every file that carried it.

Non-goals: the GitLab project itself, its guest runners and the local `gitlab` remote, which are
retired outside this repository; tags; a release page.

## Decisions

**D1. The peer is `github`, in `public_distribution`, mirrored `accepted_ff`.** This is the form of
the other governed repositories; the peer role, the remote name, the capabilities and the CI surface
are stated once in `.ethos/release.toml`, and every command reads them there. No `[host_profile]` is
declared: ETHOS's own branch roles govern this repository.

**D2. The GitLab projection is removed, not disabled.** A projection with no peer behind it would
still be generated and still claim a forge. The policy, the parameters, the runner declaration, the
source contract and the generated file go together, so the projection check has nothing to drift
against.

**D3. DR-0052 is superseded, and DR-0054 records this decision.** The record keeps its decision,
reason, scope and date, with the owner as decider. DR-0052's file is removed and keeps one line in
the index, as the index's own rule says. The installed ETHOS (0.2.0-beta.14) refuses a decision
record whose status is not `accepted`. Its source reads `superseded` from 2026-12-14, after
beta.15, so a later pin could keep the file marked superseded, as ETHOS keeps its own. The code, the
specs and `CONTRIBUTING.md` stay the authority for behaviour.

**D4. The secret scan of what is pushed happens before the repository is public.** The whole history
is scanned with the repository's own scanner rules; a credential found is revoked or confirmed
revoked by the owner before the visibility changes. The scan's findings are local evidence, not a
tracked file.

## Risks / Trade-offs

- The whole history becomes public: every commit message, author address and file that the history
  holds. The owner chose this knowing the counts.
- GitHub's hosted runners replace this host's guests, so verification costs GitHub's minutes and is
  no longer visible to the host-queue rules.
- A push to a new remote starts the workflow twice, once per ref; both runs are read before the
  switch is reported complete.

**D5. The form follows the governed repositories.** Counted on 2026-12-16, four of them publish to
GitHub alone, each with one `github` peer, `[release] mirror = "accepted_ff"`, `v*` protected tags
and no GitLab file; the three with a CI surface name their workflow. Two of the public ones protect
`dev` and `main` from deletion and force pushes, and `v*` tags from any change, with GitHub
rulesets; this repository takes the same two rulesets once it is public, since GitHub offers them
to a private repository only on a paid plan. That is a setting of the forge, outside the tree.

## Verification

- `ethos lane project --check` reports no drift, and no tracked governing file names GitLab.
- The repository unit tests, the Markdown and configuration gates and the full proof pass.
- After the landing, `ethos publish` reports an applied receipt for both refs, and the two GitHub
  runs of the accepted head pass.
