# Mealie System Overview

Generated: 2026-05-08 | Version: 3.17.0

---

## CORE ANALYSIS

### Purpose

Mealie is a **self-hosted recipe manager, meal planner, and shopping list application**. It allows users to import recipes from URLs, create them manually, organize them into cookbooks, plan meals on a calendar, and generate shopping lists. It supports multi-user access with group/household scoping, 40+ languages, and deployments via Docker.

- **Repository**: https://github.com/mealie-recipes/mealie
- **License**: AGPL-3.0-only (`pyproject.toml:6`)
- **Author**: Hayden (hay-kot@pm.me) (`pyproject.toml:5`)

### Core Features

| Feature | Implementation | Key Files |
|---------|---------------|-----------|
| Recipe CRUD | Full create/read/update/delete with pagination, search, filtering | `mealie/routes/recipe/recipe_crud_routes.py`, `mealie/services/recipe/recipe_service.py` |
| URL Import/Scraping | Scrapes recipe sites via `recipe-scrapers`, OpenAI fallback, OpenGraph | `mealie/services/scraper/scraper.py:25`, `mealie/services/scraper/recipe_scraper.py:18-23` |
| Meal Planning | Calendar-based meal plan with rules (categories, tags) | `mealie/routes/households/mealplans.py`, `mealie/db/models/household/mealplan.py` |
| Shopping Lists | Auto-generated from meal plans, manual items, multi-purpose labels | `mealie/routes/households/shopping_lists.py` |
| Cookbooks | Curated collections of recipes with filter rules | `mealie/routes/households/cookbooks.py` |
| Multi-Tenancy | Group (top-level) + Household (sub-tenant) scoping | `mealie/db/models/group/`, `mealie/db/models/household/` |
| Authentication | JWT, OAuth2, OIDC, LDAP, cookie-based sessions | `mealie/routes/auth/`, `mealie/core/dependencies/dependencies.py:88-100` |
| i18n | 40 locales, server-side translations | `frontend/app/lang/`, `mealie/lang/` |
| OpenAI Integration | Recipe extraction from images, AI-powered scraping | `mealie/services/openai/`, `mealie/services/scraper/scraper_strategies.py` |
| Event System | Pub/sub for webhooks + Apprise notifications | `mealie/services/event_bus_service/event_bus_service.py`, `mealie/services/event_bus_service/event_types.py:13-60` |
| Data Export/Import | ZIP export/import of recipes, group data exports | `mealie/routes/groups/exports.py`, `mealie/services/exporter/` |
| Public Sharing | Share recipes via tokens, public group exploration | `mealie/routes/explore/`, `mealie/routes/shared/` |

### User Personas & Authorization Chain

```
Anonymous ──► PublicUser ──► GroupUser ──► HouseholdUser ──► Admin
   │            │               │               │               │
   │         can browse      belongs to      scoped to       cross-group
   │         public groups   a group         a household     access
   ▼            ▼               ▼               ▼               ▼
  /explore    /shared        /api/recipes   /api/households  /api/admin
```

Authorization is enforced through three router classes in `mealie/routes/_base/routers.py:13-24`:
- **`UserAPIRouter`** - Requires JWT auth (`get_current_user` dependency)
- **`AdminAPIRouter`** - Requires admin authentication (`get_admin_user` dependency)
- **`BasePublicController`** / **`BasePublicGroupExploreController`** - Public access with group slug only

Controller hierarchy in `mealie/routes/_base/base_controllers.py:32-214`:
- `_BaseController` → provides `session`, `translator`, `repos`, `settings`, `folders` via `Depends`
- `BaseUserController` → adds `user: PrivateUser`, `group_id`, `household_id`, `group`, `household`
- `BaseAdminController` → adds admin check, repos without group/household filter
- `BaseCrudController` → adds `EventBusService` dependency for publishing events
- `BasePublicController` → no auth, minimal dependencies

### Permission Model

Permissions are granular and per-user within a group/household (`mealie/schema/user/user.py`):
- `can_manage` - group-level admin
- `can_manage_household` - household-level admin
- `can_invite` - can invite new users
- `can_organize` - can manage categories/tags/tools

Recipe-level permissions enforce household scoping and lock state via SQL (`mealie/services/recipe/recipe_service.py:75-119`).

