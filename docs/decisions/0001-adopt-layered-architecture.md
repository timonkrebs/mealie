# 0001 - Adopt Layered Architecture

* **Status:** Accepted
* **Date:** 2026-05-08
* **Deciders:** Architecture Team

## Context and Problem Statement

The `mealie` backend has grown organically into a ~30k-line Python codebase. Imports cross package boundaries in many directions, making it difficult to reason about dependencies, test in isolation, or refactor safely. Without an explicit architecture, every new feature adds coupling in unpredictable directions.

## Decision Outcome

Adopt a **classical layered architecture** for `mealie/`. Layer order (top to bottom):

| Layer | Directory | Responsibility |
|-------|-----------|---------------|
| 1 (top) | `mealie.routes` | FastAPI controllers — thin HTTP handlers, validation, response serialization |
| 2 | `mealie.services` | Business logic — orchestrates repos, publishes events, runs scrapers |
| 3 | `mealie.repos` | Data access — repository pattern with generic CRUD, scoping, pagination |
| 4 (bottom) | `mealie.db` | SQLAlchemy ORM models, session factory, Alembic migrations |

### Cross-cutting packages (importable by any layer; must NOT import any application layer)

| Package | Responsibility |
|---------|---------------|
| `mealie.schema` | Pydantic DTOs — request/response shapes, pagination, search |
| `mealie.core` | Settings, security (JWT, LDAP, OIDC), dependency injection, exceptions, logging |
| `mealie.pkgs` | Generic utilities — cache keys, image processing, safe HTTP, filesystem stats |

### Dependency rules

1. **Strictly downward**: a layer may import any layer below it. E.g. `routes → services`, `routes → repos`, `routes → db` are all allowed; `services → routes` is forbidden.
2. **Cross-cutting**: any layer may import any cross-cutting package. Cross-cutting packages MUST NOT import any application layer (routes, services, repos, db).
3. **`pkgs` purity**: `pkgs` is the lowest-level utility bucket. It MUST NOT import `schema` or `core` (or any application layer).
4. **Transitivity**: if X may import Y and Y may import Z, then X → Z is allowed.

### Diagram

```
┌──────────────────────────────────────────────────────┐
│                     mealie.routes                     │
├──────────────────────────────────────────────────────┤
│                    mealie.services                    │
├──────────────────────────────────────────────────────┤
│                     mealie.repos                      │
├──────────────────────────────────────────────────────┤
│                       mealie.db                       │
└──────────────────────────────────────────────────────┘
         ↕ (any layer)     ↕ (any layer)    ↕ (any layer)
    ┌──────────────┐  ┌──────────────┐  ┌──────────────┐
    │ mealie.schema│  │  mealie.core │  │  mealie.pkgs  │
    └──────────────┘  └──────────────┘  └──────────────┘
          cross-cutting       cross-cutting       cross-cutting
```

## Considered Options

* **Option (a): Status quo (no rule).** No explicit architecture. Every PR introduces ad-hoc imports. The codebase continues to drift.
* **Option (b): Infer layering from current imports.** Would legitimise every existing violation as "correct by precedent", freezing today's drift into the rule.
* **Option (c): Classical layered architecture with cross-cutting set (this ADR).** A clean separation that maps to the existing package structure and can be enforced mechanically.

## Consequences

* Good: Dependency direction is predictable — reviewers check one thing: "does this import go upward?"
* Good: Cross-cutting packages (`schema`, `core`, `pkgs`) are clearly separated from application logic.
* Good: Import-linter can enforce every forbidden direction mechanically.
* Neutral: Existing violations must be grandfathered (tracked via `ignore_imports`) and closed progressively.
* Neutral: Refactors that move code between layers may require updating contracts.

## Compliance

`pyproject.toml` contains `[tool.importlinter.contracts]` blocks, one per forbidden direction. CI runs `uv run lint-imports`. A new violation causes RED; a grandfathered violation being removed (re-import) passes.

## Confirmation

Reviewers reject any PR that adds an import in a forbidden direction without an accompanying ADR amendment. CI enforces via import-linter in `.github/workflows/test-backend.yml` (job `tests`, step `Import Linter (layering contracts)`), invoked by `.github/workflows/pull-requests.yml` on every PR to `mealie-next`.

## Notes

Layer names match directory names under `mealie/`. If a package is renamed, this ADR and all contracts must be updated in the same commit.
