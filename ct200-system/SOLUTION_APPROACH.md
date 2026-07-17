# Solution Approach

## Objective

The goal of this project is to transform structured medical-device requirement text into useful QA test-case ideas. The solution combines document parsing, version-aware storage, and LLM-driven generation under a small API layer.

## Core design decisions

### 1. Parse content into a structured tree

The parser reads markdown headings and builds a hierarchy of nodes. This allows the system to preserve section structure rather than treating the document as flat text.

Why this matters:
- QA generation benefits from context and section boundaries
- The system can reason about parent/child relationships
- It becomes easier to track what changed between versions

### 2. Version the document instead of overwriting it

Each ingestion creates a new document version rather than replacing the previous one. This makes historical review and change tracking possible.

Why this matters:
- Teams can compare versions safely
- Generated outputs can be tied to the exact content snapshot they were based on
- Future staleness checks become meaningful

### 3. Use logical keys for cross-version matching

Nodes are matched across versions using a logical key derived from their heading path. This avoids accidental merges caused by fuzzy text matching and makes the mapping deterministic.

Why this matters:
- The system can identify whether a section is unchanged, added, or removed
- The behavior is explainable and auditable

### 4. Keep the LLM output structured and validated

The system sends a prompt to the LLM and expects JSON output. The response is normalized and validated before it is stored.

Why this matters:
- Prevents malformed outputs from being saved silently
- Keeps downstream consumers consistent
- Makes it easier to evolve the test-case schema later

### 5. Store generations with snapshots

Each generation is stored with a snapshot of the nodes it was based on. This helps the project detect when content drifted after generation.

Why this matters:
- Generated test cases remain traceable to their source content
- Staleness detection can be implemented without relying on live DB state alone

## Implementation flow

1. Load a document and ingest it into the database as a new version.
2. Parse the markdown into a node tree.
3. Create a selection of relevant nodes.
4. Send the selected content to the LLM.
5. Validate the returned JSON.
6. Save the generation alongside node snapshots.
7. Retrieve or re-check the generation later if needed.

## Current strengths

- Clear separation between parsing, versioning, generation, and storage
- FastAPI endpoints for interacting with the workflow
- Simple local storage model that is easy to inspect and evolve
- Regression tests covering key parsing and normalization logic

## Future improvements

- Replace the JSON file store with a database-backed generation store
- Add more comprehensive API and integration tests
- Introduce better retry and fallback behavior for LLM failures
- Add a UI for browsing versions and selections
- Improve staleness detection with richer content-diff logic
