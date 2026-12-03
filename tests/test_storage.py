import json

import pytest

from electricity import storage


@pytest.fixture()
def store(tmp_path):
    return storage.Store(tmp_path / "state.json")


def test_empty_store_returns_defaults(store):
    state = store.load()

    assert state["appliances"] == []
    assert state["settings"]["days_per_month"] == 30


def test_add_appliance_is_persisted(store, tmp_path):
    created = store.add_appliance(
        {"name": "Fridge", "watts": 120, "hours_per_day": 5, "category": "Kitchen"}
    )

    reopened = storage.Store(tmp_path / "state.json").load()
    assert len(reopened["appliances"]) == 1
    assert reopened["appliances"][0]["id"] == created["id"]
    assert reopened["appliances"][0]["name"] == "Fridge"


def test_client_supplied_id_is_ignored_on_create(store):
    created = store.add_appliance(
        {"id": "made-up", "name": "TV", "watts": 80, "hours_per_day": 4}
    )

    assert created["id"] != "made-up"


def test_update_changes_values_and_keeps_the_id(store):
    created = store.add_appliance({"name": "TV", "watts": 80, "hours_per_day": 4})

    updated = store.update_appliance(
        created["id"], {"name": "Big TV", "watts": 110, "hours_per_day": 5}
    )

    assert updated["id"] == created["id"]
    assert updated["name"] == "Big TV"
    assert store.load()["appliances"][0]["watts"] == 110


def test_update_missing_appliance_raises(store):
    with pytest.raises(KeyError):
        store.update_appliance("nope", {"name": "X", "watts": 1, "hours_per_day": 1})


def test_delete_removes_only_that_row(store):
    first = store.add_appliance({"name": "A", "watts": 10, "hours_per_day": 1})
    store.add_appliance({"name": "B", "watts": 10, "hours_per_day": 1})

    store.delete_appliance(first["id"])

    assert [row["name"] for row in store.load()["appliances"]] == ["B"]


def test_delete_missing_appliance_raises(store):
    with pytest.raises(KeyError):
        store.delete_appliance("nope")


def test_settings_are_saved(store):
    store.save_settings({"duty_percent": 5, "meter_rent": 10})

    settings = store.load()["settings"]
    assert settings["duty_percent"] == 5
    assert settings["meter_rent"] == 10


def test_broken_file_falls_back_to_defaults(tmp_path):
    path = tmp_path / "state.json"
    path.write_text("{ not json", encoding="utf-8")

    state = storage.Store(path).load()

    assert state["appliances"] == []
    assert state["settings"]["duty_percent"] == 10.0


def test_invalid_rows_are_skipped_on_load(tmp_path):
    path = tmp_path / "state.json"
    path.write_text(
        json.dumps(
            {
                "appliances": [
                    {"id": "a", "name": "Good", "watts": 10, "hours_per_day": 1},
                    {"id": "b", "name": "Bad", "watts": -10, "hours_per_day": 1},
                ],
                "settings": {"duty_percent": 5},
            }
        ),
        encoding="utf-8",
    )

    state = storage.Store(path).load()

    assert [row["name"] for row in state["appliances"]] == ["Good"]
    assert state["settings"]["duty_percent"] == 5
