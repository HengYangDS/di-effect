di-effect Documentation
=======================

Welcome to the DI+Effect documentation hub. This site provides a curated entry point into our
comprehensive documentation suite.

Two Document Types
------------------

**SSOT (Single Source of Truth)** - Normative design documentation with formal, binding, versioned design decisions.
Location: ``docs/ssot/``

**Research** - Exploratory investigation documentation with informal, evaluative, evolving research notes.
Location: ``docs/research/``

**Relationship**: Research findings generate evidence -> SSOT captures binding decisions via ADRs.

Quick Start Paths
-----------------

- **New Developer**: :doc:`QUICKSTART` → :doc:`ssot/core/00/01_QUICK_START`
- **Technical Architect**: :doc:`ARCHITECTURE` → :doc:`ssot/core/01/01_LAYERS_DSL`
- **Researcher**: :doc:`research/README` → Explore findings

.. toctree::
   :maxdepth: 2
   :caption: Getting Started

   README
   QUICKSTART
   examples
   ARCHITECTURE
   CONTRIBUTING

.. toctree::
   :maxdepth: 2
   :caption: API Reference

   api/index

.. toctree::
   :maxdepth: 1
   :caption: Portal

   portal/README

.. toctree::
   :maxdepth: 1
   :caption: Guidelines

   rules/README
   rules/guidelines/index

.. toctree::
   :maxdepth: 1
   :caption: Release

   release/README

.. toctree::
   :maxdepth: 2
   :caption: Research (Exploratory)

   research/README

.. toctree::
   :maxdepth: 2
   :caption: SSOT (Normative)

   ssot/index

.. toctree::
   :maxdepth: 1
   :hidden:
   :caption: All Docs

   _generated/all_docs
   _generated/governance_mapping
   _generated/quality_tooling_inventory
   _generated/quality_tooling_inventory.host
