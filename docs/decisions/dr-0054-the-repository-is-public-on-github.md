---
subject: di-effect:decision:the-repository-is-public-on-github
role: decision
state: canonical
decision_id: DR-0054
decision_status: accepted
date: 2026-12-16
relations:
  current_owner:
    - ../../.ethos/release.toml
  supersedes: DR-0052
---

# DR-0054: The Repository Is Public on GitHub, With Its Whole History

This repository is published on GitHub with its whole history, and GitHub is its only forge. It
supersedes DR-0052, which had chosen a separate public repository that would start from one clean
commit.

## Context

DR-0052 of 2026-12-03 carried the owner's ruling of 2026-11-17: the repository may be published to
a public forge, starting from one commit in a new repository, so that no old commit and no old
author address becomes public. It named its own revisit: a different start chosen by the owner.

Until this decision the repository published to one GitLab peer, whose pipeline ran on the host's
guest runners. GitHub held an empty private repository of the same name, and the generated GitHub
workflow already ran the same verification as the GitLab pipeline.

## Decision

- The owner decided on 2026-12-16 to push the whole history to that GitHub repository, to make it
  public, and to keep GitHub as the only remote. The history then held 3,650 commits by 10 author
  addresses; 7 commits touch a line that names one private repository and 8 one that names another.
  The owner was told these counts before deciding. The head tree names neither.
- `.ethos/release.toml` declares one peer, `github`, in the role `public_distribution`, mirrored
  `accepted_ff`, as the other governed repositories declare theirs. The GitLab peer, its projection
  and its generated pipeline are removed.
- Before the repository becomes public, the whole pushed history is scanned for secrets with this
  repository's scanner rules. A credential found is revoked, or confirmed revoked, by the owner
  before the visibility changes.
- Each push is still ETHOS's publication after a landing; the visibility change and the retirement
  of the GitLab project are the owner's decisions, taken one by one.

## Alternatives Rejected

- **One clean commit in a new repository (DR-0052).** It kept the old history private, at the cost
  of a second repository, an archive that the new one never reads, and release notes that say what
  is missing. The owner chose the whole history instead.
- **Both forges, as the other governed repositories publish.** The owner asked for GitHub alone, and
  the GitLab pipeline needed the host's guest runners, which a public repository does not need.
- **A package index.** The owner named a forge.

## Consequences and Boundary

- The verification runs on GitHub's hosted runners: on a push to `dev`, `main`, a proposal branch
  or a `v*` tag, on a pull request, and when started by hand. Nothing runs on the host's guests for
  this repository.
- What the history holds becomes public: commit messages, author addresses and the files of every
  commit, including those that later commits removed.
- Not in scope: tags and release pages, a package index, and the GitLab project and its runners.

## Evidence and Revisit

The counts above were read on 2026-12-16 at `dev` `b414616ae`. The secret scan of that history and
its classification are local evidence of the session that ran them, not tracked here. The repository
owner took the decision on 2026-12-16.

Revisit if a second forge is wanted again, or if a secret found in the history cannot be revoked.