---

## SYSTEM DESIGN

### Architecture Overview

Mealie follows a **layered architecture** with strict separation of concerns:

```
┌──────────────────────────────────────────────────────────┐
│                     Frontend (Nuxt 4 SPA)                 │
│  Vue 3 + Vuetify 4 + TypeScript + 40 locales             │
│  /frontend/app/pages/, /frontend/app/components/          │
├──────────────────────────────────────────────────────────┤
│                     REST API (FastAPI)                    │
│  /api/* routes mounted in mealie/routes/__init__.py:20-35 │
├──────────────────────────────────────────────────────────┤
│  ┌─────────┐  ┌──────────┐  ┌────────────┐  ┌─────────┐ │
│  │ Routes  │→ │ Services │→ │ Repos      │→ │ DB      │ │
│  │(thin    │  │(business │  │(data       │  │(SQLAlch │ │
│  │handlers)│  │ logic)   │  │ access)    │  │ ORM)    │ │
│  └─────────┘  └──────────┘  └────────────┘  └─────────┘ │
│       │              │              │                    │
│       ▼              ▼              ▼                    │
│  ┌─────────┐  ┌──────────┐  ┌────────────┐              │
│  │Pydantic │  │ EventBus │  │ Repository │              │
│  │Schemas  │  │ +Schedul.│  │ Factory    │              │
│  └─────────┘  └──────────┘  └────────────┘              │
├──────────────────────────────────────────────────────────┤
│                External Integrations                      │
│  recipe-scrapers | OpenAI | LDAP | OIDC | SMTP | Apprise │
└──────────────────────────────────────────────────────────┘
```

### Mermaid Architecture Diagram

```mermaid
graph TB
    subgraph "Clients"
        Browser["Browser (Nuxt SPA)"]
        API_Client["API Client / curl"]
    end

    subgraph "FastAPI Application"
        direction TB
        MW["Middleware Stack<br/>GZip, Session, Locale, CORS"]

        subgraph "API Layer"
            AR["Admin Routes<br/>(UserAPIRouter)"]
            UR["User Routes<br/>(UserAPIRouter)"]
            PR["Public Routes<br/>(BasePublicController)"]
            SR["Shared Routes"]
        end

        subgraph "Controller Layer"
            BAC["BaseAdminController<br/>routes/_base/base_controllers.py:175"]
            BUC["BaseUserController<br/>routes/_base/base_controllers.py:132"]
            BPC["BasePublicController<br/>routes/_base/base_controllers.py:81"]
            CRUDC["BaseCrudController<br/>routes/_base/base_controllers.py:192"]
        end

        subgraph "Service Layer"
            RS["RecipeService<br/>services/recipe/recipe_service.py:62"]
            SCR["ScraperService<br/>services/scraper/scraper.py:25"]
            MP["MealPlanService"]
            SL["ShoppingListService"]
            EV["EventBusService<br/>services/event_bus_service/event_bus_service.py:42"]
            SCH["SchedulerService<br/>services/scheduler/scheduler_service.py:20"]
            OAI["OpenAIRecipeService<br/>services/recipe/recipe_service.py:586"]
        end

        subgraph "Data Access Layer"
            ARR["AllRepositories (Factory)<br/>repos/repository_factory.py:102"]
            RG["RepositoryGeneric<br/>repos/repository_generic.py:33"]
            GRG["GroupRepositoryGeneric<br/>repos/repository_generic.py:483"]
            HRG["HouseholdRepositoryGeneric<br/>repos/repository_generic.py:499"]
        end

        subgraph "ORM Layer"
            SAB["SqlAlchemyBase<br/>db/models/_model_base.py:10"]
            REC["RecipeModel<br/>db/models/recipe/recipe.py:42"]
            USR["UserModel<br/>db/models/users/users.py"]
            GRP["GroupModel<br/>db/models/group/group.py"]
            HSH["HouseholdModel<br/>db/models/household/household.py"]
        end

        subgraph "Schema Layer"
            PD["Pydantic Schemas<br/>schema/recipe/recipe.py:182"]
            PG["PaginationBase<br/>schema/response/pagination.py"]
        end
    end

    subgraph "External"
        DB[("SQLite / PostgreSQL<br/>db/db_setup.py:38")]
        REDIS["Cache Keys<br/>(file-based)<br/>pkgs/cache/"]
        WEB["Recipe Websites<br/>(scraping)"]
        AI["OpenAI API"]
        MAIL["SMTP / Apprise"]
    end

    Browser -->|"HTTP/SSE"| MW
    API_Client -->|"HTTP"| MW
    MW --> AR & UR & PR & SR
    AR --> BAC
    UR --> BUC
    PR --> BPC
    BUC --> CRUDC
    BUC --> RS & SCR & MP & SL
    CRUDC --> EV
    RS --> OAI
    RS & SCR & MP & SL --> ARR
    ARR --> RG & GRG & HRG
    RG & GRG & HRG --> REC & USR & GRP & HSH
    REC & USR & GRP & HSH --> SAB
    SAB --> DB
    SCR --> WEB & AI
    EV --> MAIL
    SCH --> ARR
```

