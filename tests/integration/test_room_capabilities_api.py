from conftest import REGISTRATION, authenticate
from uuid import uuid4


def setup_local(client):
    response = client.post("/clinics/register", json=REGISTRATION)
    assert response.status_code == 201
    client.url_name = response.json()["url_name"]
    authenticate(client)
    return f"/clinic/locals/{client.url_name}"


def create_room(client, base, code="R-CAP-1"):
    response = client.post(f"{base}/rooms", json={"code": code, "name": "Box"})
    assert response.status_code == 201, response.text
    return response.json()["id"]


def create_procedure(client, base, code="P-CAP-1"):
    response = client.post(f"{base}/procedure-types", json={"code": code, "name": "Limpieza", "duration_minutes": 30})
    assert response.status_code == 201, response.text
    return response.json()["id"]


def test_capabilities_roundtrip(client):
    base = setup_local(client)
    room_id = create_room(client, base)
    first = create_procedure(client, base, "P-CAP-1")
    second = create_procedure(client, base, "P-CAP-2")
    url = f"{base}/rooms/{room_id}/capabilities"

    assert client.get(url).json() == {"procedure_type_ids": []}
    response = client.put(url, json={"procedure_type_ids": [first, second, first]})
    assert response.status_code == 200
    assert set(response.json()["procedure_type_ids"]) == {first, second}
    assert set(client.get(url).json()["procedure_type_ids"]) == {first, second}

    assert client.put(url, json={"procedure_type_ids": []}).status_code == 200
    assert client.get(url).json() == {"procedure_type_ids": []}


def test_replacing_with_overlapping_ids_does_not_conflict(client):
    base = setup_local(client)
    room_id = create_room(client, base)
    ids = [create_procedure(client, base, f"P-CAP-{index}") for index in range(4)]
    url = f"{base}/rooms/{room_id}/capabilities"

    assert client.put(url, json={"procedure_type_ids": ids[:2]}).status_code == 200
    response = client.put(url, json={"procedure_type_ids": ids})

    assert response.status_code == 200
    assert set(response.json()["procedure_type_ids"]) == set(ids)


def test_capabilities_reject_foreign_procedure_and_room(client):
    base = setup_local(client)
    room_id = create_room(client, base)
    url = f"{base}/rooms/{room_id}/capabilities"

    assert client.put(url, json={"procedure_type_ids": [str(uuid4())]}).status_code == 404
    assert client.get(f"{base}/rooms/{uuid4()}/capabilities").status_code == 404


def test_worker_cannot_write_capabilities(client):
    base = setup_local(client)
    room_id = create_room(client, base)
    from conftest import real_user_token
    from care.domain.user import Role

    client.headers.update({"Authorization": f"Bearer {real_user_token(client, client.session_factory, role=Role.WORKER)}"})
    assert client.put(f"{base}/rooms/{room_id}/capabilities", json={"procedure_type_ids": []}).status_code == 403
