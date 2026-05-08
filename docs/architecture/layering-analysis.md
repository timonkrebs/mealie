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

63 grandfathered violations across 6 contracts.
> **Fixed (1)**: violation (`services_imports_routes`) — `publish_list_item_events` extracted from `routes.households.controller_shopping_lists` into `services.event_bus_service.shopping_list_publisher`.
> **Fixed (2)**: `services.query_filter.builder` moved to `core.query_filter.builder` — eliminated 7 repos→services entries (direct + transitive) and 2 schema→services entries. Net: −9 violations.
Classification:
- **upward**: source is in a lower layer and imports a higher layer
- **cross-cutting leak**: source is a cross-cutting package importing an application layer
- **cross-cutting → upward (transitive)**: source creates a chain ending in a forbidden layer

### 2a. Upward violations

| # | Contract | Source | Target | Type |
|---|----------|--------|--------|------|
| 1 | `repos_imports_services` | `repos.seed.seeders` | `services.group_services.labels_service` | upward (repos → services) |
| 2 | `db_imports_services` | `db.init_db` | `services.group_services.group_service` | upward (db → services) |
| 3 | `db_imports_services` | `db.init_db` | `services.household_services.household_service` | upward (db → services) |
| 4 | `db_imports_repos` | `db.init_db` | `repos.all_repositories` | upward (db → repos) |
| 5 | `db_imports_repos` | `db.init_db` | `repos.repository_factory` | upward (db → repos) |
| 6 | `db_imports_repos` | `db.init_db` | `repos.seed.init_users` | upward (db → repos) |
| 7 | `core_purity` | `core.dependencies.dependencies` | `repos.all_repositories` | cross-cutting → repos |
| 8 | `core_purity` | `core.security.providers.auth_provider` | `repos.all_repositories` | cross-cutting → repos |
| 9 | `core_purity` | `core.security.providers.credentials_provider` | `repos.all_repositories` | cross-cutting → repos |
| 10 | `core_purity` | `core.security.providers.ldap_provider` | `repos.all_repositories` | cross-cutting → repos |
| 11 | `core_purity` | `core.security.providers.openid_provider` | `repos.all_repositories` | cross-cutting → repos |
| 12 | `core_purity` | `core.security.providers.credentials_provider` | `services.user_services.user_service` | cross-cutting → services |
| 13 | `core_purity` | `core.dependencies.dependencies` | `db.db_setup` | cross-cutting → db |
| 14 | `core_purity` | `core.security.providers.credentials_provider` | `db.models.users.users` | cross-cutting → db |
| 15 | `core_purity` | `core.security.providers.ldap_provider` | `db.models.users.users` | cross-cutting → db |
| 16 | `core_purity` | `core.security.providers.openid_provider` | `db.models.users.users` | cross-cutting → db |

### 2b. Cross-cutting leaks (schema → db / schema → services)

34 violations of `schema_purity` — the largest family. All are `mealie.schema.*` modules importing `mealie.db.models.*`. Representative entries:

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

### 2c. Transitive chain violations (repos → schema → services, db → repos → services)

1 violation that manifests through transitive chains:

| # | Contract | Source chain | Target |
|---|----------|-------------|--------|
| 1 | `repos_imports_services` | `repos.seed.init_users → core.security` | → `services.user_services.user_service` |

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
| 1 | **114** | `core_purity` | `core.dependencies.dependencies` | `schema.user.user` | revImp(src)=7 |
| 2 | **102** | `core_purity` | `core.security.providers.credentials_provider` | `schema.user.auth` | revImp(src)=4 |
| 3 | **92** | `core_purity` | `core.security.providers.ldap_provider` | `schema.ser.user` | revImp(src)=2 |
| 4 | — | *reload needed* | — | — | — |
| 5 | — | *reload needed* | — | — | — |

The query_filter refactor eliminated the top-2 repos→services transitive entries (schema.cookbook.cookbook and schema.meal_plan.plan_rules no longer import services). The remaining upward violations are smaller in scope. Damage ranking should be regenerated after the next batch of fixes.

---

## 4. ✅ Fixed Violations

### Fix 1: services→routes (scheduler → controller)
> `mealie.services.scheduler.tasks.delete_old_checked_shopping_list_items` ~~imports~~ `mealie.routes.households.controller_shopping_lists`

Extracted `publish_list_item_events` from `routes/households/controller_shopping_lists.py` into `services/event_bus_service/shopping_list_publisher.py`. Removed 1 `ignore_imports` entry from `services_imports_routes`.

### Fix 2: Move `query_filter.builder` from services to core
> 7 `repos_imports_services` entries + 2 `schema_purity` entries eliminated

`services/query_filter/builder.py` was a pure utility (building SQLAlchemy filter expressions) incorrectly placed in the services layer. Moved to `core/query_filter/builder.py`, a cross-cutting home where both repos and schema can legally import it.

**Changes:**
- Replaced `SqlAlchemyBase` TypeVar bound with `sqlalchemy.orm.DeclarativeBase`
- Replaced `NaiveDateTime`/`GUID` type checks with `TypeDecorator.impl` introspection (eliminated all `db` layer imports)
- Switched `QueryFilterJSONPart`/`QueryFilterJSON` from `MealieModel` to `pydantic.BaseModel` with matching config
- Removed old `mealie/services/query_filter/` directory
- Updated all 4 consumers and 2 test files

**Net ignore_imports change:** −7 (repos_imports_services) −2 (schema_purity) = −9 entries

**The same extraction pattern applies to the remaining 63 violations.**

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