### Tech Stack

| Layer | Technology | Version | Source |
|-------|-----------|---------|--------|
| Backend Language | Python | >=3.12, <3.13 | `pyproject.toml:7` |
| Web Framework | FastAPI | 0.136.1 | `pyproject.toml:20` |
| ASGI Server | Uvicorn | 0.46.0 | `pyproject.toml:34` |
| ORM | SQLAlchemy | 2.0.49 | `pyproject.toml:12` |
| Migrations | Alembic | 1.18.4 | `pyproject.toml:14` |
| Validation | Pydantic | 2.13.3 | `pyproject.toml:24` |
| Settings | Pydantic-Settings | 2.14.0 | `pyproject.toml:42` |
| Auth | PyJWT + Authlib | 2.12.1 / 1.7.0 | `pyproject.toml:44,39` |
| Scraping | recipe-scrapers | 15.11.0 | `pyproject.toml:31` |
| AI | openai | 2.33.0 | `pyproject.toml:45` |
| Frontend | Nuxt 4 (Vue 3) | (Nuxt 4 RC) | `frontend/package.json` |
| UI Framework | Vuetify 4 | ^4.0.0 | `frontend/nuxt.config.ts` |
| Testing | Pytest + Playwright | 9.0 | `pyproject.toml` |
| Container | Docker | multi-stage | `docker/Dockerfile` |
| Dependency Mgmt | uv | lockfile | `uv.lock` |

### Application Initialization & Lifecycle

**`mealie/app.py:54-97`** - FastAPI `lifespan_fn`:
1. **Startup** (`app.py:63-66`): Calls `init_db.main()` which runs Alembic migrations and seeds default group/household/user
2. **Scheduler** (`app.py:69`): Calls `start_scheduler()` which registers daily tasks (purge expired tokens, registration, exports, mealplan timeline events, clean checked list items), minutely tasks (post group webhooks), hourly tasks (locked user reset) (`app.py:126-146`)
3. **Shutdown** (`app.py:97`): Logs shutdown

**`mealie/db/init_db.py:30-41`**: Database initialization flow:
1. Runs Alembic migrations to ensure schema is current
2. Creates default Group (name from `DEFAULT_GROUP` setting, typically "Home")
3. Creates default Household under that group (name from `DEFAULT_HOUSEHOLD`, typically "Family")
4. Seeds a default admin user

### Database Architecture

**Base Model** - `mealie/db/models/_model_base.py:10-23`:
- All models inherit `SqlAlchemyBase` which provides `id` (Integer PK), `created_at`, `update_at`/`updated_at`
- `normalize()` method for search normalization via `unidecode`

**Engine Setup** - `mealie/db/db_setup.py:33-45`:
- SQLite (default) or PostgreSQL via `psycopg2-binary` optional dependency
- SQLite WAL mode for concurrent read performance (`db_setup.py:16-30`)
- Session factory via `sessionmaker`

**Key Models** (`mealie/db/models/_all_models.py:1-5`):

