# Appendix B: Glossary

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../03_EXAMPLES_FAQ_APPENDIX.md](../03_EXAMPLES_FAQ_APPENDIX.md)

| Term             | Definition                                                            |
| ---------------- | --------------------------------------------------------------------- |
| **DI**           | Dependency Injection (DI)                                             |
| **Effect**       | Pure composition abstraction (ctx + Result)                           |
| **Computation**  | Policy wrapper over Effect + dependency metadata + extension hooks    |
| **Monad**        | Type constructor that satisfies left/right identity and associativity |
| **flat_map**     | Monad flat_map (>>=)                                                  |
| **Result[E, T]** | Sum type (Success/Failure)                                            |
| **Injector**     | Dependency injector (resolver)                                        |
| **Scope**        | Dependency lifecycle strategy                                         |
| **Lazy[T]**      | Lazy proxy (breaks cycles)                                            |

- **Copyright**: (c) 2026 di-effect Project
- **License**: Apache 2.0
- **Maintenance**: Active Development
