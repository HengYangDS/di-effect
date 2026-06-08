di-effect Documentation
=======================

Welcome to the **DI + Effect** documentation hub. Start from a role or task, expand to the owning
authority surface, and use broad indexes only after the owner is clear. Documentation here is a
knowledge sedimentation system: rough evidence, current authority, derived views, and archives have
different jobs.

How This Site Is Organized
--------------------------

.. list-table::
   :header-rows: 1
   :widths: 20 50 30

   * - Section
     - Purpose
     - Audience
   * - **Getting Started**
     - Onboarding, contributing guide, documentation overview
     - New developers
   * - **Architecture**
     - Derived architecture reading surfaces: topology, layers, type system, lifecycle
     - Architects, senior devs
   * - **Guides**
     - How-to guides, data platform, usage patterns
     - All developers
   * - **Decisions**
     - ADRs and DECs — binding design records
     - All contributors
   * - **Operations**
     - CI contracts, recovery, continuity, closeout, blueprint execution
     - Maintainers, leads
   * - **Planning**
     - Historical planning evidence and transition routing
     - Maintainers, auditors
   * - **Studies**
     - Exploratory research (platform, vendors, domain)
     - Researchers
   * - **API Reference**
     - Sphinx reference projection over package docstrings
     - Developers
   * - **Generated Views**
     - Derived catalogs, inventories, coverage matrices, and summaries
     - Maintainers, Agents

Quick Start Paths
-----------------

- **New Contributor** → :doc:`guides/onboarding/getting-started` → :doc:`guides/onboarding/how-to-read`
- **Spec Author** → :doc:`guides/reference/spec-workflow` → ``openspec/specs/README.md``
- **Operator** → :doc:`guides/reference/runbook-registry` → :doc:`operations/ci-contract`
- **Architecture Reviewer** → :doc:`architecture/README` → :doc:`decisions/README`
- **Documentation Maintainer** → :doc:`guides/reference/documentation-operating-model` → :doc:`portal/README`

.. toctree::
   :maxdepth: 2
   :caption: Getting Started

   README
   guides/onboarding/getting-started
   guides/onboarding/how-to-read
   guides/onboarding/doc-structure
   guides/onboarding/guidelines-overview
   guides/onboarding/rules-overview

.. toctree::
   :maxdepth: 2
   :caption: Architecture (Derived)

   architecture/README
   architecture/framework-overview
   architecture/architecture-layers
   architecture/type-system
   architecture/implementation-reference
   architecture/lifecycle-and-diagnostics
   architecture/planning-boundary

.. toctree::
   :maxdepth: 2
   :caption: Guides

   guides/README

.. toctree::
   :maxdepth: 2
   :caption: Decisions

   decisions/README
   decisions/adr/README
   decisions/dec/README

.. toctree::
   :maxdepth: 2
   :caption: Operations

   operations/ci-contract
   operations/ci-checklist
   operations/agentic-workspace
   operations/deployment-checklist
   operations/registry-guide
   operations/continuity/cross-dialog-continuity-protocol
   operations/continuity/execution-checkpoint-log-template
   operations/closeout/operational-closeout-pilot-checklist-and-dry-run
   operations/closeout/design-prep-terminal-absorption
   operations/blueprint/README
   planning/README

.. toctree::
   :maxdepth: 2
   :caption: Reference

   guides/reference/README
   guides/reference/documentation-operating-model
   guides/reference/spec-workflow
   guides/reference/runbook-registry
   guides/reference/repo-governance-operating-model
   guides/reference/modern-tooling-replacement-matrix

.. toctree::
   :maxdepth: 2
   :caption: Studies (Exploratory)

   studies/README
   studies/research-lifecycle
   studies/dossiers/README
   studies/dossiers/dolphindb-evaluation
   studies/dossiers/platform-governance-patterns
   studies/archive/README

.. toctree::
   :maxdepth: 2
   :caption: API Reference

   api/index

.. toctree::
   :maxdepth: 1
   :caption: Navigation & Portal

   portal/README

.. toctree::
   :maxdepth: 1
   :hidden:
   :caption: All Docs

   _generated/all_docs
   _generated/decision-changelog
   _generated/decision-coverage-matrix
   _generated/decision-graph
   _generated/governance_mapping
   _generated/quality_tooling_inventory
   _generated/repo_ontology_summary
