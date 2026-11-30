# Tasks

## 1. Records

- [x] 1.1 Amend DR-0001 to DR-0011 for units U32, U40, U42 to U48, items 6, 9, 10, 17, 21, 22 and 23,
      decisions 1, 3, 4, 5 and 17, and the lines that U3, U5, U6, U21 and item 3 left stale; done
      when each record's Decision states the ideal, its difference has left "Evidence and Revisit",
      and it has one dated change-table line.
- [x] 1.2 Amend DR-0016 to DR-0031 for units U19, U33 (DR-0020), U37, U39, U49 to U55 and the DR-0023
      row of U32, items 2, 3, 5, 7, 8, 12, 18, 19 and 20, and decisions 1, 7, 9, 13 and 16; done
      when the same holds for each.
- [x] 1.3 Amend DR-0034 to DR-0037 for units U17, U31, U34, U35 and U41, items 1, 4, 13 to 16 and 24,
      and decisions 6, 8 and 19, with the lines that item 14 and item 21 left stale in them; remove
      the kernel grammar from `packages/README.md` and the name `Chronicle` from the three
      docstrings of `di_effect_core.events.bus`; done when the same holds for each and the docstring
      edits change no code.

## 2. Specs

- [x] 2.1 Write the delta that removes `pipeline-ir` "Substrait-Based Logical Query IR" and the delta
      that restates `ir-governance` "Substrait Logical Boundary" to the target architecture contract
      that the code builds; done when `openspec validate --strict` passes and the simulated archive
      leaves both specs valid.

## 3. The whole

- [x] 3.1 Add one changelog line under "Changed"; done when the documentation gates pass.
- [x] 3.2 Run the gates that run alone on the lane's working tree; done when all pass on the tree
      that is committed.

## Workflow follow-up

- Record in the proposal of `ruling-and-code-repairs`, in a commit of its own after this Change's,
  that the amendment of DR-0040 and DR-0041 waits with the second entry of U18 (design, Decision 5).
- The whole proof, the landing and the publication by ETHOS's flow; then the archive of this Change.
