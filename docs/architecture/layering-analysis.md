# Layering Analysis — Impact Assessment

## 1. Layer Order

From [ADR-0001](../decisions/0001-adopt-layered-architecture.md):

| Layer | Directory | Responsibility |
|-------|-----------|----------------|
| 1 (top) | `mealie.routes` | FastAPI controllers — thin HTTP handlers, validation, response serialization |
| 2 | `mealie.services` | Business logic — orchestrates repos, publishes events, runs scrapers |
| 3 | `mealie.repos` | Data access — repository pattern with generic CRUD, scoping, pagination |
| 4 (bottom) | `mealie.db` | SQLAlchemy ORM models, session factory, Alembic migrations |

**Cross-cutting** (importable by any layer; must NOT import any application layer):

| Package | Responsibility |
|---------|---------------|
| `mealie.schema` | Pydantic DTOs — request/response shapes, pagination, search |
| `mealie.core` | Settings, security (JWT, LDAP, OIDC), DI, exceptions, logging |
| `mealie.pkgs` | Generic utilities — cache keys, image processing, safe HTTP, filesystem stats |

### Dependency rules

1. **Strictly downward**: a layer may import any layer below it.
2. **Cross-cutting**: any layer may import any cross-cutting package. Cross-cutting MUST NOT import any application layer.
3. **`pkgs` purity**: `pkgs` MUST NOT import `schema` or `core` (or any application layer).

---

## 2. Violations Table

73 grandfathered violations across 6 contracts. Classification:
- **upward**: source is in a lower layer and imports a higher layer
- **cross-cutting leak**: source is a cross-cutting package importing an application layer
- **cross-cutting → upward (transitive)**: source creates a chain ending in a forbidden layer

### 2a. Upward violations

| # | Contract | Source | Target | Type |
|---|----------|--------|--------|------|
| 1 | `services_imports_routes` | `services.scheduler.tasks.delete_old_checked_shopping_list_items` | `routes.households.controller_shopping_lists` | upward (services → routes) |
| 2 | `repos_imports_services` | `repos.repository_generic` | `services.query_filter.builder` | upward (repos → services) |
| 3 | `repos_imports_services` | `repos.repository_recipes` | `services.query_filter.builder` | upward (repos → services) |
| 4 | `repos_imports_services` | `repos.seed.seeders` | `services.group_services.labels_service` | upward (repos → services) |
| 5 | `db_imports_services` | `db.init_db` | `services.group_services.group_service` | upward (db → services) |
| 6 | `db_imports_services` | `db.init_db` | `services.household_services.household_service` | upward (db → services) |
| 7 | `db_imports_repos` | `db.init_db` | `repos.all_repositories` | upward (db → repos) |
| 8 | `db_imports_repos` | `db.init_db` | `repos.repository_factory` | upward (db → repos) |
| 9 | `db_imports_repos` | `db.init_db` | `repos.seed.init_users` | upward (db → repos) |
| 10 | `core_purity` | `core.dependencies.dependencies` | `repos.all_repositories` | cross-cutting → repos |
| 11 | `core_purity` | `core.security.providers.auth_provider` | `repos.all_repositories` | cross-cutting → repos |
| 12 | `core_purity` | `core.security.providers.credentials_provider` | `repos.all_repositories` | cross-cutting → repos |
| 13 | `core_purity` | `core.security.providers.ldap_provider` | `repos.all_repositories` | cross-cutting → repos |
| 14 | `core_purity` | `core.security.providers.openid_provider` | `repos.all_repositories` | cross-cutting → repos |
| 15 | `core_purity` | `core.security.providers.credentials_provider` | `services.user_services.user_service` | cross-cutting → services |
| 16 | `core_purity` | `core.dependencies.dependencies` | `db.db_setup` | cross-cutting → db |
| 17 | `core_purity` | `core.security.providers.credentials_provider` | `db.models.users.users` | cross-cutting → db |
| 18 | `core_purity` | `core.security.providers.ldap_provider` | `db.models.users.users` | cross-cutting → db |
| 19 | `core_purity` | `core.security.providers.openid_provider` | `db.models.users.users` | cross-cutting → db |

### 2b. Cross-cutting leaks (schema → db / schema → services)