| Model | Table | PK | Scoped | Source |
|-------|-------|----|--------|--------|
| `RecipeModel` | `recipes` | GUID `id` | group_id | `db/models/recipe/recipe.py:42` |
| `User` | `users` | GUID `id` | group_id, household_id | `db/models/users/users.py` |
| `Group` | `groups` | GUID `id` | - | `db/models/group/group.py` |
| `Household` | `households` | GUID `id` | group_id | `db/models/household/household.py` |
| `IngredientFoodModel` | `ingredient_foods` | Integer `id` | group_id | `db/models/recipe/ingredient.py` |
| `IngredientUnitModel` | `ingredient_units` | Integer `id` | group_id | `db/models/recipe/ingredient.py` |
| `Category` | `categories` | Integer `id` | group_id | `db/models/recipe/category.py` |
| `Tag` | `tags` | Integer `id` | group_id | `db/models/recipe/tag.py` |
| `Tool` | `tools` | Integer `id` | group_id | `db/models/recipe/tool.py` |

**RecipeModel Relationships** (`db/models/recipe/recipe.py:42-162`):
- `group_id` → `Group` (FK `groups.id`)
- `user_id` → `User` (FK `users.id`)
- `household_id` → AssociationProxy via `user.household_id`
- `recipe_ingredient` → `RecipeIngredientModel` list, ordered by position
- `recipe_instructions` → `RecipeInstruction` list, ordered by position
- `recipe_category` → `Category` M2M via `recipes_to_categories`
- `tags` → `Tag` M2M via `recipes_to_tags`
- `tools` → `Tool` M2M via `recipes_to_tools`
- `nutrition` → 1:1 `Nutrition`
- `settings` → 1:1 `RecipeSettings`
- `assets` → `RecipeAsset` list
- `comments` → `RecipeComment` list (cascade delete)
- `notes` → `Note` list (cascade delete)
- `timeline_events` → `RecipeTimelineEvent` list (cascade delete)
- `share_tokens` → `RecipeShareTokenModel` list (cascade delete)
- `meal_entries` → `GroupMealPlan` list (cascade delete)
- `shopping_list_refs` → `ShoppingListRecipeReference` list (cascade delete)
- `extras` → `ApiExtras` list (cascade delete)

Unique constraint: `("slug", "group_id")` enforces slug uniqueness per group (`recipe.py:44-46`).

**Multi-Tenancy**: Data is scoped via `group_id` on almost all models. Household-level models add `household_id` scoping. The repository layer auto-applies these filters via `_filter_builder()` in `repos/repository_generic.py:94-102`.

### Data Access Layer (Repository Pattern)

**`mealie/repos/repository_generic.py:33-517`**:

Three tiers of repository:
1. **`RepositoryGeneric[Schema, Model]`** - base CRUD: `get_all`, `get_one`, `create`, `update`, `patch`, `delete`, `page_all`, `multi_query`
2. **`GroupRepositoryGeneric`** - adds `group_id` scope
3. **`HouseholdRepositoryGeneric`** - adds `group_id` + `household_id` scope

Repository Factory `AllRepositories` (`repos/repository_factory.py:102-384`) creates all repos from a single session with consistent group/household scoping:
- `recipes` (RepositoryRecipes)
- `users`, `groups`, `households`
- `ingredient_foods`, `ingredient_units`
- `categories`, `tags`, `tools`
- `meals`, `cookbooks`
- `group_shopping_lists`, `group_shopping_list_item`
- `webhooks`, `group_event_notifier`
- `comments`, `recipe_timeline_events`
- 25+ repos total

All repos are lazy-loaded via `@cached_property`.

**Pagination** (`repos/repository_generic.py:315-355`):
- `page_all()` returns `PaginationBase` with `page`, `per_page`, `total`, `total_pages`, `items`
- Supports: ordering (by column, `random` with seedable), filtering (via `query_filter`), search integration
- `-1` for `per_page` means "get all", `-1` for `page` means "last page"

### Service Layer

Services encapsulate business logic that spans multiple repos or has side effects:

