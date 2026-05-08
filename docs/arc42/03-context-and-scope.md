# 3. Context and Scope

## 3.1 System Context Diagram

```mermaid
graph TB
    subgraph "External Actors"
        USER["User / Home Cook"]
        ADMIN["Admin / System Administrator"]
        API_CLIENT["API Client / Automation"]
    end

    subgraph "External Systems"
        WEB["Recipe Websites<br/>(recipe-scrapers via HTTPS)"]
        AI["OpenAI API<br/>(image-to-recipe extraction)"]
        SMTP["SMTP Server<br/>(email notifications)"]
        AUTH_PROV["LDAP / OIDC Provider<br/>(authentication)"]
        APPRISE["Apprise<br/>(push notifications)"]
    end

    subgraph "System Boundary"
        MEALIE["Mealie<br/>Self-hosted Recipe Manager<br/>FastAPI + Nuxt 4"]
    end

    USER -->|"HTTPS: Web UI / REST API"| MEALIE
    ADMIN -->|"HTTPS: Admin UI / API"| MEALIE
    API_CLIENT -->|"HTTPS: REST API"| MEALIE
    MEALIE -->|"HTTPS: scrape recipes"| WEB
    MEALIE -->|"HTTPS: image analysis"| AI
    MEALIE -->|"SMTP: send emails"| SMTP
    MEALIE -->|"LDAP/OIDC: authenticate"| AUTH_PROV
    MEALIE -->|"HTTP: push notifications"| APPRISE
```

## 3.2 Business Context

Mealie operates as the central repository for a household's recipe collection. It replaces scattered bookmarks, paper clippings, and ad-hoc meal planning with a unified, searchable, self-hosted system.

**Primary business processes:**
1. **Recipe ingestion** — manual creation, URL scraping, ZIP import, or image-based extraction (OpenAI)
2. **Recipe organization** — via categories, tags, tools, cookbooks, and multi-purpose labels
3. **Meal planning** — calendar-based with rules (category/tag filters per day)
4. **Shopping list generation** — auto-generated from meal plan entries, with manual items and multi-purpose labels
5. **Recipe sharing** — via public links (share tokens) or public group exploration

## 3.3 In Scope

| Area | Features | Source |
|------|----------|--------|
| Recipe Management | CRUD, pagination, search, filtering, duplicate detection | `SYSTEM_OVERVIEW.md:21` |
| URL Import | Multi-strategy scraping (recipe-scrapers, OpenAI, OpenGraph) | `SYSTEM_OVERVIEW.md:22` |
| Meal Planning | Calendar-based with category/tag rules | `SYSTEM_OVERVIEW.md:23` |
| Shopping Lists | Auto-generated, manual items, multi-purpose labels | `SYSTEM_OVERVIEW.md:24` |
| Cookbooks | Curated collections with filter rules | `SYSTEM_OVERVIEW.md:25` |
| Multi-Tenancy | Group (top-level) + Household (sub-tenant) with scoped data | `SYSTEM_OVERVIEW.md:26` |
| Authentication | JWT, OAuth2, OIDC, LDAP, cookie sessions | `SYSTEM_OVERVIEW.md:27` |
| Internationalization | 40 locales, server-side translations | `SYSTEM_OVERVIEW.md:28` |
| OpenAI Integration | Image-to-recipe extraction, AI scrap fallback | `SYSTEM_OVERVIEW.md:29` |
| Event/Notification | Webhook publishing, Apprise push notifications | `SYSTEM_OVERVIEW.md:30` |
| Data Portability | ZIP import/export, group data exports | `SYSTEM_OVERVIEW.md:31` |
| Public Sharing | Token-based recipe sharing, public group exploration | `SYSTEM_OVERVIEW.md:32` |

## 3.4 Out of Scope

- **Mobile native apps** — no iOS or Android native clients; the web UI is mobile-responsive
- **Grocery delivery integration** — no API connections to Instacart, Amazon Fresh, etc.
- **Point-of-sale / inventory management** — no barcode scanning, stock tracking, or expiry management
- **Nutritional database** — beyond user-entered nutritional data per recipe
- **Recipe translation** — no machine translation of recipe content between locales
- **Social features** — no follower models, recipe ratings across instances, or comment federation
- **Video processing** — the `yt-dlp` dependency (`pyproject.toml:48`) is present but no dedicated route for video-to-recipe extraction was found
- **Multi-master replication** — no support for offline-first or P2P sync between instances
- **Plugin system** — no hot-loadable third-party extensions or hooks API

## 3.5 External Interfaces

| Interface | Protocol | Direction | Source |
|-----------|----------|-----------|--------|
| User / Browser | HTTPS (Web UI) | Inbound | `frontend/nuxt.config.ts` |
| API Client | HTTPS (REST) | Inbound | `routes/__init__.py:20` |
| Recipe Websites | HTTPS (scrape) | Outbound | `services/scraper/scraper.py:25` |
| OpenAI API | HTTPS (REST) | Outbound | `services/openai/__init__.py` |
| SMTP Server | SMTP | Outbound | `services/email/` |
| LDAP Server | LDAP | Outbound | `core/security/providers/ldap_provider.py` |
| OIDC Provider | OIDC / HTTP | Outbound | `core/security/providers/openid_provider.py` |
| Apprise | HTTP(S) | Outbound | `services/event_bus_service/event_bus_listeners.py` |
