# 13. FAQ

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../03_GLOSSARY.md](../03_GLOSSARY.md)

> **Section goal**: answer 10 key questions (dep/R/ctx/Success naming decisions)

### Q1: Why use `dep` instead of `dependencies`?

#### A\*\*: 3 characters symmetric with `ctx`; high-frequency usage benefits from brevity. \*\*See

Section 2.3, Section 11.1

### Q2: What is the difference between `R` and `ctx`?

**A**: **Type-level vs value-level**: R is the generic parameter (`Effect[R, E, T]`), ctx is the
runtime value (`_run(ctx: R)`). Analogy: R = "car" type, ctx = "my red Tesla" instance. **See**
Section 2.4, Section 8.1

### Q3: Why Success/Failure instead of Ok/Err?

**A**: **Enterprise self-documentation**: code reviews are instantly clear; onboarding is easier;
long-term readability. Ok/Err assumes Rust knowledge and can be ambiguous. **See** Section 2.2

### Q4: Will `dep` and `ctx` be confused?

**A**: No. **Different layers**: dep = DI metadata layer (infrastructure team), ctx = Effect layer
(application developers). **See** Section 2.4

### Q5: What does `Effect[R, E, T]` mean?

**A**: **Initials**: R = Requirement (dependencies), E = Error, T = Type (value). Mnemonic: R-E-T.
**See** Section 8.1

### Q6: When to use `Computation` vs `Effect`?

**A**: **Pure vs policy**: Effect = pure business logic composition; Computation = policy wrapper
over Effect with DI metadata, compilation hooks, and adapter policies (requires dep metadata).
Relationship: `Computation = Effect + metadata/policy`. **See** Section 2.3, ADR-002

### Q7: Why forbid `IoC`?

**A**: **Precision**: IoC is too abstract (design principle); DI is concrete (implementation).
Martin Fowler: "DI is a form of IoC." Analogy: say "singleton pattern" rather than "design pattern."
**See** Section 1.1

### Q8: Why single-letter `R,E,T` instead of `Ctx, Err, Type`?

**A**: **Initials tradition**: (1) matching initials (2) FP standard (Haskell/Scala/Rust) (3)
concise (4) type/value separation (R vs ctx) (5) consistency. v2.2 deprecated the multi-letter Ctx
scheme. **See** Section 8.1, ADR-002

### Q9: How to find terms quickly?

**A**: Use `Ctrl+F`, check Section 12 quick maps, or use the quick index at the top.

### Q10: "See" vs "Reference"?

**A**: No essential difference. Use "See" for cross-links; "Reference" for ADRs. The goal is fast
navigation.

---