| Service | Responsibility | Source |
|---------|---------------|--------|
| `RecipeService` | CRUD, permission checks, asset management, recipes from URLs/images/ZIPs | `services/recipe/recipe_service.py:62` |
| `RecipeScraper` / `scraper` | Multi-strategy scraping (recipe-scrapers pkg, OpenAI, OpenGraph) | `services/scraper/scraper.py:25`, `services/scraper/recipe_scraper.py:26` |
| `OpenAIRecipeService` | Converts OpenAI response to Recipe schema | `services/recipe/recipe_service.py:586` |
| `HouseholdService` | Household-level recipe actions | `services/household_services/` |
| `GroupService` | Group CRUD | `services/group_services/` |
| `Exporter` / `BackupsV2` | Data export/backup | `services/exporter/`, `services/backups_v2/` |
| `EmailService` | SMTP email sending | `services/email/` |
| `EventBusService` | Publish/subscribe for webhooks + Apprise | `services/event_bus_service/event_bus_service.py:42` |
| `SchedulerService` | Daily/hourly/minutely background tasks | `services/scheduler/scheduler_service.py:20` |

### Event Bus System

**`mealie/services/event_bus_service/event_bus_service.py:42-105`**:

- **Publisher**: `BaseCrudController` publishes events via `publish_event()` (`routes/_base/base_controllers.py:199-214`)
- **Dispatch**: `EventBusService.dispatch()` creates an `Event` and fans out to all households (if no `household_id` specified)
- **Listeners** (`event_bus_service.py:54-58`):
  - `AppriseEventListener` - sends push notifications
  - `WebhookEventListener` - posts to registered webhooks
- **Execution**: Runs in `BackgroundTasks` when available, otherwise synchronous

**Event Types** (`services/event_bus_service/event_types.py:13-60`):
- `recipe_created`, `recipe_updated`, `recipe_deleted`
- `user_signup`
- `mealplan_entry_created/updated/deleted`
- `shopping_list_created/updated/deleted`
- `cookbook_created/updated/deleted`
- `tag_created/updated/deleted`, `category_created/updated/deleted`, `label_created/updated/deleted`
- `data_migrations`, `data_export`, `data_import`

### API Structure

All routes under `/api` prefix (`routes/__init__.py:20`):

```
/api/app/...          → App info (version, about)
/api/auth/...         → Login, token refresh, OIDC, LDAP
/api/users/...        → User CRUD, self-service, permissions
/api/groups/...       → Groups, labels, migrations, reports, seeder
/api/households/...   → Households, cookbooks, mealplans, shopping lists, webhooks
/api/recipes/...       → Recipe CRUD, URL scraping, images, assets, comments, exports, sharing, bulk
/api/organizers/...   → Categories, tags, tools
/api/foods/...        → Ingredient foods
/api/units/...        → Ingredient units
/api/comments/...     → Recipe comments
/api/parser/...       → Ingredient parsing
/api/shared/...       → Shared/group data
/api/validators/...   → Validation endpoints
/api/explore/...      → Public recipe exploration
/api/admin/...        → Admin: backups, maintenance, user/group management
/api/media/...        → Media files
```

### Primary Data Flow: Recipe Import from URL

