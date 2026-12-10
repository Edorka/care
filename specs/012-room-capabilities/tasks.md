# Tasks: Room Capabilities and Frontend Refinement

**Input**: plan.md + spec.md from `specs/012-room-capabilities/`
**Prerequisites**: constitution check in plan.md passes

## Phase 1: Backend domain + persistence

- [ ] T001 Add `RoomCapability` entity to `backend/care/domain/clinic_catalog.py`
- [ ] T002 Add `RoomCapabilityRepository` port to `backend/care/domain/clinic_catalog_repository.py`
- [ ] T003 Add list/replace use cases to `backend/care/application/catalog_use_cases.py`
- [ ] T004 Add `RoomCapabilityModel` + mappers in `backend/care/infrastructure/persistence/models.py`
- [ ] T005 Add `SqlRoomCapabilityRepository` in `backend/care/infrastructure/persistence/clinic_catalog_repository_sql.py`
- [ ] T006 Create `migrations/versions/0007_room_capabilities.py`

## Phase 2: Backend HTTP

- [ ] T007 Add capability schemas in `backend/care/infrastructure/http/schemas.py`
- [ ] T008 Add GET/PUT `/rooms/{room_id}/capabilities` in `backend/care/infrastructure/http/app.py`

## Phase 3: Frontend

- [ ] T009 Remove all `AgendaPanel` renders and file; clean dead message keys and CSS
- [ ] T010 Reorder appointment form fields: date after procedure
- [ ] T011 Add `DemoNotice` (notice + GitHub icon/link, 0.85em) in `App.jsx`; render bottom on clinic, before submit on login/register
- [ ] T012 Extend catalogs en/es with new labels; keep parity
- [ ] T013 Build room capability editor (search + multi-checkbox) in rooms view
- [ ] T014 Filter booking form rooms to capable procedures (empty = unrestricted)
- [ ] T015 Add minimal CSS for capability editor and notice/link

## Phase 4: Tests and verification

- [ ] T016 Unit + integration tests for capability endpoints and filtering
- [ ] T017 Run pytest, `node --test`, `npm run build`

## Dependencies & Parallelism

- Phase 1 → Phase 2 (needs port/model)
- Phase 3 frontend items T009–T015 touch distinct files and can run together after catalog keys settle
- Phase 4 after all implementation