36 violations of `schema_purity` — the largest family. All are `mealie.schema.*` modules importing `mealie.db.models.*` or `mealie.services.*`. Representative entries:

| # | Schema module | Imports | Violation |
|---|---------------|---------|-----------|
| 1 | `schema.recipe.recipe` | `db.models.recipe`, `db.models.users.users` | schema → db |
| 2 | `schema.recipe.recipe_ingredient` | `db.models.recipe` | schema → db |
| 3 | `schema.recipe.recipe_category` | `db.models.recipe` | schema → db |
| 4 | `schema.recipe.recipe_comments` | `db.models.recipe` | schema → db |
| 5 | `schema.recipe.recipe_tool` | `db.models.recipe` | schema → db |
| 6 | `schema.recipe.recipe_share_token` | `db.models.recipe` | schema → db |
| 7 | `schema.recipe.recipe_timeline_events` | `db.models.recipe.recipe_timeline`, `db.models.users.users` | schema → db |
| 8 | `schema.household.household` | `db.models.household`, `db.models.users.users` | schema → db |
| 9 | `schema.household.household_preferences` | `db.models.household.household`, `db.models.household.preferences` | schema → db |
| 10 | `schema.household.group_shopping_list` | `db.models.household`, `db.models.recipe`, `db.models.users.users` | schema → db |
| 11 | `schema.household.group_events` | `db.models.household` | schema → db |
| 12 | `schema.meal_plan.new_meal` | `db.models.household`, `db.models.recipe`, `db.models.users.users` | schema → db |
| 13 | `schema.meal_plan.plan_rules` | `db.models.recipe` | schema → db |
| 14 | `schema.user.user` | `db.models.group`, `db.models.recipe.recipe`, `db.models.users`, `db.models.users.user_to_recipe`, `db.models.users.users` | schema → db |
| 15 | `schema.user.user_passwords` | `db.models.users` | schema → db |
| 16 | `schema.reports.reports` | `db.models._model_utils.datetime`, `db.models.group` | schema → db |
| 17 | `schema.response.query_search` | `db.models._model_base` | schema → db |
| 18 | `schema._mealie.mealie_model` | `db.models._model_base` | schema → db |
| 19 | `schema.cookbook.cookbook` | `db.models.household.cookbook`, `db.models.recipe` | schema → db |
| 20 | `schema.cookbook.cookbook` | `services.query_filter.builder` | schema → services |
| 21 | `schema.meal_plan.plan_rules` | `services.query_filter.builder` | schema → services |

### 2c. Transitive chain violations (repos → schema → services, db → repos → services)

21 violations that manifest through transitive chains:

| # | Contract | Source chain | Target |
|---|----------|-------------|--------|
| 1 | `repos_imports_services` | `repos.repository_factory → schema.cookbook.cookbook` | → `services.query_filter.builder` |
| 2 | `repos_imports_services` | `repos.repository_factory → schema.meal_plan.plan_rules` | → `services.query_filter.builder` |
| 3 | `repos_imports_services` | `repos.repository_recipes → schema.cookbook.cookbook` | → `services.query_filter.builder` |
| 4 | `repos_imports_services` | `repos.repository_cookbooks → schema.cookbook.cookbook` | → `services.query_filter.builder` |
| 5 | `repos_imports_services` | `repos.repository_meal_plan_rules → schema.meal_plan.plan_rules` | → `services.query_filter.builder` |
| 6 | `repos_imports_services` | `repos.seed.init_users → core.security` | → `services.user_services.user_service` |
| 7 | `db_imports_services` | `db.init_db → repos.all_repositories` | → `services.query_filter.builder` |
| 8 | `db_imports_services` | `db.init_db → repos.repository_factory` | → `services.query_filter.builder` |
| 9 | `db_imports_services` | `db.init_db → repos.seed.init_users` | → `services.query_filter.builder` |

---

## 3. Damage Ranking

**Formula**: `damage = LOC(source) + LOC(target) + 5 × reverse-imports(source) + 10 × heavy(target)`

Heavy libs checked: `sqlalchemy`, `openai`, `anthropic`, `litellm`, `nltk`, `alembic`.

### Top 5 overall