```mermaid
sequenceDiagram
    actor User
    participant Browser as Nuxt SPA
    participant API as FastAPI (recipe_crud_routes.py)
    participant Service as RecipeService / Scraper
    participant ScraperStrat as Scraper Strategies
    participant Repo as Repository (AllRepositories)
    participant DB as SQLite/PostgreSQL
    participant FS as File System

    User->>Browser: Paste recipe URL, click Import
    Browser->>API: POST /api/recipes/create/url { url, include_tags, include_categories }

    Note over API,ScraperStrat: Route: recipe_crud_routes.py:183-225

    API->>API: Validate URL format
    API->>Service: create_from_html(url, translator)

    Service->>ScraperStrat: scrape(url)

    Note over ScraperStrat: Strategy chain (recipe_scraper.py:18-23):<br/>1. RecipeScraperPackage<br/>2. RecipeScraperOpenAI (transcription)<br/>3. RecipeScraperOpenAI<br/>4. RecipeScraperOpenGraph

    ScraperStrat->>ScraperStrat: safe_scrape_html(url) - fetch page
    ScraperStrat->>ScraperStrat: Try each strategy until one succeeds
    ScraperStrat-->>Service: (Recipe, ScrapedExtras) or None

    Service->>Service: cleaner.clean(recipe, translator)
    Service->>Service: Download + cache image from recipe

    Service-->>API: Recipe schema (with scraped data)

    API->>API: Set group_id, user_id, household_id
    API->>API: Create recipe slug from name

    Note over API,Repo: Route: recipe_crud_routes.py:278-315

    API->>Service: create_one(recipe_data)

    Service->>Service: _recipe_creation_factory(name, attrs)
    Service->>Repo: .recipes.create(data)

    Repo->>Repo: ORM: RecipeModel(session, **data)
    Repo->>DB: INSERT INTO recipes ...
    Repo->>DB: INSERT INTO recipe_ingredients ...
    Repo->>DB: INSERT INTO recipe_instructions ...
    Repo->>DB: INSERT INTO recipe_settings ...
    DB-->>Repo: commit + refresh

    Repo->>Service: return Recipe schema (validated from ORM)

    Service->>Service: Create user rating (if provided)
    Service->>Service: Create timeline event ("Recipe Created")

    Service-->>API: final Recipe schema

    API->>API: Create RecipeDataService
    API->>FS: write_image(image_bytes, extension)

    Note over API,EventBus: Publish event

    API->>EventBusService: dispatch(recipe_created, document_data)
    EventBusService->>EventBusService: Create Event object
    EventBusService->>Browser: BackgroundTasks: _publish_event()
    Note right of EventBusService: Handled async via FastAPI BackgroundTasks

    EventBusService->>AppriseListener: get_subscribers(event)
    AppriseListener-->>EventBusService: subscriber list
    EventBusService->>WebhookListener: get_subscribers(event)
    WebhookListener-->>EventBusService: subscriber list
    EventBusService->>AppriseListener: publish_to_subscribers(event, subs)
    EventBusService->>WebhookListener: publish_to_subscribers(event, subs)

    API-->>Browser: 201 Created + Recipe JSON
    Browser->>User: Display recipe detail page
```

### Schema Validation Layer (Pydantic DTOs)

`mealie/schema/` holds Pydantic models that serve as **Data Transfer Objects** (DTOs) separate from ORM models:

- **`RecipeSummary`** (`schema/recipe/recipe.py:116-176`) - lightweight list view with `loader_options()` specifying `joinedload` for categories, tags, tools
- **`Recipe`** (`schema/recipe/recipe.py:182-383`) - full detail view with ingredients, instructions, nutrition, settings, assets, notes, comments, with comprehensive `loader_options()` using `selectinload`/`joinedload` nested chains
- **Pagination** (`schema/response/pagination.py`) - `PaginationBase`, `PaginationQuery`, `RecipeSearchQuery` with field validators for `order_by`, `order_direction`, `query_filter`

Search is implemented at the schema level via `Recipe.filter_search_query()` (`schema/recipe/recipe.py:323-383`) supporting both token search and PostgreSQL trigram fuzzy search.

### Configuration System

**`mealie/core/settings/settings.py`** - `AppSettings` Pydantic model loaded from env vars + `.env` file:

Settings categories and key variables:
- **Database**: `DB_ENGINE` (sqlite/postgres), `POSTGRES_*`, `DB_URL` override
- **Secrets**: `SECRET`, `SESSION_SECRET` (file-based or env)
- **Auth**: `ALLOW_SIGNUP`, `TOKEN_TIME`, `SECURITY_MAX_LOGIN_ATTEMPTS`, `SECURITY_USER_LOCKOUT_TIME`
- **SMTP**: `SMTP_HOST`, `SMTP_PORT`, `SMTP_FROM_NAME`, `SMTP_FROM_EMAIL`, `SMTP_PASSWORD`, `SMTP_AUTH_STRATEGY`
- **LDAP**: `LDAP_AUTH_ENABLED`, `LDAP_SERVER_URL`, `LDAP_BASE_DN`, etc.
- **OIDC**: `OIDC_AUTH_ENABLED`, `OIDC_CLIENT_ID`, `OIDC_CLIENT_SECRET`, `OIDC_CONFIGURATION_URL`
- **OpenAI**: `OPENAI_API_KEY`, `OPENAI_MODEL`, `OPENAI_BASE_URL`, `OPENAI_ENABLE_IMAGE_SERVICES`, `OPENAI_ENABLE_TRANSCRIPTION_SERVICES`
- **Defaults**: `DEFAULT_GROUP` (Home), `DEFAULT_HOUSEHOLD` (Family)

