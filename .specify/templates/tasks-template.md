# Tasks: [FEATURE NAME]

**Input**: plan.md + spec.md from `specs/###-feature-name/`
**Prerequisites**: constitution check in plan.md passes

Format: `- [ ] [ID] [P?] [Story?] Description with exact file path`
- **[P]**: parallelizable (different files, no dependencies)
- **[Story]**: belongs to user story US1/US2/... (story phases only)

## Phase 1: Setup

- [ ] T001 Create layer skeleton per plan.md structure
- [ ] T002 [P] Configure lint + test tooling

## Phase 2: Foundational (BLOCKS all stories)

- [ ] T003 [P] Message catalog scaffold with locale fallback (constitution III)
- [ ] T004 [P] Audit event emitter port + adapter (constitution I)

**Checkpoint**: foundation ready, stories can proceed in parallel

## Phase 3: User Story 1 – [Title] (P1) 🎯 MVP

**Independent test**: [from spec]

- [ ] T005 [P] [US1] [Entity] + repository port in `backend/[app]/domain/...`
- [ ] T006 [US1] [Use case] in `backend/[app]/application/...`
- [ ] T007 [P] [US1] [Adapter] in `backend/[app]/infrastructure/...`
- [ ] T008 [US1] Audit + privacy verification for spec's Privacy section
- [ ] T009 [US1] Tests: unit (use case), contract (adapter)

**Checkpoint**: US1 fully functional on its own

## Phase 4+: User Story N – [Title] (PN)

[repeat Phase 3 pattern per story]

## Final Phase: Cross-Cutting

- [ ] TXXX Localization pass: zero user-facing strings outside catalogs
- [ ] TXXX Privacy pass: spec.md Success Criteria privacy items verified
- [ ] TXXX Run spec.md acceptance scenarios end-to-end

## Dependencies & Parallelism

- Setup → Foundational → any story phase (stories independent) → Final
- Tasks marked [P] touch different files and can run together
