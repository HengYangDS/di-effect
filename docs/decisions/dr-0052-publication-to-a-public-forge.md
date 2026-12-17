---
subject: di-effect:decision:publication-to-a-public-forge
role: decision
state: canonical
decision_id: DR-0052
decision_status: superseded
date: 2026-12-03
relations:
  current_owner:
    - ../../.ethos/release.toml
  superseded_by: DR-0054
  restored_from: 9a63f4e0b:docs/decisions/dr-0052-publication-to-a-public-forge.md
---

# DR-0052: The Repository May Be Published to a Public Forge

> Superseded by [DR-0054](dr-0054-the-repository-is-public-on-github.md) on 2026-12-16. This
> record no longer governs.

## Context

> Superseded by [DR-0054](dr-0054-the-repository-is-public-on-github.md) on 2026-12-16. This
> record no longer governs.

The owner ruled on 2026-11-17 that this repository may be published to a public forge, and that his
private repositories may not, and that nothing of them may leave with it. A draft Change,
`public-publication`, was written the same day on a work lane to hold what has to be true first. It
was never admitted, and it never reached `dev`: it existed only on the lane
`work/serena-activation-ownership-20261008`, and the design of `tooling-core-runtime-convergence`
still names it for what it holds.

A Change with no tasks cannot live on `dev`. The whole-repository proof selects a Change whose
status is in progress or which has no tasks, and reports the Change as gapped with five artifact
gaps; the CI job that proves a pipeline runs the proof without naming a Change, so it stops at the
same five. That was the state of `dev` on 2026-12-03 until the draft `ruling-and-code-repairs` was
closed. So the ruling is carried here, and the Change is formed when the owner admits it.

## Decision

> Superseded by [DR-0054](dr-0054-the-repository-is-public-on-github.md) on 2026-12-16. This
> record no longer governs.

- The public repository starts from one commit, the tree of the first public release, and holds no
  earlier history. The owner chose this on 2026-11-17 among three histories: that one; the commits
  up to `v0.4.0`, which hold no private name, followed by one commit; and the whole history, as the
  governed open repositories mirror theirs. With one commit neither the name of a private repository
  nor an author address of the old history becomes public, and no old commit needs a scan.
- Development goes on in that repository alone. It is governed and mirrored to both forges in the
  shared form, and its release declaration names the `github` peer. The present repository becomes a
  private archive that the new one never reads, as the owner's film repositories were published.
- The public tree says what it does not hold: the tags `v0.3.0` and `v0.4.0` and the commits behind
  the changelog stay in the archive, so the changelog and the release notes of those versions say
  that their history is not public.
- The first public release is 0.5.0 or a later one. Nothing is published before the owner admits the
  Change.
- Before the first push, one scan of exactly what is pushed, which is one tree: the secret scanner,
  with a rule file that names the dotted policy keys of the registry file so that its report is
  empty when nothing is wrong; a search for the private names, which counts none; and a list of
  every host and address in the tracked files, each classed as public or removed.
- Each push, tag and release page is the owner's act. This record prepares it and pushes nothing.

## Alternatives Rejected

> Superseded by [DR-0054](dr-0054-the-repository-is-public-on-github.md) on 2026-12-16. This
> record no longer governs.

- **The whole history, as the governed open repositories mirror theirs.** A mirror carries every
  commit and every author address of the old history; the owner chose the one-commit start over it
  on 2026-11-17.
- **The commits up to `v0.4.0`, then one commit.** Those commits hold no private name, but they hold
  the author addresses and the history that the one-commit start does not carry.
- **A package index.** The owner named a forge.
- **Publishing from this repository's own remote.** The history would carry the private name and the
  earlier addresses, and the archive would stay reachable.

## Consequences and Boundary

> Superseded by [DR-0054](dr-0054-the-repository-is-public-on-github.md) on 2026-12-16. This
> record no longer governs.

- The `github` peer of this repository waits on this decision: a peer mirrors the whole history,
  which the one-commit start forbids. Reviewed on 2026-12-03, earlier than the 2026-12-05 date the
  item carried; the outcome is that no peer is added now.
- The draft that lived only on the 10-08 work lane is retired into this record. The five other
  drafts that lane held were older copies of Changes that have since been completed on `dev`.
- Not in scope: a package index; the private repositories; a rewrite of the history of the present
  repository.
- Open for the owner, when the repository is formed: the account and the name of the public
  repository, and the name under which the present one is archived.

## Evidence and Revisit

> Superseded by [DR-0054](dr-0054-the-repository-is-public-on-github.md) on 2026-12-16. This
> record no longer governs.

Read on 2026-11-17 at the lane head `f1df91d64`: the licence is Apache-2.0 in `LICENSE` and in the
manifests of the packages; no tracked file of that head named a private repository, and none did at
the tag `v0.4.0`, because the archive was redacted on 2026-11-16 (commit `1b4929add`); a dry run of
the scan over every tracked file of `58fea1652` found no credential, and the secret scanner's six
findings were all dotted policy key names in one registry file. Those facts describe that head. The
scan of the tree of the release commit is the one that counts.

Revisit when the owner admits the Change; when the first public release is prepared; or if the owner
chooses a different start for the public history.
