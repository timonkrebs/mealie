# Open Questions — Structural Disagreements

Recorded during the 1.3d three-perspective walkthrough. These are points where
the documented architecture and the actual codebase disagree, or where internal
patterns conflict.

## Disagreements

1. **`mealie.repos` imports `mealie.services` (dependency direction)**
   The layered architecture documented in `SYSTEM_OVERVIEW.md:73-98` and
   `docs/arc42/05-building-block-view.md` shows repos as a data-access layer
   consumed by services. The import graph (`docs/architecture/grimp.dot`) shows
   `mealie.repos -> mealie.services`, which reverses this dependency. This is a
   concrete violation of the documented layering. Likely cause: some repository
   implementations call service methods (e.g., for side effects during data
   access). **Should ADR-0001 formalize an exception for this, or should the
   repos be refactored to eliminate the reverse edge?**

2. **`RecipeService` (586 lines) violates Single Responsibility**
   `SYSTEM_OVERVIEW.md:563` notes that `RecipeService` (`services/recipe/recipe_service.py:62`)
   mixes CRUD, permission checks, OpenAI integration, ZIP import, template
   rendering, and asset management. This conflicts with the generally clean
   layered architecture elsewhere. The service layer should be split at least
   into `RecipeCrudService`, `RecipeImportService`, and `RecipePermissionService`.

3. **`mealie.egg-info/` and `.pylintrc` — dead artifacts in VCS**
   `SYSTEM_OVERVIEW.md:587-588` flags these as UNVERIFIED dead config. They are
   committed to the repository but serve no current purpose (Ruff replaces pylint;
   `mealie.egg-info/` is a build artifact). This is a VCS hygiene disagreement
   with the principle of keeping the repo clean.

4. **No API versioning vs. documented API surface**
   `SYSTEM_OVERVIEW.md:567` notes the lack of API versioning. The documented
   API surface (`routes/__init__.py:20-35`) hardcodes `/api/` as the prefix
   with no version segment. This becomes a problem if breaking changes are
   needed. The preferred approach should be decided before the first breaking
   change lands.

5. **AssociationProxy for `household_id` on RecipeModel**
   `RecipeModel.household_id` is an `AssociationProxy` to `user.household_id`
   (`db/models/recipe/recipe.py:55`). This is documented as "clever but may
   cause unexpected query behavior" (`SYSTEM_OVERVIEW.md:564`). The C4 model
   shows `household_id` as a direct database relationship, but the actual
   implementation is indirect. The impendance mismatch between the logical
   model and the physical model should be reconciled.

6. **Rate limiting: documented as missing, not confirmed missing**
   `SYSTEM_OVERVIEW.md:547` lists rate limiting under UNVERIFIED. The security
   posture of the system depends on whether this is intentional (relying on
   reverse-proxy enforcement) or an oversight. This should be promoted to a
   formal ADR or explicitly documented as out-of-scope.

7. **Event bus should be async-first, but has sync fallback**
   `EventBusService.dispatch()` (`services/event_bus_service/event_bus_service.py:92-96`)
   uses `BackgroundTasks` when available but falls back to synchronous publishing.
   This means slow webhook listeners can block the request-response cycle in
   certain configurations. The documented architecture (`SYSTEM_OVERVIEW.md:316-321`)
   describes this as a background system, but the sync fallback undermines that.