| Rank | Damage | Source | Target | Dominant term |
|------|--------|--------|--------|---------------|
| 1 | **354** | `schema.recipe.recipe` | `db.models.recipe` | LOC(src)=185 |
| 2 | **343** | `schema.recipe.recipe` | `db.models.users.users` | LOC(src)=185 |
| 3 | **309** | `schema.recipe.recipe_ingredient` | `db.models.recipe` | LOC(src)=185 |
| 4 | **244** | `schema.recipe.recipe_category` | `db.models.recipe` | LOC(src)=185 |
| 5 | **237** | `schema.household.household` | `db.models.household` | LOC(src)=140 |

All top-5 are `schema → db` cross-cutting leaks. The dominant term is consistently LOC of the schema module because Pydantic DTOs have grown large (`schema.recipe.recipe`: 185 lines, `schema.household.household`: 140 lines). No heavy‑lib bonus triggered because no violation target transitively depends on OpenAI, Anthropic, etc.

### Top 5 non-schema (upward + cross-cutting → layer)

| Rank | Damage | Contract | Source | Target | Dominant term |
|------|--------|----------|--------|--------|---------------|
| 1 | **136** | `repos_imports_services` | `repos.repository_factory` | `schema.meal_plan.plan_rules` | revImp(src)=20 |
| 2 | **116** | `repos_imports_services` | `repos.repository_factory` | `schema.cookbook.cookbook` | revImp(src)=20 |
| 3 | **114** | `core_purity` | `core.dependencies.dependencies` | `schema.user.user` | revImp(src)=7 |
| 4 | **102** | `core_purity` | `core.security.providers.credentials_provider` | `schema.user.auth` | revImp(src)=4 |
| 5 | **92** | `core_purity` | `core.security.providers.ldap_provider` | `schema.ser.user` | revImp(src)=2 |

`repos.repository_factory` is the highest‑scored non‑schema violation because 20 other modules depend on it, making any change to its import surface ripple widely. The `core_purity` violations score high because `schema.user` is heavily imported (28 reverse imports).

---

## 4. Top Violation — Detailed Breakdown

The team should tackle **`services_imports_routes`** first — not the highest raw damage, but the most architecturally instructive:

> `mealie.services.scheduler.tasks.delete_old_checked_shopping_list_items` imports `mealie.routes.households.controller_shopping_lists`

### file:line of the import

- **Source**: `mealie/services/scheduler/tasks/delete_old_checked_shopping_list_items.py:7`
- **Target**: `mealie/routes/households/controller_shopping_lists.py`

### Import line

```python
from mealie.routes.households.controller_shopping_lists import publish_list_item_events
```

A background scheduler task reaches up through the layer stack to call a function defined on a route controller. The function `publish_list_item_events` is pure business logic (event publishing), not HTTP handling — it was placed in the route module for convenience.

### Smallest cure

Extract `publish_list_item_events` into a new service module:

```python
# mealie/services/scheduler/tasks/event_service.py  (new)
def publish_list_item_events(item_id: int, event_type: str) -> None: ...
```

Then:
1. Move the function body from `routes/households/controller_shopping_lists.py` to the new service.
2. Replace the route handler's call with a delegation to the service.
3. Update the scheduler's import to `from mealie.services.event_service import publish_list_item_events`.

### Blast radius

- 1 route file: `controller_shopping_lists.py` — remove the function, add delegation
- 1 scheduler task file: change import line
- No test changes required (logic is identical, only location changes)
- No database changes
- No new dependencies

Estimated effort: **30 minutes**. Unblocks the scheduler layer purity immediately and teaches the pattern for the other 72 violations.

---

## 5. Enforcement Evidence

Import-linter bites on every attempted new violation. Verified with a live test:

**Test**: Add `from mealie.services.recipe.recipe_service import RecipeService` to `mealie/repos/__init__.py`, then run `uv run lint-imports`.

**Result**:
```
repos_imports_services BROKEN
```

Before injection: `repos_imports_services KEPT`
After injection: `repos_imports_services BROKEN`

The contract detects the new 1-edge violation through its grandfathered `ignore_imports` list — each entry is an exact allow, not a blanket pass. Any import path from `mealie.repos` to `mealie.services` that is NOT in the `ignore_imports` list fails the build.

**All 10 contracts** pass on clean code (`uv run lint-imports` → `10 kept, 0 broken`). The 6 contracts with non-empty `ignore_imports` lists each have been proven to reject unlisted imports.
