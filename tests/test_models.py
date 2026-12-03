import pytest

from electricity import models


def test_parses_a_valid_appliance():
    appliance = models.parse_appliance(
        {"name": "  Bedroom AC  ", "watts": "1500", "hours_per_day": "4", "category": "cooling"}
    )

    assert appliance.name == "Bedroom AC"
    assert appliance.watts == 1500
    assert appliance.hours_per_day == 4
    assert appliance.quantity == 1
    assert appliance.category == "Cooling"
    assert appliance.id


def test_round_trip_keeps_the_id():
    original = models.parse_appliance(
        {"name": "TV", "watts": 80, "hours_per_day": 4, "category": "Entertainment"}
    )

    assert models.parse_appliance(original.to_dict()) == original


def test_given_id_is_kept():
    appliance = models.parse_appliance(
        {"name": "TV", "watts": 80, "hours_per_day": 4}, appliance_id="abc123"
    )

    assert appliance.id == "abc123"


@pytest.mark.parametrize(
    "payload",
    [
        {"name": "", "watts": 100, "hours_per_day": 1},
        {"name": "   ", "watts": 100, "hours_per_day": 1},
        {"name": "Fan", "watts": 0, "hours_per_day": 1},
        {"name": "Fan", "watts": -5, "hours_per_day": 1},
        {"name": "Fan", "watts": "abc", "hours_per_day": 1},
        {"name": "Fan", "watts": 100, "hours_per_day": 25},
        {"name": "Fan", "watts": 100, "hours_per_day": -1},
        {"name": "Fan", "watts": 100, "hours_per_day": 1, "quantity": 0},
        {"name": "Fan", "watts": 100, "hours_per_day": 1, "quantity": 2.5},
        {"name": "Fan", "watts": 100, "hours_per_day": 1, "category": "Spaceship"},
        {"name": "Fan", "watts": 25000, "hours_per_day": 1},
        {"name": "x" * 61, "watts": 100, "hours_per_day": 1},
    ],
)
def test_rejects_bad_appliances(payload):
    with pytest.raises(models.ValidationError):
        models.parse_appliance(payload)


def test_settings_default_to_the_kerala_tariff():
    settings = models.parse_settings({})

    assert settings["duty_percent"] == 10.0
    assert settings["meter_rent"] == 6.0
    assert settings["fuel_surcharge_per_unit"] == 0.10
    assert settings["days_per_month"] == 30


def test_settings_merge_over_the_current_values():
    current = {"duty_percent": 10.0, "meter_rent": 6.0, "days_per_month": 30}

    settings = models.parse_settings({"days_per_month": 31}, current)

    assert settings["days_per_month"] == 31
    assert settings["duty_percent"] == 10.0
    assert "unknown_key" not in settings


@pytest.mark.parametrize(
    "payload",
    [
        {"days_per_month": 0},
        {"days_per_month": 32},
        {"duty_percent": -1},
        {"duty_percent": 50},
        {"meter_rent": -2},
        {"fuel_surcharge_per_unit": 9},
    ],
)
def test_rejects_bad_settings(payload):
    with pytest.raises(models.ValidationError):
        models.parse_settings(payload)
