import numpy as np
import pytest

from electricity import calc
from electricity.models import DEFAULT_SETTINGS, Appliance


def appliance(name="Fan", watts=100, hours=10, quantity=1, category="Cooling"):
    return Appliance("id-" + name, name, watts, hours, quantity, category)


SETTINGS = dict(DEFAULT_SETTINGS)


# ---------------------------------------------------------------- units ---
def test_daily_units_for_one_appliance():
    assert calc.daily_units(appliance(watts=100, hours=10)) == pytest.approx(1.0)


def test_quantity_multiplies_the_units():
    assert calc.daily_units(appliance(watts=75, hours=8, quantity=3)) == pytest.approx(1.8)


def test_monthly_units_use_the_billing_days():
    assert calc.monthly_units(appliance(watts=100, hours=10), 30) == pytest.approx(30.0)
    assert calc.monthly_units(appliance(watts=100, hours=10), 31) == pytest.approx(31.0)


def test_numpy_array_and_empty_case():
    items = [appliance("A", 100, 10), appliance("B", 2000, 3)]

    vector = calc.monthly_units_array(items, 30)

    assert isinstance(vector, np.ndarray)
    assert vector.sum() == pytest.approx(30 + 180)
    assert calc.monthly_units_array([], 30).size == 0


def test_group_units_add_up_to_the_whole():
    items = [
        appliance("AC", 1500, 4, category="Cooling"),
        appliance("Fridge", 120, 5, category="Kitchen"),
        appliance("Fan", 75, 8, category="Cooling"),
    ]

    groups = calc.group_units(items, 30)

    assert groups["Cooling"] == pytest.approx(180 + 18)
    assert groups["Kitchen"] == pytest.approx(18)
    assert sum(groups.values()) == pytest.approx(216)


# ------------------------------------------------------------- energy ----
def test_telescopic_energy_charge_at_200_units():
    # 50 x 3.35 + 50 x 4.25 + 50 x 5.35 + 50 x 7.20
    charge, rows = calc.energy_charge(200)

    assert charge == pytest.approx(1007.50)
    assert len(rows) == 4
    assert rows[0]["label"] == "0-50"
    assert rows[0]["rate"] == 3.35
    assert rows[-1]["amount"] == pytest.approx(50 * 7.20)


def test_telescopic_energy_charge_at_the_250_limit():
    charge, rows = calc.energy_charge(250)

    assert charge == pytest.approx(1432.50)
    assert len(rows) == 5


def test_one_unit_more_switches_to_the_flat_rate():
    charge, rows = calc.energy_charge(251)

    assert charge == pytest.approx(251 * 6.75)  # 1694.25
    assert len(rows) == 1
    assert rows[0]["rate"] == 6.75


@pytest.mark.parametrize(
    "units, rate",
    [(300, 6.75), (301, 7.60), (350, 7.60), (351, 7.95), (400, 7.95),
     (401, 8.25), (500, 8.25), (501, 9.20), (900, 9.20)],
)
def test_flat_rate_bands(units, rate):
    charge, _ = calc.energy_charge(units)

    assert charge == pytest.approx(units * rate)


def test_zero_units_has_no_charge():
    charge, rows = calc.energy_charge(0)

    assert charge == 0
    assert rows == []


# -------------------------------------------------------- fixed charge ---
@pytest.mark.parametrize(
    "units, fixed",
    [(10, 50), (50, 50), (51, 85), (100, 85), (101, 105), (150, 105),
     (151, 140), (200, 140), (201, 160), (250, 160), (251, 220), (300, 220),
     (301, 240), (350, 240), (351, 260), (400, 260), (401, 285), (500, 285),
     (501, 310), (1200, 310)],
)
def test_fixed_charge_follows_the_slab(units, fixed):
    assert calc.fixed_charge(units) == fixed


# --------------------------------------------------------------- bill ----
def test_bill_at_200_units():
    bill = calc.bill(200, SETTINGS)

    assert bill["energy"] == pytest.approx(1007.50)
    assert bill["fixed"] == 140
    assert bill["duty"] == pytest.approx(100.75)     # 10% of energy
    assert bill["meter_rent"] == 6
    assert bill["fuel_surcharge"] == pytest.approx(20.00)  # 0.10 per unit
    assert bill["total"] == pytest.approx(1274.25)
    assert bill["average_rate"] == pytest.approx(1274.25 / 200)
    assert bill["mode"] == "telescopic"


def test_bill_marks_non_telescopic_above_250_units():
    bill = calc.bill(260, SETTINGS)

    assert bill["mode"] == "non-telescopic"
    assert bill["energy"] == pytest.approx(260 * 6.75)


def test_duty_and_surcharge_follow_the_settings():
    settings = dict(SETTINGS, duty_percent=0, meter_rent=0, fuel_surcharge_per_unit=0)

    bill = calc.bill(100, settings)

    assert bill["duty"] == 0
    assert bill["meter_rent"] == 0
    assert bill["fuel_surcharge"] == 0
    assert bill["total"] == pytest.approx(bill["energy"] + bill["fixed"])
    assert bill["total"] == pytest.approx(167.50 + 212.50 + 85)


def test_no_units_means_no_bill():
    bill = calc.bill(0, SETTINGS)

    assert bill["total"] == 0
    assert bill["average_rate"] == 0


# -------------------------------------------------------------- alert ----
def test_alert_near_the_250_unit_limit():
    alert = calc.next_limit_alert(240, SETTINGS)

    assert alert is not None
    assert alert["limit"] == 250
    assert alert["units_to_go"] == pytest.approx(10.0)
    assert alert["extra_cost"] > 300  # crossing 250 costs far more than 10 units
    assert alert["bill_after"] > 0


def test_no_alert_when_the_limit_is_far_away():
    assert calc.next_limit_alert(100, SETTINGS) is None


def test_no_alert_just_after_a_limit():
    # 251 units is 49 units below 300, further than the 25-unit warning window.
    assert calc.next_limit_alert(251, SETTINGS) is None


def test_no_alert_with_no_consumption():
    assert calc.next_limit_alert(0, SETTINGS) is None
