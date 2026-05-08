# 1. Introduction and Goals

## 1.1 Project Overview

Mealie is a **self-hosted recipe manager, meal planner, and shopping list application** (`SYSTEM_OVERVIEW.md:11`). It provides a REST API backend (FastAPI) with a reactive Vue-based frontend. Users can import recipes from URLs, manually create them, plan meals on a calendar, generate shopping lists, and organize recipes into cookbooks. It supports 40+ languages and deploys via Docker.

- **Repository**: https://github.com/mealie-recipes/mealie
- **License**: AGPL-3.0-only (`pyproject.toml:6`)
- **Version**: 3.17.0 (`pyproject.toml:3`)

## 1.2 Top Three Quality Attributes

| # | Quality Attribute | Testable Criterion |
|---|------------------|--------------------|
| 1 | **Recipe import latency** | A recipe import from a valid URL completes (HTTP 201) in under 5 seconds for the 95th percentile across the top 1,000 recipe sites supported by `recipe-scrapers`. Measured by a scheduled CI benchmark against a known list of recipe URLs. |
| 2 | **Crash recovery — recipe data durability** | A crash (process kill, power loss, container restart) during recipe creation leaves the database in a consistent state — no orphaned recipe rows without ingredients, and no duplicate partial entries. Verified by injecting faults during `POST /api/recipes` and asserting `GET /api/recipes` returns a complete initial state on restart. |
| 3 | **Search throughput** | A full-text search across 10,000 recipes returns the first page of results within 500 ms (p95) using the default SQLite backend. Measured by seeding 10k recipes and running a representative set of 100 search queries via the API. |

## 1.3 Top Three Stakeholder Groups

| Stakeholder | Goals | Key Concerns |
|-------------|-------|--------------|
| **Home Cooks** (primary users) | Import recipes from any website, organize by tags/categories, plan weekly meals, auto-generate shopping lists, share recipes with family. | Data privacy (self-hosted), import reliability, mobile-friendly UI, multi-language support. |
| **Household Administrators** (group/household managers) | Manage users, control permissions, configure webhooks/notifications, set group-wide recipe defaults, organize shared cookbooks. | Access control granularity, invitation workflow, auditability of user actions, backup/restore. |
| **System Administrators** (deployers) | Deploy via Docker, configure auth backends (LDAP/OIDC), manage storage, monitor health. | Single-command deployment, zero-downtime upgrades, configurable logging, backup/restore (`docker/Dockerfile`, `docker/docker-compose.yml`). |

## 1.4 Requirements Overview

Functional requirements are captured in the API route structure (`routes/__init__.py:20-35`) and the Core Features table in `SYSTEM_OVERVIEW.md:19-32`:

- Recipe CRUD with pagination, search, filtering
- URL import/scraping via multi-strategy pipeline
- Calendar-based meal planning with rules
- Shopping list generation from meal plans
- Cookbook curation with filter rules
- Multi-tenancy via Group + Household scoping
- JWT/OAuth2/OIDC/LDAP authentication
- OpenAI integration for image-based recipe extraction
- Event bus for webhooks and Apprise notifications
- Data export/import via ZIP
- Public recipe sharing via tokens
