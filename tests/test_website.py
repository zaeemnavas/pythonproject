"""Tests for the website pages, using Flask's built-in test client."""

import pytest

import website
from electricity import storage

VALID = {
    "name": "Bedroom AC",
    "category": "Cooling",
    "watts": "1500",
    "hours_per_day": "4",
    "quantity": "1",
}


@pytest.fixture()
def client(tmp_path, monkeypatch):
    # Give every test its own empty data file.
    monkeypatch.setattr(website, "store", storage.Store(tmp_path / "state.json"))
    website.app.config.update(TESTING=True, SECRET_KEY="test", WTF_CSRF_ENABLED=False)
    with website.app.test_client() as test_client:
        yield test_client


def test_dashboard_loads(client):
    response = client.get("/")

    assert response.status_code == 200
    assert b"This month at a glance" in response.data


def test_appliances_page_starts_empty(client):
    response = client.get("/appliances")

    assert response.status_code == 200
    assert b"Nothing added yet" in response.data


def test_adding_an_appliance_shows_it_on_the_list(client):
    response = client.post("/appliances/new", data=VALID, follow_redirects=True)

    assert response.status_code == 200
    assert b"Appliance added" in response.data
    assert b"Bedroom AC" in response.data


def test_bad_input_shows_an_error_and_keeps_the_page(client):
    response = client.post("/appliances/new", data=dict(VALID, watts="0"))

    assert response.status_code == 400
    assert b"must be more than 0" in response.data
    assert website.store.load()["appliances"] == []


def test_editing_an_appliance(client):
    client.post("/appliances/new", data=VALID)
    appliance_id = website.store.load()["appliances"][0]["id"]

    page = client.get(f"/appliances/{appliance_id}/edit")
    assert page.status_code == 200
    assert b"Bedroom AC" in page.data

    response = client.post(
        f"/appliances/{appliance_id}/edit", data=dict(VALID, name="Hall AC"), follow_redirects=True
    )

    assert response.status_code == 200
    assert b"Appliance updated" in response.data
    assert website.store.load()["appliances"][0]["name"] == "Hall AC"


def test_deleting_an_appliance(client):
    client.post("/appliances/new", data=VALID)
    appliance_id = website.store.load()["appliances"][0]["id"]

    client.post(f"/appliances/{appliance_id}/delete")

    assert website.store.load()["appliances"] == []


def test_sample_household_fills_the_dashboard(client):
    client.post("/appliances/sample")
    page = client.get("/")

    assert b"sample Kerala household" in page.data
    assert b"units below the 250-unit limit" in page.data


def test_report_shows_the_bill(client):
    client.post("/appliances/sample")
    page = client.get("/report")

    assert page.status_code == 200
    assert b"Total payable" in page.data
    assert b"Electricity duty" in page.data


def test_tariff_page_saves_settings(client):
    page = client.get("/tariff")
    assert page.status_code == 200
    assert b"Telescopic slabs" in page.data

    client.post(
        "/tariff",
        data={
            "days_per_month": "30",
            "fuel_surcharge_per_unit": "0.15",
            "duty_percent": "10",
            "meter_rent": "6",
        },
        follow_redirects=True,
    )

    assert website.store.load()["settings"]["fuel_surcharge_per_unit"] == 0.15


def test_picker_shows_common_appliances_first(client):
    page = client.get("/appliances/new").get_data(as_text=True)

    assert "Common appliances" in page
    assert "More appliances" in page
    # The common group is written before the rest of the list.
    assert page.index("Ceiling fan") < page.index("Vacuum cleaner")


def test_search_filters_the_appliance_list(client):
    page = client.get("/appliances/new?q=fan").get_data(as_text=True)

    assert "Ceiling fan" in page
    assert "Refrigerator (180 L)" not in page


def test_search_understands_common_words(client):
    page = client.get("/appliances/new?q=fridge").get_data(as_text=True)

    assert "Refrigerator (180 L)" in page
    assert "Ceiling fan" not in page


def test_search_with_no_match_says_so(client):
    page = client.get("/appliances/new?q=helicopter").get_data(as_text=True)

    assert "No appliance matches" in page


def test_choosing_an_appliance_fills_the_form(client):
    page = client.get("/appliances/new?pick=Ceiling%20fan").get_data(as_text=True)

    assert 'value="75"' in page          # watts
    assert 'value="8"' in page           # hours per day
    assert "Filled in from" in page
    assert "is-picked" in page


def test_unknown_page_returns_404(client):
    response = client.get("/does-not-exist")

    assert response.status_code == 404
    assert b"does not exist" in response.data
