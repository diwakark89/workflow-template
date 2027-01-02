# Feature: Category Management

## Human Orientation

### Overview

A category is a broad subject group for certification exams, such as Cloud or Cybersecurity. Platform
administrators create, rename and delete categories so that exams stay organised and people can narrow
the catalog by subject.

Administrators work from the Categories screen, where each category also opens the list of its exams.
Everyone else meets categories as labels and filters: a short list on the home page, a filter in the
exam guide directory and the category name beside exams, attempts and insights.

A category does not own exam content. Exams hold their own domains, topics and questions, and a
category cannot be deleted while any exam that has not been deleted still uses it.

### Feature Snapshot

| Field | Summary |
| --- | --- |
| Business capability | Maintain the subject groups that exams are filed under and found by |
| Primary actors | Platform administrators; visitors and signed-in users who browse by category |
| User value | Exams are grouped consistently, and people can narrow the catalog by subject |
| Current state | `COMPLETED`: create, edit, delete and reads are implemented. Not verified on a deployment. |
| Main entry points | `/admin/categories`, the home page category strip and the category filter on `/exams` |
| Turned on by | Always on. Writing needs `PLATFORM_ADMIN_ACCESS`, which the seed grants to `SUPER_ADMIN` only. |
| Primary components | Frontend, Web Service (content module), PostgreSQL |
| Key boundaries | Deleting a category never deletes exams. Active category names are unique, ignoring letter case. |

### Actors and User Value

| Actor | Need or goal | Value provided |
| --- | --- | --- |
| Platform administrator | Keep the subject list accurate | Create, edit and delete categories, and open one to manage its exams |
| Visitor or signed-in user | Find exams by subject | Category links on the home page and a filter in the exam guide directory |
| Administrator editing an exam | File the exam under one or more subjects | Category pickers in the exam forms |

### Current User Experience

Administrators:

- The Categories screen lists each category's name and description, with **Manage Exams**, **Edit** and
  **Delete** actions.
- **Create Category** and **Edit** open a form with a name, description, icon and colour.
- **Delete** stays disabled until the administrator types the category name exactly.
- A signed-in user without administrator access sees "Access Denied". A signed-out visitor is sent to
  the login page.
- A failed create, edit or delete shows a general "Failed to ... category" message without the reason.

Visitors and signed-in users:

- The home page shows up to five categories under "Certification categories". Each one opens the exam
  guide directory filtered to it, and the strip is hidden when no category qualifies.
- The exam guide directory at `/exams` offers a category filter.
- Category names appear beside exams, for example on guide directory cards, practice sets, attempt
  review and Insights. Favourite exam cards use the category colour.
- While creating a private exam, a user is shown a matching official exam with its category name.

### Scope and Boundaries

#### In Scope

- Category records: name, description, icon and colour.
- The Categories screen and the category API.
- The rule that protects categories still used by exams.

#### Out of Scope

- Choosing an exam's categories and managing its exams: [Exam Management](../exam-management/README.md).
- Ranking categories for the home page: [Popular catalog](../exam-discovery/popular-catalog.md).
- The exam guide directory and exam search: [Exam Guide](../exam-guide/README.md) and
  [Exam Search](../exam-search/README.md).
- Vendors: [Certification catalog taxonomy](../exam-management/certification-catalog-taxonomy.md).
- A public page for browsing categories. There is no `/categories` route.

### Capability Map

This feature has one capability of its own and no child documents. Other features use its categories.

| Sub-feature or capability slice | Document | Purpose | Current state |
| --- | --- | --- | --- |
| Category administration | This README | Keep the list of subjects accurate | `COMPLETED` |
| Exam membership | [Exam Management](../exam-management/README.md) | File each exam under a primary category and optional others | `COMPLETED` |
| Home page categories | [Popular catalog](../exam-discovery/popular-catalog.md) | Surface the most practised categories | `COMPLETED` |

### End-to-End Journey

1. An administrator opens **Categories** from the admin page.
2. They create a category. Its name is trimmed and checked against the other active categories.
3. Exams are filed under it from its exam list or from an exam form.
4. Visitors can then narrow published exam guides to that category.

### Current Status and Direction

#### Current Implementation

- Administrators can create, edit and delete categories. Deletion hides the record and keeps it.
- Every change invalidates the public catalog caches.

#### Known Gaps or Limitations

- The Categories screen and the exam form pickers show at most 20 categories, in no set order. The
  client asks for the category list without paging, so it receives one default page.
