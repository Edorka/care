# Implementation Plan: [FEATURE]

**Branch**: `[###-feature-name]` | **Date**: [DATE] | **Spec**: [link]
**Summary**: [what gets built, from the spec]

## Technical Context

**Language/Version**: Python [3.x]  
**Primary Dependencies**: [each with one-line justification — constitution IV]  
**Storage**: SQLAlchemy + Alembic migrations — SQLite in-memory (tests), SQLite file (development), PostgreSQL (production). ORM models live only in `infrastructure/` (constitution II).  
**Testing**: [e.g. pytest]  
**Target Platform**: [e.g. Linux server]  
**Constraints**: [performance, scale, regulatory]

## Constitution Check (GATE — must pass before design, re-check after)

| Principle | Verdict | Evidence |
|---|---|---|
| I. Privacy: inventory, audit, erasure addressed | PASS/FAIL | [where in this plan] |
| II. Hexagonal: no inward dependency violations | PASS/FAIL | [layer map below] |
| III. i18n: no hardcoded strings, locale-aware formats | PASS/FAIL | [catalog strategy] |
| IV. Brevity: every dependency justified | PASS/FAIL | [list above] |
| V. SDD: spec approved before this plan | PASS/FAIL | [spec link] |

## Project Structure

```text
backend/[app]/
  domain/          [entities + repository ports this feature adds]
  application/     [use cases + external ports this feature adds]
  infrastructure/  [adapters implementing those ports]

tests/
  unit/            [domain + use cases, no infrastructure]
  integration/     [adapters against real services]
  contract/        [port conformance suites run against each adapter]
```

## Privacy Controls Design

[Concretize the spec's Privacy section: encryption points, audit events emitted,
data-mapping between domain entities and persistence (what gets pseudonymized,
what never leaves the clinical service), erasure propagation.]

## i18n Points

[Which surfaces emit user-facing text; catalog keys strategy; locale-dependent
formats touched.]

## Complexity Tracking (only if a constitution violation is taken)

| Violation | Why needed | Simpler alternative rejected because |
|---|---|---|
| [e.g. extra layer] | [reason] | [reason] |
