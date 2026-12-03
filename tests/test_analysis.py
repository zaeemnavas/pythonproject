import pytest

from electricity import analysis
from electricity.models import DEFAULT_SETTINGS, Appliance, parse_appliance


def appliance(name, watts, hours, category="Other", quantity=1):
    return Appliance(f"id-{name}", name, watts, hours, quantity, category)


SETTINGS = dict(DEFAULT_SETTINGS)


def test_ranking_is_biggest_first_with_ranks():
    items = [
        appliance("Fridge", 120, 5, "Kitchen"),
        appliance("AC", 1500, 4, "Cooling"),
        appliance("Fan", 75, 8, "Cooling", quantity=3),
    ]

    rows = analysis.enrich(items, SETTINGS)

    assert [row["name"] for row in rows] == ["AC", "Fan", "Fridge"]
    assert [row["rank"] for row in rows] == [1, 2, 3]
    assert rows[0]["units_month"] == pytest.approx(180.0)
    assert sum(row["share"] for row in rows) == pytest.approx(100.0, abs=0.2)


def test_appliance_costs_add_up_to_the_bill():
    items = [
        appliance("AC", 1500, 4, "Cooling"),
        appliance("Geyser", 2000, 0.5, "Water Heating"),
        appliance("TV", 80, 4, "Entertainment"),
    ]

    overview = analysis.build_overview(items, SETTINGS)
    total_cost = sum(row["cost_month"] for row in overview["appliances"])

    assert total_cost == pytest.approx(overview["summary"]["bill_month"], abs=0.1)


def test_category_breakdown_covers_all_units():
    items = [
        appliance("AC", 1500, 4, "Cooling"),
        appliance("Geyser", 2000, 0.5, "Water Heating"),
    ]

    rows = analysis.category_breakdown(items, SETTINGS)

    assert rows[0]["category"] == "Cooling"
    assert sum(row["units_month"] for row in rows) == pytest.approx(180 + 30)


def test_ac_gets_the_inverter_advice():
    items = [appliance("AC", 1500, 4, "Cooling"), appliance("TV", 80, 4, "Entertainment")]

    tips = analysis.suggest(analysis.enrich(items, SETTINGS), 7.0)

    assert tips[0]["appliance"] == "AC"
    assert tips[0]["title"] == "An inverter AC pays for itself"


def test_ordinary_fan_gets_the_bldc_advice():
    items = [appliance("Fan", 75, 8, "Cooling"), appliance("TV", 80, 4, "Entertainment")]

    tips = analysis.suggest(analysis.enrich(items, SETTINGS), 7.0)
    fan_tip = next(tip for tip in tips if tip["appliance"] == "Fan")

    assert fan_tip["title"] == "Switch to a BLDC fan"


def test_old_bulbs_get_the_led_advice():
    items = [appliance("Old bulb", 60, 4, "Lighting"), appliance("TV", 80, 4, "Entertainment")]

    tips = analysis.suggest(analysis.enrich(items, SETTINGS), 7.0)

    assert any(tip["title"] == "Replace these with LED" for tip in tips)


def test_always_on_devices_get_standby_advice():
    items = [appliance("Set-top box", 10, 24, "Entertainment"),
             appliance("AC", 1500, 4, "Cooling")]

    tips = analysis.suggest(analysis.enrich(items, SETTINGS), 7.0)
    standby = next(tip for tip in tips if tip["appliance"] == "Set-top box")

    assert standby["title"] == "On all day, all month"


def test_fridge_gets_efficiency_advice_not_a_timer():
    items = [appliance("Fridge", 120, 5, "Kitchen"), appliance("AC", 1500, 4, "Cooling")]

    tips = analysis.suggest(analysis.enrich(items, SETTINGS), 7.0)
    fridge = next(tip for tip in tips if tip["appliance"] == "Fridge")

    assert fridge["title"] == "Keep the fridge efficient"
    assert "timer" not in fridge["text"].lower()


def test_only_one_suggestion_per_appliance_and_sorted_by_money():
    items = [
        appliance("AC", 1500, 6, "Cooling"),
        appliance("Geyser", 2000, 2, "Water Heating"),
        appliance("Fan", 75, 8, "Cooling", quantity=3),
        appliance("Old bulb", 60, 4, "Lighting"),
        appliance("Set-top box", 10, 24, "Entertainment"),
        appliance("Fridge", 120, 5, "Kitchen"),
    ]

    tips = analysis.suggest(analysis.enrich(items, SETTINGS), 7.0)

    assert len(tips) == len({tip["id"] for tip in tips})
    assert len(tips) <= analysis.MAX_SUGGESTIONS
    money = [tip["saved_money"] for tip in tips]
    assert money == sorted(money, reverse=True)


def test_saved_money_matches_units_times_rate():
    items = [appliance("AC", 1500, 4, "Cooling")]

    for tip in analysis.suggest(analysis.enrich(items, SETTINGS), 7.0):
        assert tip["saved_money"] == pytest.approx(tip["saved_units"] * 7.0, abs=0.05)


def test_empty_household_is_safe():
    overview = analysis.build_overview([], SETTINGS)

    assert overview["appliances"] == []
    assert overview["suggestions"] == []
    assert overview["alert"] is None
    assert overview["summary"]["bill_month"] == 0
    assert overview["summary"]["biggest"] is None


def test_sample_household_sits_near_the_250_unit_limit():
    from electricity import presets

    items = [parse_appliance(row) for row in presets.SAMPLE_HOUSEHOLD]

    overview = analysis.build_overview(items, SETTINGS)

    assert 200 < overview["summary"]["units_month"] < 250
    assert overview["alert"] is not None
    assert overview["bill"]["mode"] == "telescopic"