- Failure messages hide the reason, such as a duplicate name. A failed list load shows "No categories yet".
- The delete warning says linked records can be affected, but not that deletion is refused while
  exams still use the category.
- The form requires a name of up to 64 characters, a 10 to 300 character description, an icon and a
  colour. The server requires only a non-blank name.
- When a category has no stored description, icon or colour, the edit form is filled with fallback
  values, and saving stores them.
- The chosen icon appears only in the category forms. The colour appears there and on favourite exam
  cards.
- A home page category can open an empty directory. The home list does not require a published Exam
  Guide, and the directory does.
- No analytics event is recorded when a category is created, edited or deleted, although
  `CATEGORY_CREATED` is declared.
- The API description of delete says exams and their content are removed too. They are not.
- Exam search matches category aliases, but no screen or seed data creates any.
- Unused front-end code remains: `front-end/src/features/home/components/category-card.tsx`,
  `front-end/src/components/shared/category-icon.tsx`, `front-end/src/data/mock-categories.ts`, the
  `useCatalogFacets` hook and the `HomeExamSearch` component, which groups results by category.

#### FUTURE or Deferred

- None currently documented.

## Engineering Reference

### Components Involved

| Component | Current role |
| --- | --- |
| Frontend (Next.js) | Categories screen and forms, exam form pickers, home page strip and directory filter |
| Web Service (Spring Boot) | Content module: category API, validation, deletion rule and cache invalidation |
| AI Engine (FastAPI/Python) | Not applicable — categories are not part of any AI operation |
| Data Processor (FastAPI/Python) | Not applicable — it only maps `exam.category_id` in its data model |
| Cleanup Service (Spring Boot) | Not applicable — no category retention job |
| Database (PostgreSQL/pgvector) | Stores categories, exam memberships and the home page ranking; pgvector is not used |

### Technical Data Flow

```text
Administrator on /admin/categories → useCategories and mutation hooks → categories-service
  ↓
/api/v1/categories → CategoryController → CategoryService → ICategoryRepository
  ↓
category table, then catalog cache invalidation after commit
```

### Shared Business Rules

- Reading `/api/v1/categories` needs a signed-in user with a linked account. Any role can read.
- Creating, updating and deleting need `PLATFORM_ADMIN_ACCESS`. Administrator changes are written to
  the audit log.
- Names are trimmed and must not be blank. Description, icon and colour are trimmed, and a blank value
  is stored as empty.
- An update replaces all four fields, so an omitted description, icon or colour is cleared.
- Deletion is refused while any non-deleted exam uses the category as its primary category or as an
  additional one.
- A deleted category's name can be used again.
- The home page lists a category only when it has a public, active, non-deleted exam with a web
  address. It ranks by completed attempts, then newest first.
- The ranking counts are refreshed on a schedule, every 12 hours by default.
- Exam search, for signed-in users, matches only the name of an exam's primary category.

### Failure and Edge-Case Behavior

| Scenario | Expected behavior | Owner |
| --- | --- | --- |
| Blank name | `400` `INVALID_REQUEST`; nothing is saved | Web Service |
| Name already used by an active category | `409` `DUPLICATE_RESOURCE` | Web Service |
| Unknown or deleted category | `404` `RESOURCE_NOT_FOUND` | Web Service |
| Delete while exams still use it | `409` `RESOURCE_CONFLICT`; the category stays | Web Service |
| Signed out | `401` from the API; the admin route redirects to login | Web Service and Frontend |
| Signed in without the permission | `403` for writes; the screen shows "Access Denied" | Web Service and Frontend |
| Form value out of range | Inline message; no request is sent | Frontend |

### Code Touch Map

