# Task Breakdown Prompts — MiniPOS

> Use these prompts to have your AI agent break down work into manageable tasks. Great for planning sprints, tracking progress, or generating GitHub issues.

---

## How to Use

1. Load `SYSTEM_PROMPT.md` as context first
2. Copy the relevant prompt below
3. AI will generate structured tasks you can paste into GitHub Issues, Notion, Linear, or any tracker
4. Adjust estimates based on your actual speed

---

## Master Task Breakdown Prompt

> Use this to get a full project plan with all phases

```
You are a senior project manager helping plan a solo-dev POS/ERP system called MiniPOS. Using the project context from SYSTEM_PROMPT.md, create a complete task breakdown.

For each task, provide:
- Task ID (e.g., BE-001, FE-001, MB-001)
- Title
- Description (1-2 sentences)
- Layer: Backend (BE) / Frontend (FE) / Mobile (MB) / DevOps (DO) / Docs (DC)
- Priority: P0 (must-have) / P1 (should-have) / P2 (nice-to-have)
- Estimated time (hours) — assume a mid-level developer
- Dependencies (other task IDs)
- Acceptance criteria (checkboxes)

Organize tasks into these phases:
1. Phase 0 — Project Setup & DevOps
2. Phase 1 — Authentication & User Management
3. Phase 2 — Product & Category Management
4. Phase 3 — Supplier Management
5. Phase 4 — Customer Management
6. Phase 5 — Inventory Management
7. Phase 6 — Payment & Receipt
8. Phase 7 — Dashboard & Reports
9. Phase 8 — Mobile App (Flutter)
10. Phase 9 — Polish, Testing, Deployment

For each phase, also include:
- Total estimated hours
- Key milestone / deliverable
- Definition of done

Output as Markdown with clear sections.
```

---

## Sprint Planning Prompt

> Use this when starting a new week/sprint

```
I'm working on MiniPOS (see SYSTEM_PROMPT.md for context). I'm a solo developer working approximately {X} hours this week.

I have completed the following:
- {List completed modules/features}

My current state:
- {Describe what's working, what's partially done}

Known issues/blockers:
- {List any bugs or problems}

Based on this, create a sprint plan for this week:

1. List 3-5 tasks I can realistically complete in {X} hours
2. For each task, provide:
   - Clear description of what to build
   - Files to create/modify
   - Estimated hours
   - Definition of done (testable criteria)
3. Suggest an order to tackle them (considering dependencies)
4. Identify any risks or things I might get stuck on
5. Suggest a "stretch goal" if I finish early

Be realistic about estimates for a solo dev who is also learning Python/FastAPI.
```

---

## Single Module Breakdown Prompt

> Use this to plan a specific module in detail

```
Break down the {MODULE_NAME} module for MiniPOS into granular development tasks.

Context: See SYSTEM_PROMPT.md. This module needs backend API, frontend UI, and eventually mobile support.

For the BACKEND, break into:
1. Database model(s) and migration
2. Pydantic schemas (request/response)
3. Repository layer (data access)
4. Service layer (business logic)
5. API router (endpoints)
6. Unit tests
7. Integration tests

For the FRONTEND, break into:
1. TypeScript types/interfaces
2. API hooks (TanStack Query)
3. Table component (list view)
4. Form component (create/edit)
5. Detail component (single view)
6. Page components (list page, detail page)
7. Integration with router and sidebar

For each task:
- Estimate time in hours
- List files to create
- Define acceptance criteria
- Note any dependencies on other modules

Also flag:
- Edge cases to watch out for
- Common mistakes to avoid
- Things that should be tested carefully
```

---

## Bug Fix / Investigation Prompt

```
I'm working on MiniPOS and encountered this issue:

**What I expected:** {expected behavior}
**What happened:** {actual behavior}
**Error message (if any):** {paste error}
**Relevant code file(s):** {list files}

Help me:
1. Identify the root cause
2. Suggest a fix with code changes
3. Identify if this bug could exist in other places (same pattern)
4. Suggest a test to prevent regression
```

---

## Refactoring Task Prompt

