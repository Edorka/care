# AGENTS

This project is spec-driven (Spec Kit layout) and Python-based.

The graphify skill is available for codebase questions (architecture, file
relationships, project content). When `graphify-out/` exists, treat such
questions as graphify queries first.

Before any change, read `.specify/memory/constitution.md`. Its principles are
non-negotiable: privacy by design (GDPR Art. 9), hexagonal architecture,
i18n, code brevity, spec-first.

## Workflow

1. Feature spec: `.specify/templates/spec-template.md` → `specs/###-name/spec.md`
2. Plan (with constitution gate): plan-template.md → `specs/###-name/plan.md`
3. Tasks: tasks-template.md → `specs/###-name/tasks.md`
4. Implement tasks in order. Never write code without steps 1–3.

## Code rules

- Layers: `domain/` (entities, ports) ← `application/` (use cases) ←
  `infrastructure/` (adapters, composition root). Dependencies point inward only.
- No comments. Long descriptive names, short functions, early returns, stdlib first.
- No hardcoded user-facing strings; all text via message catalogs.
- No patient data in logs, errors, URLs or analytics. Clinical reads/writes
  emit audit events.
- Persistence: SQLAlchemy + Alembic migrations. SQLite in-memory (tests),
  SQLite file (dev), PostgreSQL (prod). ORM models exist only in
  `infrastructure/`; domain and application never import SQLAlchemy.
