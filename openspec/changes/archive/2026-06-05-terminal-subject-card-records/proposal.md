# Proposal: Terminal Subject Card Records

---

## Why

BP-034 requires subject-card schema coverage for packages, docs, datasets, features, models,
backtests, services, and hot projections. The terminal architecture already records IR families,
framework role membranes, style rows, artifact envelopes, and hot-path proof packs, but the
agent-facing subject card itself is still prose-only design intent.

This change publishes subject cards as bounded target navigation facts so humans and agents can
start from owner, contract, allowed-root, proof, evidence, and Chronicle refs without loading whole
documents, provider payloads, repository trees, or chat history.

---

## What Changes

In scope:

- Add a shared subject-card row contract and validation.
- Add terminal subject cards for package, docs, dataset, feature, model, backtest, service, and
  hot-projection subjects.
- Project those cards from the terminal architecture contract.
- Add focused contract and terminal coverage tests.

Out of scope:

- No repository-wide subject scanner.
- No proof execution or proof selection engine.
- No Pants, Dagger, MCP, data-platform, or provider activation.
- No claim that the named subjects have migrated to terminal implementation style.

---

## Capabilities

Decide the semantic `subject=` first. One active subject belongs to one owner surface and one active
change at a time. Then make the reuse decision explicit with `reuse=`.

### New Capabilities

No new capabilities.

### Modified Capabilities

- `agent-surface-contracts`: subject=terminal-subject-card-records; reuse=extend; change=publish
  BP-034 terminal subject-card records for bounded owner, contract, allowed-root, proof, evidence,
  and Chronicle navigation; facet:lifecycle=authoring,validation; facet:surface=schema;
  facet:authority=repo-local; facet:consumer=agent,human

---

## Impact

- Affected code/tests:

  - Path:

    ```text
    packages/di-effect-contracts/src/di_effect_contracts/repo/subjects/cards.py
    packages/di-effect-tooling/src/di_effect_tooling/repo/architecture/runtime/terminal_contract.py
    packages/di-effect-tooling/src/di_effect_tooling/repo/architecture/runtime/terminal/subject_cards.py
    ```

  - Path:

    ```text
    tests/unit/di_effect_contracts/test_subject_cards.py
    tests/unit/di_effect_tooling/repo/architecture/runtime/test_terminal_contract.py
    ```

- Interfaces, migrations, or operational risks:

  - Terminal architecture payload gains a `subject_cards` section.
  - The rows are target navigation facts only and do not scan the repository or execute proofs.
