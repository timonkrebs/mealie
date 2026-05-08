# 5. Building Block View

## 5.1 Package Dependency Diagram

Edges derived from import graph (`docs/architecture/grimp.dot`, aggregated to package level).

```mermaid
graph TB
    subgraph "mealie (Backend)"
        APP["app<br/>(entrypoint)"]
        CORE["core<br/>(config, settings, dependencies, security)"]
        DB["db<br/>(ORM, migrations, models)"]
        REPOS["repos<br/>(repository pattern, data access)"]
        ROUTES["routes<br/>(API controllers)"]
        SCHEMA["schema<br/>(Pydantic DTOs)"]
        SERVICES["services<br/>(business logic)"]
        LANG["lang<br/>(i18n/translations)"]
        MIDDLEWARE["middleware<br/>(request processing)"]
        PKGS["pkgs<br/>(utility packages)"]
    end

    APP --> CORE
    APP --> DB
    APP --> ROUTES
    APP --> SERVICES
    APP --> MIDDLEWARE

    ROUTES --> CORE
    ROUTES --> DB
    ROUTES --> REPOS
    ROUTES --> SCHEMA
    ROUTES --> SERVICES
    ROUTES --> LANG
    ROUTES --> PKGS

    SERVICES --> CORE
    SERVICES --> DB
    SERVICES --> REPOS
    SERVICES --> SCHEMA
    SERVICES --> LANG
    SERVICES --> PKGS

    REPOS --> DB
    REPOS --> SCHEMA
    REPOS --> CORE

    SCHEMA --> CORE

    DB --> CORE

    CORE --> LANG
    CORE --> PKGS

    MIDDLEWARE --> CORE
```

## 5.2 Package Descriptions

### `mealie.app` — Application Entrypoint
- **Responsibility**: FastAPI app factory, router mounting, middleware registration, lifespan management.
- **Key types**: `app.py` (FastAPI instance, `lifespan_fn`), `main.py` (uvicorn launcher).
- **Collaborators**: `core` (settings), `db` (init_db), `routes` (all route modules), `services.scheduler`, `middleware`.
- **Source**: `mealie/app.py:54-185`, `mealie/main.py`

### `mealie.core` — Configuration and Infrastructure
- **Responsibility**: Application settings (env vars, pydantic-settings), dependency injection, security (JWT, auth providers), logging, custom exceptions.
- **Key types**: `AppSettings` (`settings/settings.py`), `get_current_user` (`dependencies/dependencies.py:88`), `security/` (auth providers for LDAP/OIDC/credentials).
- **Collaborators**: `db.db_setup` (session generation), `repos` (user lookups for auth), `schema.user` (user DTOs), `lang` (translated exceptions).
- **Source**: `mealie/core/settings/settings.py`, `mealie/core/dependencies/dependencies.py`

### `mealie.db` — Database Layer
- **Responsibility**: SQLAlchemy engine, session factory, ORM model definitions, Alembic migrations, seed data, fix scripts.
- **Key types**: `SqlAlchemyBase` (`models/_model_base.py:10`), `RecipeModel` (`models/recipe/recipe.py:42`), `User` (`models/users/users.py`), `Group` (`models/group/group.py`), `Household` (`models/household/household.py`), `generate_session` (`db_setup.py:65`).
- **Collaborators**: `core.config` (DB URL from settings), Alembic migrations in `alembic/versions/`.
- **Source**: `mealie/db/db_setup.py`, `mealie/db/models/_all_models.py`

### `mealie.repos` — Repository Data Access
- **Responsibility**: Generic CRUD with pagination, ordering, and search; group/household scoping; repository factory.
- **Key types**: `RepositoryGeneric[Schema, Model]` (`repository_generic.py:33`), `GroupRepositoryGeneric` (`repository_generic.py:483`), `HouseholdRepositoryGeneric` (`repository_generic.py:499`), `AllRepositories` (`repository_factory.py:102`).
- **Collaborators**: `db.models` (ORM models), `schema` (Pydantic DTOs for serialization), `core.root_logger`, `services.query_filter` (filter builder).
- **Source**: `mealie/repos/repository_generic.py`, `mealie/repos/repository_factory.py`