```
Review the following code from MiniPOS module {MODULE_NAME} and suggest refactoring:

{Paste code or file path}

Evaluate for:
1. Code duplication that can be extracted
2. Missing error handling
3. Performance concerns (N+1 queries, unnecessary DB calls)
4. Type safety issues
5. Missing validation
6. Convention violations per SYSTEM_PROMPT.md rules
7. Opportunities to use the BaseRepository pattern better

For each suggestion:
- Explain why it matters
- Show the refactored code
- Rate impact: Low / Medium / High
- Rate effort: Quick fix / Moderate / Significant
```

---

## Database Migration Task Prompt

```
I need to modify the database schema for MiniPOS module {MODULE_NAME}.

Current state:
{Describe current models/tables}

Required changes:
{Describe what needs to change}

Help me:
1. Update the SQLAlchemy model(s) in app/models/
2. Create the Alembic migration script
3. Update Pydantic schemas if affected
4. Update repository queries if affected
5. Identify any data migration needed for existing records
6. Flag any breaking changes to the API

Important:
- Use async SQLAlchemy 2.0 syntax
- Follow the project conventions from SYSTEM_PROMPT.md
- Consider backward compatibility
```

---

## API Endpoint Design Task Prompt

```
Design a new API endpoint for MiniPOS:

Feature: {Describe what the endpoint should do}
Module: {Which module it belongs to}

Provide:
1. HTTP method and URL path (following REST conventions and /api/v1/ prefix)
2. Request body schema (Pydantic model)
3. Response schema (Pydantic model)
4. Query parameters (if list/filter endpoint)
5. Authentication requirement (public / logged-in / admin-only)
6. Business logic / validation rules
7. Error cases and their HTTP status codes
8. Example request and response JSON

Also consider:
- Does this affect any existing endpoints?
- Does this need new DB queries in the repository?
- Should this invalidate any frontend caches?
```

---

## Feature Request Evaluation Prompt

```
I'm considering adding this feature to MiniPOS:

Feature: {Describe the feature}
User story: As a {role}, I want to {action} so that {benefit}

Help me evaluate:
1. **Complexity assessment** — How hard is this to build? (1-10)
2. **Affected layers** — Which parts of the codebase need changes?
3. **Database changes** — Any new tables or columns needed?
4. **API changes** — New endpoints or modifications to existing?
5. **Frontend work** — New pages/components needed?
6. **Time estimate** — Hours for a solo developer
7. **Dependencies** — What must exist before this can be built?
8. **Risks** — What could go wrong? Edge cases?
9. **Recommendation** — Should I build it now, later, or skip it?

Be practical — I'm a solo dev learning Python. Don't over-engineer.
```

---

## Daily Standup / Progress Check Prompt

```
MiniPOS daily check-in. Context in SYSTEM_PROMPT.md.

Yesterday I worked on:
- {What you did}

Today I plan to:
- {What you want to do}

I'm stuck on:
- {Any blockers}

Based on this:
1. Am I on track with the overall project plan?
2. Any suggestions to unblock me?
3. Is there a simpler approach I should consider?
4. What should I prioritize if I run short on time?
```

---

## Release Checklist Prompt

```
I'm preparing to release MiniPOS {version} with these features:
- {List features/modules completed}

Generate a release checklist:

1. **Code quality**
   - All tests passing?
   - No TypeScript/Python errors?
   - Linting clean?

2. **Database**
   - All migrations applied?
   - Seed data working?
   - Backup current DB?

3. **API**
   - All endpoints documented in Swagger?
   - Breaking changes noted?
   - API versioning correct?

4. **Frontend**
   - Build succeeds (no warnings)?
   - Responsive tested?
   - Error states handled?

5. **Security**
   - Environment variables set?
   - JWT secrets rotated?
   - CORS configured properly?
   - No secrets in code?

6. **Deployment**
   - Docker images build correctly?
   - docker-compose up works from scratch?
   - Health check endpoints working?

7. **Documentation**
   - README updated?
   - API changelog updated?
   - .env.example up to date?
```