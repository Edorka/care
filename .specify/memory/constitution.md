# Care Constitution

Version: 1.0.0 · Ratified: 2026-12-08

Core principles governing every spec, plan and implementation in this project.

## I. Privacy by Design (NON-NEGOTIABLE)

Patient data is special-category health data under GDPR Art. 9 (LOPDGDD applies).

- Data minimization: collect only fields a story explicitly justifies.
- No patient data in logs, errors, analytics or URLs.
- Encryption at rest and in transit for all personal data.
- Every access to clinical data leaves an audit record (who, when, what, why).
- Erasure and portability (Art. 17, 20) are design constraints, not add-ons.
- Clinical data is never used for tests, demos or analytics without anonymization.
- Every spec MUST complete the Privacy & Data Protection section; an empty one blocks planning.

## II. Hexagonal Architecture

Dependencies point inward only. The domain never imports frameworks or infrastructure.

```
backend/<app>/
  domain/           entities, value objects, domain errors, repository ports
  application/      use cases, DTOs, external service ports
  infrastructure/   adapters: db, http, messaging, auth; composition root
```

- Ports are defined by the layer that consumes them (domain/application).
- Adapters are interchangeable without touching inner layers; tests prove it.
- No framework decorators, ORM models or HTTP types inside domain or application.

## III. Internationalization

- No hardcoded user-facing strings anywhere; all text resolves from message
  catalogs keyed by stable message ids.
- Dates, times, numbers, currencies and phone numbers format via locale-aware
  libraries, never string concatenation.
- The data model stores codes and enums, not localized text; translation happens
  at presentation.
- Adding a locale MUST require only a new catalog, no code changes.

## IV. Code Brevity

- No comments. Names carry meaning: long descriptive names, short functions.
- One level of abstraction per function; small early returns over nesting.
- Standard library first; a dependency needs a justification in the plan.
- No speculative abstractions, options or configuration nobody asked for.

## V. Spec-Driven Development

- Work order: spec → plan → tasks → implement. No code without an approved spec.
- Specs describe what and why; plans describe how; tasks are executable checklists.
- Every plan passes the Constitution Check gate before and after design.

## Governance

This constitution supersedes all other practices. Amendments require a version
bump (MAJOR: principle changes, MINOR: guidance, PATCH: wording) and propagation
to every template that depends on the changed principle.