### `mealie.routes` — API Controllers
- **Responsibility**: HTTP handlers organized by domain; auth enforcement via router classes; controller base classes.
- **Key types**: `UserAPIRouter` (`_base/routers.py:20`), `AdminAPIRouter` (`_base/routers.py:13`), `BaseUserController` (`_base/base_controllers.py:132`), `BaseAdminController` (`_base/base_controllers.py:175`), domain controllers (Recipe, Auth, Household, etc.).
- **Collaborators**: `services` (business logic), `repos` (via `AllRepositories`), `schema` (request/response DTOs), `core.dependencies` (DI), `lang` (translations), `event_bus_service` (event publishing).
- **Source**: `mealie/routes/__init__.py`, `mealie/routes/recipe/recipe_crud_routes.py`

### `mealie.schema` — Pydantic DTOs
- **Responsibility**: Request/response models, pagination wrappers, search types, field validators, SQLAlchemy loader options.
- **Key types**: `Recipe` (`recipe/recipe.py:182`), `RecipeSummary` (`recipe/recipe.py:116`), `PaginationBase` (`response/pagination.py`), `MealieModel` (`_mealie/mealie_model.py`).
- **Collaborators**: `db.models` (via `from_attributes=True`), `core.config` (app dirs), `core.exceptions` (slug validation).
- **Source**: `mealie/schema/recipe/recipe.py`, `mealie/schema/response/pagination.py`

### `mealie.services` — Business Logic
- **Responsibility**: Orchestration spanning multiple repos; domain operations; scraping pipeline; event bus; scheduler.
- **Key types**: `RecipeService` (`recipe/recipe_service.py:62`), `RecipeScraper` (`scraper/scraper.py:25`), `EventBusService` (`event_bus_service/event_bus_service.py:42`), `SchedulerService` (`scheduler/scheduler_service.py:20`), `OpenAIRecipeService` (`recipe/recipe_service.py:586`).
- **Collaborators**: `repos` (all data access), `schema` (DTOs), `core.config` (settings), `lang` (translator), `pkgs` (cache, image utilities).
- **Source**: `mealie/services/recipe/recipe_service.py`, `mealie/services/scraper/scraper.py`

### `mealie.lang` — Internationalization
- **Responsibility**: Server-side translation provider, locale config, message catalogs.
- **Key types**: `Translator`, `get_locale_provider`, `get_locale_config`.
- **Collaborators**: `core.settings` (default locale), `routes` (injected via DI).
- **Source**: `mealie/lang/providers.py`

### `mealie.middleware` — Request Middleware
- **Responsibility**: Locale context extraction per request.
- **Key types**: `LocaleContextMiddleware`.
- **Collaborators**: `core.settings`, `lang`.
- **Source**: `mealie/middleware/locale_context.py`

### `mealie.pkgs` — Utility Packages
- **Responsibility**: Cache key management, image processing, statistics, safe HTTP utilities.
- **Key types**: `cache` (cache key generation), `img` (image handling), `stats` (collection statistics), `safehttp`.
- **Collaborators**: `core.config` (cache paths).
- **Source**: `mealie/pkgs/cache/`, `mealie/pkgs/img/`

## 5.3 Cross-References

Detailed C4 architecture views exist at `docs/architecture/`:
- **SystemContext**: System-level view showing Mealie and its external actors
- **Container**: Backend, Frontend, Database, and File Storage containers
- **Component**: Backend internals with package-level components and import edges
- **Code**: Per-package module-level views grouped by subpackage

These LikeC4 views are the canonical source for structural relationships at their respective levels.