| Area | Path | Key symbol | Purpose |
| --- | --- | --- | --- |
| Frontend screen | `front-end/src/app/(main)/admin/categories/page.tsx` | `AdminCategoriesPage` | List, delete confirmation and access check |
| Frontend create form | `front-end/src/app/(main)/admin/categories/add-category-modal.tsx` | `AddCategoryModal` | Create a category |
| Frontend edit form | `front-end/src/app/(main)/admin/categories/edit-category-modal.tsx` | `EditCategoryModal` | Edit a category |
| Frontend client | `front-end/src/services/categories-service.ts` | `getCategories` | API calls and field mapping |
| Frontend validation | `front-end/src/lib/validators.ts` | `createCategorySchema` | Form limits |
| Web Service API | `web-service/content/src/main/java/com/skillify/mcq/content/category/controller/CategoryController.java` | `CategoryController` | Routes, permissions and paging |
| Web Service rules | `web-service/content/src/main/java/com/skillify/mcq/content/category/service/impl/CategoryService.java` | `CategoryService` | Name rules, deletion rule and cache invalidation |
| Web Service queries | `web-service/content/src/main/java/com/skillify/mcq/content/category/repository/ICategoryRepository.java` | `ICategoryRepository` | Active category queries and soft delete |
| Home page list | `web-service/content/src/main/java/com/skillify/mcq/content/catalog/repository/CatalogExamRepository.java` | `findPopularCategories` | Which categories the home page shows |
| Directory filter | `web-service/content/src/main/java/com/skillify/mcq/content/examguide/repository/ExamGuideDirectoryRepository.java` | `ExamGuideDirectoryRepository` | Category filter and its options |
| Exam search | `web-service/content/src/main/java/com/skillify/mcq/content/search/repository/IExamSearchRepository.java` | `SEARCH_SQL` | Category name and alias matching |
| AI Engine | Not applicable — categories are not part of any AI operation | — | — |
| Data Processor | `data-processor/src/db/models.py` | `category_id` | Data model mapping only |
| Cleanup Service | Not applicable — no category retention job | — | — |
| Database | `common/db/ddl/02_indexes.sql` | `uidx_category_name_active` | Unique active name |
| Tests | `web-service/content/src/test/java/com/skillify/mcq/content/category/service/CategoryServiceTest.java` | `CategoryServiceTest` | Deletion rule |

### Related APIs

Both list endpoints accept `page` (default 0) and `size` (default 20, at most 200).

| Method | Endpoint | Owner | Purpose |
| --- | --- | --- | --- |
| `GET` | `/api/v1/categories` | Web Service content | List active categories by name, without exams |
| `GET` | `/api/v1/categories/withExam` | Web Service content | List active categories with linked exam IDs and names |
| `GET` | `/api/v1/categories/{id}` | Web Service content | Read one active category |
| `POST` | `/api/v1/categories` | Web Service content | Create a category; returns `201` |
| `PUT` | `/api/v1/categories/{id}` | Web Service content | Replace a category's fields |
| `DELETE` | `/api/v1/categories/{id}` | Web Service content | Soft delete an unused category |
| `GET` | `/api/v1/catalog/popular` | Web Service content | Public home page categories and exams |
| `GET` | `/api/v1/public/exam-guides` | Web Service content | Public directory, filtered by `categoryId` |
| `GET` | `/api/v1/public/exam-guides/facets` | Web Service content | Public filter options, including categories |
| `GET` | `/api/v1/search/exams` | Web Service content | Signed-in exam search; returns each match's primary category |

### Related Database Objects

| Table/View/SQL/Index | Purpose |
| --- | --- |
| `category` | Name, description, icon key, colour and soft delete audit fields |
| `uidx_category_name_active` | Unique name among active categories, ignoring letter case |
| `exam.category_id` | Every exam's primary category; the database blocks removing a referenced row |
| `exam_category` | All categories an exam is filed under, one row per pair |
| `category_popularity_stat` | Completed attempt counts used to rank home page categories |

### Tests and Acceptance Evidence

| Scenario or acceptance signal | Expected result | Evidence |
| --- | --- | --- |
| Write permissions | Administrators succeed; other and anonymous callers are refused | `web-service/content/src/test/java/com/skillify/mcq/content/category/controller/CategoryControllerAuthorizationTest.java` |
| API responses | List, paging, read, create, update, delete, `404` and `409` with a mocked service | `web-service/content/src/test/java/com/skillify/mcq/content/category/controller/CategoryControllerTest.java` |
| Deletion rule | Unused categories are soft deleted; used or missing ones are rejected | `web-service/content/src/test/java/com/skillify/mcq/content/category/service/CategoryServiceTest.java` |
| Single category read in the client | Maps the record; only `404` means "not found" | `front-end/src/services/__tests__/categories-service.test.ts` |

**Not proven yet:** name trimming and duplicate checks in the service, the unique index, the
Categories screen and both forms.

### Related Docs

- [Master Feature Index](../README.md)
- [API documentation](../../api/README.md)
- [Database documentation](../../database/README.md)

### AI Agent Notes

- Keep deletion refusing categories that exams still use. Do not add a cascade to exams.
- A new write path must call `publishCatalogueVisibilityChanged`.
- The category list endpoints are paged. Do not assume one call returns every category.
- Update this README and the Master Feature Index when scope, rules or ownership change.