Configuration loading chain: `mealie/core/config.py` → `AppSettings` factory → cached singleton.

Event logging at startup (`app.py:72-93`) logs all non-secret settings, SMTP/LDAP/OIDC/OpenAI feature flags.

### Frontend Architecture

**Framework**: Nuxt 4 SPA with Vuetify 4, TypeScript, 40 locales via `@nuxtjs/i18n`

**Key directories** (`frontend/`):
- `app/pages/` - Page-level Vue components mapping to routes
- `app/components/Domain/` - Domain-specific: Recipe, Admin, ShoppingList, Cookbook, Group, Household
- `app/components/global/` - Reusable: `AppToolbar`, `CrudTable`, `AutoForm`, `BaseDialog`, `BaseButton`, `MarkdownEditor`
- `app/composables/` - 30+ composables for API calls (`use-recipe-api`, `use-groups-api`, `use-mealie-auth`), state stores (`use-user`, `use-groups`, `use-households`), form handling, recipe page logic
- `app/lib/` - Utility libraries
- `app/types/` - TypeScript type definitions

**API Communication**: Axios-based composables generated per domain, all requests go through the Nuxt server proxy or directly to the FastAPI backend.

### Session & Auth Flow

1. User submits credentials to `POST /api/auth/token` (or via cookie after login form)
2. Server validates against DB (or LDAP/OIDC), returns JWT access token
3. JWT is stored in cookie (`mealie.access_token`) and/or `Authorization` header
4. Every protected request goes through `get_current_user()` (`core/dependencies/dependencies.py:88-100`) which decodes JWT, validates expiry, fetches user from DB
5. `UserAPIRouter` (`routes/_base/routers.py:20-24`) enforces auth dependency on all routes
6. Token refresh via configured `TOKEN_TIME` (default hours)

### Deployment

**Primary**: Docker multi-stage build (`docker/Dockerfile`):

| Stage | Base | Purpose |
|-------|------|---------|
| `frontend-builder` | node:24 | Builds Nuxt SPA |
| `python-base` | python:3.12-slim | Base Python with venv |
| `production` | python:3.12-slim | Final: ~180MB with FFmpeg, LDAP, curl, gosu |

**Docker Compose** (`docker/docker-compose.yml`): single service with SQLite by default, optional PostgreSQL.

**Entrypoint** (`docker/entry.sh`): PUID/PGID management, Docker secrets loading (`_FILE` env var suffix), venv activation.

**Healthcheck** (`docker/healthcheck.sh`): HTTP check on port 9000.

---

## LEGACY ASSESSMENT

### Deprecated Fields & Technical Debt

| Location | Issue | Details |
|----------|-------|---------|
| `db/models/recipe/recipe.py:182` | `recipeCuisine` | Deprecated column, retained for backward compatibility |
| `db/models/recipe/recipe.py:183` | `is_ocr_recipe` | Deprecated column, OCR functionality replaced by OpenAI |
| `db/models/recipe/recipe.py:16-17` | `recipe_ingredient` uses `ordering_list` | SQLAlchemy `ordering_list` is known to have quirks with bulk operations |
| `.pylintrc` present | Legacy lint config | Ruff is the current linter (`pyproject.toml`), `.pylintrc` may be unused |
| `docs/` directory | MkDocs doc site | Maintained separately, may diverge from code |
| `mealie.egg-info/` | Build artifact | Committed to repo, should be in `.gitignore` |

### Migration & Alembic Status

- **47 migration files** in `mealie/alembic/versions/`
- Alembic runs at every startup via `init_db.py` (`db/init_db.py:30`)
- Migration check: `db_is_at_head()` function (`init_db.py:55-66`) verifies schema is current
- Fix scripts in `db/fixes/`: `fix_group_with_no_name`, `fix_migration_data`, `fix_slug_food_names`

### Test Coverage Assessment

| Category | Path | Scope |
|----------|------|-------|
| Unit Tests | `tests/unit_tests/` | Core, parser, pkgs, repositories, schemas, services, validators |
| Integration Tests | `tests/integration_tests/` | Admin, user, recipe, group, household, organizer API endpoints |
| E2E Tests | `tests/e2e/` | Playwright: login flow |
| Multi-Tenant Tests | `tests/multitenant_tests/` | Multi-group/household scenarios |
| Frontend Tests | `frontend/app/tests/` | Vitest |

