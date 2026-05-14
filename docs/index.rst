di-effect Documentation
=======================

Welcome to the **DI + Effect** documentation hub — the single entry point for all project
knowledge, from onboarding to deep architecture reference.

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
     - CI contracts, deployment, blueprint execution
     - Maintainers, leads
   * - **Studies**
     - Exploratory research (platform, vendors, domain)
     - Researchers
   * - **API Reference**
     - Auto-generated module docs
     - Developers

Quick Start Paths
-----------------

- **New Developer** → :doc:`onboarding/getting-started`
- **Technical Architect** → :doc:`architecture/architecture-layers`
- **Researcher** → :doc:`studies/README`
- **Operator** → :doc:`operations/ci-contract`

.. toctree::
   :maxdepth: 2
   :caption: Getting Started

   README
   onboarding/getting-started
   onboarding/contributing
   onboarding/how-to-read
   onboarding/doc-structure
   onboarding/guidelines-overview
   onboarding/rules-overview

.. toctree::
   :maxdepth: 2
   :caption: Architecture (Derived)

   architecture/README
   architecture/framework-overview
   architecture/architecture-layers
   architecture/type-system
   architecture/implementation-reference
   architecture/lifecycle-and-diagnostics
   architecture/implementation-roadmap

.. toctree::
   :maxdepth: 2
   :caption: Guides

   guides/README

.. toctree::
   :maxdepth: 2
   :caption: Decisions

   adr/README
   dec/README

.. toctree::
   :maxdepth: 2
   :caption: Operations

   operations/ci-contract
   operations/ci-checklist
   operations/agentic-workspace
   operations/deployment-checklist
   operations/registry-guide
   operations/blueprint/README
   planning/README

.. toctree::
   :maxdepth: 2
   :caption: Studies (Exploratory)

   studies/README
   studies/platform/index
   studies/vendors/index

.. toctree::
   :maxdepth: 2
   :caption: API Reference

   api/index

.. toctree::
   :maxdepth: 1
   :caption: Navigation & Portal

   zones/README
   portal/README

.. toctree::
   :maxdepth: 1
   :hidden:
   :caption: All Docs

   _generated/all_docs
   _generated/catalog_nav
   _generated/governance_mapping
   _generated/quality_tooling_inventory
