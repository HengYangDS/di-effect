# Design

## Context

See `proposal.md` — Why. What shapes the approach:

- The cooldown is the resolver's, not a step someone remembers. The root sets `uv`'s
  `exclude-newer = "24 hours"` and `.config/mise/config.toml` sets `minimum_release_age = "24h"`
  with `locked = true`, so an eligible release is taken by the resolver and an ineligible one is
  refused by it.
- The two Forge files are generated. `.config/checks/ci-projection/policy.toml` names
  `compiler.source = ".config/ci/pipeline.cue"` and `compiler.common = ".config/ci/verification.cue"`,
  and the installed reference states that the model and compiler are not repository source members.
  The `source-integrity` gate proves both files equal what that model compiles to, so a hand edit is
  refused by the proof rather than caught in review.
- The installed template is what pins the GitHub actions. All three `uses:` commits are the same in
  the installed resources of ETHOS 0.2.0-beta.13, beta.14 and beta.15.

## Goals / Non-Goals

**Goals:**

- Every pin the repository owns, and every resolution in the lock, names the newest stable release
  the declared cooldown admits.
- Each pin keeps one owner, and a pin this repository does not own is left to its owner with a
  record.

**Non-Goals:**

- Moving the ETHOS runtime pin. It is a pre-release the governance tool owns, and a pre-release
  moves through the Change that governs it, not through a supply refresh.
- Moving the template's action commits, or copying the template into the repository to own them.
- Raising a declared floor. A floor states what the code needs, and a refresh proves no new need.
- Changing the cooldown span or making it a checklist.

## Decisions

### D1 — The pins this repository owns move; the template's action commits stay with ETHOS

`.config/mise/config.toml` owns Python, `uv`, gitleaks and the ETHOS pin; `.config/ci/verification.toml`
owns the Mise release both Forges install. Those move here. The three `uses:` commits are not
declared in any repository file: `actions/checkout` and `actions/upload-artifact` already name their
latest releases, and `jdx/mise-action` names v5.3.0, whose newest released tag is v5.6.1 and whose
newest tag older than the cooldown is v5.6.0. Moving it would mean patching the installed template,
which the repository's own rule forbids; the divergence is recorded with the template's owner
instead. The alternative — a repository-local copy of `verification.cue` — would make this
repository a second source for a template ETHOS upgrades, and is refused on that ground.

### D2 — The generated files are regenerated, never edited

Both Forge files come from one projection patch that `ethos lane project` produces.

### D3 — One direction of derivation, then the gates

The declares move first, then `uv lock --upgrade`, then `mise lock`, then the projection apply. Each
step is checked by the gate that owns it: `toolchain-setup` renders the setup task,
`source-integrity` compares the generated files with the compiled model, and `behavior` runs the
suite on the locked interpreter. `declared-supply` binds the cooldown mechanism and the pin
ownership to tests, so this change reads that mechanism's result rather than re-deriving publication
ages by hand.

## Risks / Trade-offs

- A newer patch can carry a regression. The proof runs on the exact commit before landing, and each
  pin is one line, so the rollback is the preimage commit.
- Python 3.14.10 to 3.14.11 stays inside the declared `>=3.14,<3.15` range; no declared range moves.

## Migration

None. No public API, no declared dependency floor and no package source changes.