**Notable test gaps**:
- No comprehensive E2E tests for recipe creation, meal planning, or shopping list flows
- Limited frontend component tests
- `services_tests/` coverage depth is unclear
- No load/performance tests

### Security Considerations

| Area | Implementation | Source |
|------|---------------|--------|
| Password Hashing | bcrypt | `pyproject.toml:18` |
| JWT | PyJWT with HS256 | `core/dependencies/dependencies.py:24` |
| Login Lockout | Configurable max attempts + lockout time | Settings: `SECURITY_MAX_LOGIN_ATTEMPTS`, `SECURITY_USER_LOCKOUT_TIME` |
| CORS | Restricted to localhost:3000 in dev | `app.py:112-121` |
| Rate Limiting | Not implemented | UNVERIFIED: No rate limit middleware found |
| Audit Logging | Timeline events for recipes, no global audit trail | Only recipe timeline events exist |

### Architectural Observations

**Strengths**:
- Clean layered architecture with clear separation (routes → services → repos → models → DB)
- Strong typing throughout: Python generics on repos (`RepositoryGeneric[Schema, Model]`), Pydantic everywhere, TypeScript frontend
- Multi-tenancy is well-designed with group/household scoping auto-applied at the repository layer
- Event bus decouples side effects from request/response flow
- Strategy pattern for scraping enables extensibility
- Scheduler for background tasks avoids cron dependency
- Comprehensive i18n (40 locales) with server-side translations

**Potential Concerns**:
- `RepositoryGeneric` at `repos/repository_generic.py:33` has 517 lines — some methods could be extracted (pagination, ordering, search are already somewhat modular)
- `RecipeService` at `services/recipe/recipe_service.py:62` has 586 lines, mixing CRUD, permission checks, OpenAI, ZIP import, and template rendering — consider splitting
- AssociationProxy for `household_id` on `RecipeModel` (`db/models/recipe/recipe.py:55`) is clever but may cause unexpected query behavior
- Some repositories do raw SQL (e.g., `repository_recipes.py` has `can_update` logic in `RecipeService` using SQL text blocks at `recipe_service.py:76-107`)
- No global request ID or tracing middleware for debugging across layers
- Frontend and backend versions are tightly coupled — no API versioning scheme
- `mealie.egg-info/` should not be committed

### Dependency Health

| Dependency | Version | Notes |
|-----------|---------|-------|
| FastAPI | 0.136.1 | Current (as of 2026-05) |
| SQLAlchemy | 2.0.49 | Current 2.x series |
| Pydantic | 2.13.3 | Current v2 |
| Vue/Nuxt | Nuxt 4 RC | Pre-release, may have breaking changes before stable |
| recipe-scrapers | 15.11.0 | Actively maintained |
| OpenAI | 2.33.0 | Current v2 SDK |
| Pillow | 12.2.0 | Current |
| psycopg2-binary | 2.9.12 | Optional PostgreSQL driver |
| yt-dlp | 2026.3.17 | For video recipe extraction |
| Unused? | `.pylintrc` | Ruff is configured in `pyproject.toml` — pylint may be dead config |

### Key Inferences (UNVERIFIED)

- `UNVERIFIED:` The `mealie.egg-info/` directory is likely a build artifact that was accidentally committed and is not needed at runtime.
- `UNVERIFIED:` The `.pylintrc` file at the repo root is likely unused since Ruff is configured in `pyproject.toml` for all linting.
- `UNVERIFIED:` No evidence of API rate limiting — there is no middleware or dependency that enforces request throttling.
- `UNVERIFIED:` No evidence of structured application-level logging outside of Python's `logging` module — no OpenTelemetry, Sentry, or DataDog integration.
- `UNVERIFIED:` The `docs/` directory appears to be a standalone MkDocs documentation site, separate from the main application code.
- `UNVERIFIED`: OpenAI transcription service (`RecipeScraperOpenAITranscription`) is referenced in `scraper_strategies.py` but no test coverage was found for it.
- `UNVERIFIED`: The `yt-dlp` dependency (`pyproject.toml:48`) suggests video-based recipe extraction, but no explicit route or service was found handling video uploads.
