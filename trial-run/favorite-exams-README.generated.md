# Favorite exams

## Human Orientation

### Overview

Favorite exams lets a signed-in user keep a short list of exams they are working toward, so they can get back to them quickly.

The Favorites page shows each saved exam with its category, question count and practice set count. A user can open the exam's practice sets or remove it from the list.

The feature is hidden at present: no menu links to the page, and no screen adds a favorite. Both the page and the API still work.

### Feature Snapshot

| Field | Summary |
| --- | --- |
| Status | `LOCAL_ONLY`: built but hidden. Deployment is not verified from the repository. |
| Used by | Signed-in users |
| Value | A short list of target exams, one click from practice |
| Where it starts | `/favorites`, reachable by address only |
| Turned on by | `SHOW_FAVORITES`, off, hides the menu links and quota card |
| Never does | Lists or removes another user's favorites |

### What people can do today

- **Signed-in user:** see saved exams, newest first, with totals for exams, questions and practice sets.
- **Signed-in user:** refresh the list, open an exam's practice sets or remove an exam.

### Scope

**In scope:** saving, listing and removing favorite exams.

**Out of scope:** exam pages and practice sets, which belong to exam discovery.

### The normal journey

1. The user opens the Favorites page. A visitor is asked to log in.
2. The system loads that user's active favorites.
3. The user opens a saved exam, or removes it.
4. A removal is saved and the card disappears at once.
5. If the removal fails, the card returns and an error message appears.

### Current status

**Works today**

- Listing, refreshing and removing favorites.
- Adding through the API, with a limit of three and no duplicates.

**Known gaps**

- The navigation and footer links are turned off.
- No screen calls the add action, although the empty state says "Heart an exam guide to save it here".
- The limit is fixed at three. Plan entitlements seed a `FAVORITES_LIMIT` of 20 or unlimited for some plans, which is not applied.
- Adding checks that the exam exists, but not that the user may see it or that it is still active.

**Later**

- None known

## Engineering Reference

### Components

| Component | Role |
| --- | --- |
| Frontend (Next.js) | Favorites page, remove action and a locally persisted copy of saved exam ids |
| Web Service, assessment module | Favorites API, limit, ownership and analytics events |
| Database (PostgreSQL) | `favorite_exam` rows |

### How data moves

```text
signed-in user
  -> /favorites
  -> GET | DELETE /api/v1/favorites
  -> FavoriteExamService
  -> favorite_exam, with exam, category, vendor and set counts
  -> favorite cards
```

### Shared business rules

- A user has at most three active favorites.
- An exam appears once in a user's active list, enforced by a partial unique index.
- Removing a favorite marks the row deleted and records who removed it. The row stays.
- Deleting an exam also removes its favorites.
- Practice set and question counts include only active, public, standard sets with an active version.

### When things go wrong

| Situation | What happens |
| --- | --- |
| Not signed in | The page shows a login prompt. |
| Fourth favorite | The API rejects the request. |
| Exam already saved | The API returns a conflict. |
| Exam id does not exist | The API returns not found. |
| Removing another user's favorite | The API returns not found. |
| Remove request fails | The card is restored and an error is shown. |

### Code Touch Map

| Area | Path | Key symbol | Watch out for |
| --- | --- | --- | --- |
| Page | `front-end/src/app/(main)/favorites/page.tsx` | `FavoritesPage` | Restore the card when removal fails |
| Component | `front-end/src/features/favorites/components/favorite-exam-card.tsx` | `FavoriteExamCard` | Ownership badge for private exams |
| Client state | `front-end/src/features/favorites/store.ts` | `useFavoritesStore` | Server records are the source of truth |
| API client | `front-end/src/services/favorites-service.ts` | `listFavorites` | Remove takes the favorite id, not the exam id |
| Route protection | `front-end/src/proxy.ts` | `/favorites` entry | Page requires a session |
| Controller | `web-service/assessment/src/main/java/com/skillify/mcq/assessment/favorite/controller/FavoriteExamController.java` | `FavoriteExamController` | User comes from the session, never the request |
| Service | `web-service/assessment/src/main/java/com/skillify/mcq/assessment/favorite/service/impl/FavoriteExamService.java` | `MAX_FAVORITES` | Must match the frontend constant |
| Exam cleanup | `web-service/assessment/src/main/java/com/skillify/mcq/assessment/port/AssessmentContentPortAdapter.java` | `softDeleteFavoritesByExamId` | Called when an exam is deleted |
| Schema | `common/db/ddl/01_schema.sql` | `favorite_exam` | Deleted rows need audit fields |
| Index | `common/db/ddl/02_indexes.sql` | `uidx_favorite_exam_user_exam_active` | One active row per user and exam |
| Test | `web-service/assessment/src/test/java/com/skillify/mcq/assessment/favorite/service/FavoriteExamServiceTest.java` | `addFavoriteThrowsWhenLimitReached` | Limit, duplicate, missing exam and ownership |
| Test | `front-end/src/app/(main)/favorites/__tests__/page.test.tsx` | `FavoritesPage` | Login prompt, cards and refresh |

### Related documents

- [Feature index](../README.md)

### Notes for agents

- The limit lives in two places: `front-end/src/lib/constants.ts` and `FavoriteExamService`.
