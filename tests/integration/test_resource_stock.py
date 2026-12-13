from test_appointment_api import appointment_urls


def resource_payload(lot="L-STOCK"):
    return {
        "gtin": "03453120000011", "lot": lot, "category": "consumable",
        "production_date": "2026-01-01", "due_date": "2027-01-01",
        "reception_date": "2026-01-02", "max_units": 10, "unit": "pills",
    }


def test_booking_locks_units_and_deleting_releases_them(client):
    base, payload = appointment_urls(client)
    resource = client.post(f"{base}/resources", json=resource_payload()).json()
    created = client.post(f"{base}/appointments", json={
        **payload, "allocations": [{"resource_id": resource["id"], "units": 4}],
    })
    assert created.status_code == 201
    assert client.get(f"{base}/resources/{resource['id']}").json()["units_left"] == 6
    consumptions = client.get(f"{base}/appointments/{created.json()['id']}/consumptions").json()
    assert len(consumptions) == 1 and consumptions[0]["status"] == "locked"
    assert consumptions[0]["reserved_at"] is not None

    assert client.delete(f"{base}/appointments/{created.json()['id']}").status_code == 204
    assert client.get(f"{base}/resources/{resource['id']}").json()["units_left"] == 10


def test_insufficient_units_rejects_booking(client):
    base, payload = appointment_urls(client)
    resource = client.post(f"{base}/resources", json=resource_payload()).json()
    response = client.post(f"{base}/appointments", json={
        **payload, "allocations": [{"resource_id": resource["id"], "units": 11}],
    })
    assert response.status_code == 409
    assert response.json()["message_id"] == "insufficient_units"
    assert client.get(f"{base}/resources/{resource['id']}").json()["units_left"] == 10


def test_registering_use_returns_part_of_allocation(client):
    base, payload = appointment_urls(client)
    resource = client.post(f"{base}/resources", json=resource_payload()).json()
    created = client.post(f"{base}/appointments", json={
        **payload, "allocations": [{"resource_id": resource["id"], "units": 4}],
    }).json()
    consumption = client.get(f"{base}/appointments/{created['id']}/consumptions").json()[0]

    used = client.post(f"{base}/appointments/{created['id']}/consumptions/{consumption['id']}/use", json={"units": 3})
    assert used.status_code == 200
    assert used.json()["status"] == "used" and used.json()["units"] == 3
    assert used.json()["used_at"] is not None
    assert client.get(f"{base}/resources/{resource['id']}").json()["units_left"] == 7

    again = client.post(f"{base}/appointments/{created['id']}/consumptions/{consumption['id']}/use", json={"units": 3})
    assert again.json()["message_id"] == "consumption_already_used"


def test_used_stock_is_not_restored_on_delete(client):
    base, payload = appointment_urls(client)
    resource = client.post(f"{base}/resources", json=resource_payload()).json()
    created = client.post(f"{base}/appointments", json={
        **payload, "allocations": [{"resource_id": resource["id"], "units": 4}],
    }).json()
    consumption = client.get(f"{base}/appointments/{created['id']}/consumptions").json()[0]
    client.post(f"{base}/appointments/{created['id']}/consumptions/{consumption['id']}/use", json={"units": 4})
    client.delete(f"{base}/appointments/{created['id']}")
    assert client.get(f"{base}/resources/{resource['id']}").json()["units_left"] == 6


def test_edit_without_allocations_keeps_locked_stock(client):
    base, payload = appointment_urls(client)
    resource = client.post(f"{base}/resources", json=resource_payload()).json()
    created = client.post(f"{base}/appointments", json={
        **payload, "allocations": [{"resource_id": resource["id"], "units": 4}],
    }).json()

    edited = client.patch(f"{base}/appointments/{created['id']}", json={
        **payload, "starts_at": "2026-12-10T15:00:00+00:00",
    })

    assert edited.status_code == 200
    assert client.get(f"{base}/resources/{resource['id']}").json()["units_left"] == 6
    consumptions = client.get(f"{base}/appointments/{created['id']}/consumptions").json()
    assert len(consumptions) == 1 and consumptions[0]["status"] == "locked"


def test_multi_resource_booking_does_not_leak_stock_when_one_is_short(client):
    base, payload = appointment_urls(client)
    enough = client.post(f"{base}/resources", json=resource_payload(lot="L-ENOUGH")).json()
    short = client.post(f"{base}/resources", json={**resource_payload(lot="L-SHORT"), "max_units": 3}).json()

    response = client.post(f"{base}/appointments", json={
        **payload, "allocations": [
            {"resource_id": enough["id"], "units": 4},
            {"resource_id": short["id"], "units": 4},
        ],
    })

    assert response.status_code == 409
    assert response.json()["message_id"] == "insufficient_units"
    assert client.get(f"{base}/resources/{enough['id']}").json()["units_left"] == 10
    assert client.get(f"{base}/appointments").json() == []


def test_edit_can_keep_all_units_of_a_lot(client):
    base, payload = appointment_urls(client)
    resource = client.post(f"{base}/resources", json={**resource_payload(), "max_units": 10}).json()
    created = client.post(f"{base}/appointments", json={
        **payload, "allocations": [{"resource_id": resource["id"], "units": 10}],
    }).json()
    assert client.get(f"{base}/resources/{resource['id']}").json()["units_left"] == 0

    edited = client.patch(f"{base}/appointments/{created['id']}", json={
        **payload, "starts_at": "2026-12-10T16:00:00+00:00",
        "allocations": [{"resource_id": resource["id"], "units": 10}],
    })

    assert edited.status_code == 200
    assert client.get(f"{base}/resources/{resource['id']}").json()["units_left"] == 0
    consumptions = client.get(f"{base}/appointments/{created['id']}/consumptions").json()
    assert len(consumptions) == 1 and consumptions[0]["units"] == 10


def test_edit_can_release_part_of_an_allocation(client):
    base, payload = appointment_urls(client)
    resource = client.post(f"{base}/resources", json=resource_payload()).json()
    created = client.post(f"{base}/appointments", json={
        **payload, "allocations": [{"resource_id": resource["id"], "units": 8}],
    }).json()

    edited = client.patch(f"{base}/appointments/{created['id']}", json={
        **payload, "allocations": [{"resource_id": resource["id"], "units": 3}],
    })

    assert edited.status_code == 200
    assert client.get(f"{base}/resources/{resource['id']}").json()["units_left"] == 7
    consumptions = client.get(f"{base}/appointments/{created['id']}/consumptions").json()
    assert len(consumptions) == 1 and consumptions[0]["units"] == 3
