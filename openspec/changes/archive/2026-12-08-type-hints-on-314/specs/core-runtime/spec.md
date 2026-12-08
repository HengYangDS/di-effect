## ADDED Requirements

### Requirement: Dependency Annotations Resolve As Python Evaluates Them

The container MUST read an injected callable's annotations as Python's own type-hint evaluation
does: a quoted or postponed annotation that names a reachable type resolves to that type, and a
class's annotations include those of its bases. A name that only a type checker can resolve MUST
leave its parameter unmarked and MUST NOT stop registration or resolution.

#### Scenario: a quoted or postponed dependency hint is injected

- GIVEN a class whose constructor names its dependency in a quoted annotation, or in a module that
  postpones annotations
- WHEN the container registers both classes and resolves the first
- THEN the constructor MUST receive an instance of the dependency

#### Scenario: a lazy forward reference breaks a cycle

- GIVEN two classes that depend on each other, one through a lazy marker that names the other in a
  string
- WHEN the container registers both and resolves the first
- THEN it MUST return an instance whose lazy dependency yields the second class

#### Scenario: a configuration class reads its bases' fields

- GIVEN a configuration class whose base declares an annotated field
- WHEN it is built from a mapping that sets the field
- THEN the field MUST take the mapping's value and its dictionary form MUST include it

#### Scenario: a name known only to type checkers does not stop resolution

- GIVEN a constructor with one injected dependency and two parameters with defaults, annotated by a
  name imported only for type checking, one alone and one inside an injection marker
- WHEN the container registers and resolves it
- THEN registration and resolution MUST succeed, the dependency MUST be injected and both
  parameters MUST keep their defaults
