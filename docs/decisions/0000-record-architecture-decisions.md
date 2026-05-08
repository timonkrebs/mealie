# 0000 - Record Architecture Decisions

* **Status:** Accepted
* **Date:** 2026-05-08
* **Deciders:** Architecture Team

## Context and Problem Statement

This codebase has no formal record of architectural decisions. Future contributors cannot reconstruct the why behind structural choices. The codebase contains implicit architectural patterns (layered architecture, repository pattern, event bus, multi-tenancy) that evolved organically without documentation of the reasoning.

## Considered Options

* **Option (a): No records** — Continue without formal documentation. Risks knowledge loss as the team grows.
* **Option (b): Prose in CONTRIBUTING.md** — Single document with informal descriptions. Does not scale beyond a few decisions; no clear way to reference individual decisions.
* **Option (c): MADR v4 ADRs in `docs/decisions/`** — Each decision is a standalone numbered file with structured headings. Supports cross-referencing, superseding, and CI checks.

## Decision Outcome

Chosen option: **Option (c)**, because it provides a scalable, searchable, and reviewable record of decisions that integrates with the existing documentation structure.

### Consequences

* Good: Decisions are discoverable and reviewable in pull requests.
* Good: Old decisions can be superseded by new ADRs without editing history.
* Good: Other chapters (particularly arc42 chapter 9) can reference ADRs directly.
* Neutral: Requires discipline to write an ADR for every architectural change.
* Neutral: Requires CI to lint for required headings.

## Compliance

Reviewers reject any PR introducing architectural change without an accompanying ADR. CI lints `docs/decisions/` for required headings (Status, Context, Decision Outcome).

## Confirmation

See compliance requirement above.

## Notes

ADRs follow MADR v4 conventions as defined in ADR-0000 itself (this document).
