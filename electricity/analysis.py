"""Ranking, category totals and saving suggestions.

The ranking uses NumPy to sort the appliances. Each suggestion comes from a
simple rule with a saving percentage attached; the percentages are typical
figures, not measurements, and the website says so.
"""

from __future__ import annotations

import numpy as np

from . import calc
from .models import Appliance

# How much each kind of change normally saves. These are estimates.
SAVING_FACTORS = {
    "priority": 0.15,      # trimming the biggest load
    "high_power": 0.20,    # shorter runs or a more efficient model
    "always_on": 0.10,     # cutting standby hours
    "led": 0.75,           # old bulb or tube to LED
    "bldc_fan": 0.55,      # ordinary fan to BLDC fan
    "ac_upgrade": 0.25,    # old AC to a 5-star inverter AC
    "fridge": 0.10,        # temperature, coils and door seal
    "water_heater": 0.15,  # timer, insulation, or a solar heater
    "long_runs": 0.15,     # running fewer hours
}

MAX_SUGGESTIONS = 5


def enrich(appliances: list[Appliance], settings: dict) -> list[dict]:
    """Return each appliance with units, cost, share and a rank (1 is biggest)."""
    days = calc.days_per_month(settings)
    monthly = calc.monthly_units_array(appliances, days)
    total = float(monthly.sum())
    average_rate = calc.bill(total, settings)["average_rate"]

    units_per_day = monthly / days if days else np.zeros_like(monthly)
    costs = monthly * average_rate
    shares = monthly / total if total > 0 else np.zeros_like(monthly)

    order = (
        np.argsort(-monthly, kind="stable")
        if monthly.size
        else np.array([], dtype=int)
    )

    rows: list[dict] = []
    for rank, position in enumerate(order, start=1):
        position = int(position)
        appliance = appliances[position]
        rows.append(
            {
                "id": appliance.id,
                "name": appliance.name,
                "watts": appliance.watts,
                "hours_per_day": appliance.hours_per_day,
                "quantity": appliance.quantity,
                "category": appliance.category,
                "rank": rank,
                "units_day": round(float(units_per_day[position]), 2),
                "units_month": round(float(monthly[position]), 2),
                "cost_month": round(float(costs[position]), 2),
                "share": round(float(shares[position]) * 100, 1),
            }
        )
    return rows


def category_breakdown(appliances: list[Appliance], settings: dict) -> list[dict]:
    """Units and cost per category, biggest first."""
    days = calc.days_per_month(settings)
    totals = calc.group_units(appliances, days)
    total = sum(totals.values())
    average_rate = calc.bill(total, settings)["average_rate"]

    rows = [
        {
            "category": category,
            "units_month": round(units, 2),
            "cost_month": round(units * average_rate, 2),
            "count": sum(1 for a in appliances if a.category == category),
            "share": round(units / total * 100, 1) if total else 0.0,
        }
        for category, units in totals.items()
    ]
    rows.sort(key=lambda row: row["units_month"], reverse=True)
    return rows


def _advice(row: dict) -> list[tuple[float, str, str, str]]:
    """All the advice that fits one appliance: (factor, title, text, tag)."""
    name = row["name"]
    watts = row["watts"]
    hours = row["hours_per_day"]
    category = row["category"]
    share = row["share"]
    tips: list[tuple[float, str, str, str]] = []

    if share >= 25:
        tips.append(
            (
                SAVING_FACTORS["priority"],
                "The biggest load in the house",
                f"{name} uses {share:g}% of your electricity. Cutting its hours, or "
                "replacing it with a more efficient model, saves the most per rupee spent.",
                "Priority",
            )
        )

    if category == "Cooling" and watts >= 900:
        tips.append(
            (
                SAVING_FACTORS["ac_upgrade"],
                "An inverter AC pays for itself",
                f"{name} draws about {watts:,.0f} W. A 5-star inverter unit cools the same "
                "room for roughly a quarter less, and setting it to 26°C helps too.",
                "Cooling",
            )
        )

    if category == "Cooling" and 50 <= watts <= 120 and hours >= 6:
        tips.append(
            (
                SAVING_FACTORS["bldc_fan"],
                "Switch to a BLDC fan",
                f"{name} uses {watts:g} W. A BLDC fan moves the same air with about 28 W, "
                "which is roughly half the running cost for the same comfort.",
                "Cooling",
            )
        )

    if category == "Kitchen" and 80 <= watts <= 400 and 3 <= hours <= 12:
        tips.append(
            (
                SAVING_FACTORS["fridge"],
                "Keep the fridge efficient",
                f"{name} runs for hours every day. Setting it to 4°C, cleaning the coils "
                "and checking the door seal usually saves about 10% - and it lasts longer.",
                "Kitchen",
            )
        )

    if hours >= 20:
        tips.append(
            (
                SAVING_FACTORS["always_on"],
                "On all day, all month",
                f"{name} stays on 24 hours. Switch it off at the plug when nobody is using "
                "it, or put it on a timer: standby time is real money over a month.",
                "All day",
            )
        )

    if watts >= 1200 and hours >= 2:
        tips.append(
            (
                SAVING_FACTORS["high_power"],
                "A heavy load on the bill",
                f"{watts:,.0f} W for {hours:g} h a day is a lot. Running it for one hour "
                "less each day is the cheapest saving there is.",
                "Heavy load",
            )
        )

    if category == "Lighting" and watts >= 40:
        tips.append(
            (
                SAVING_FACTORS["led"],
                "Replace these with LED",
                f"{watts:g} W fittings can be replaced by LEDs of the same brightness that "
                "use about a quarter of the power and last for years.",
                "Lighting",
            )
        )

    if category == "Water Heating":
        tips.append(
            (
                SAVING_FACTORS["water_heater"],
                "Heat less water, or heat it with the sun",
                "A timer and an insulated tank cut geyser use by about 15%. In Kerala a "
                "solar water heater can cover most of it for the rest of the year.",
                "Water heating",
            )
        )

    if hours >= 8 and watts >= 300:
        tips.append(
            (
                SAVING_FACTORS["long_runs"],
                "It runs for many hours",
                f"{name} runs {hours:g} h a day. Cutting two hours a day takes about 15% "
                "off its monthly units.",
                "Long hours",
            )
        )

    return tips


def suggest(rows: list[dict], average_rate: float, limit: int = MAX_SUGGESTIONS) -> list[dict]:
    """One best suggestion per appliance, largest saving first."""
    suggestions: list[dict] = []

    for row in rows:
        options = _advice(row)
        if not options:
            continue
        factor, title, text, tag = max(
            options, key=lambda tip: tip[0] * row["units_month"]
        )
        saved_units = row["units_month"] * factor
        suggestions.append(
            {
                "id": row["id"],
                "appliance": row["name"],
                "category": row["category"],
                "title": title,
                "text": text,
                "tag": tag,
                "saved_units": round(saved_units, 1),
                "saved_money": round(saved_units * average_rate, 2),
            }
        )

    suggestions.sort(key=lambda item: (item["saved_money"], item["saved_units"]), reverse=True)
    return suggestions[:limit]


def build_overview(appliances: list[Appliance], settings: dict) -> dict:
    """Everything the pages need, calculated once."""
    days = calc.days_per_month(settings)
    rows = enrich(appliances, settings)
    total_units = float(calc.monthly_units_array(appliances, days).sum())
    month_bill = calc.bill(total_units, settings)
    suggestions = suggest(rows, month_bill["average_rate"])
    alert = calc.next_limit_alert(total_units, settings)

    saved_money = sum(item["saved_money"] for item in suggestions)
    saved_units = sum(item["saved_units"] for item in suggestions)

    summary = {
        "appliance_count": len(appliances),
        "connected_watts": round(sum(a.watts * a.quantity for a in appliances), 0),
        "units_month": round(total_units, 1),
        "units_day": round(total_units / days, 2),
        "units_year": round(total_units * 12, 1),
        "bill_month": round(month_bill["total"], 2),
        "bill_energy": round(month_bill["energy"], 2),
        "bill_other": round(
            month_bill["fixed"]
            + month_bill["duty"]
            + month_bill["meter_rent"]
            + month_bill["fuel_surcharge"],
            2,
        ),
        "cost_day": round(month_bill["total"] / days, 2),
        "cost_year": round(month_bill["total"] * 12, 2),
        "average_rate": round(month_bill["average_rate"], 2),
        "biggest": rows[0] if rows else None,
        "saved_money": round(saved_money, 2),
        "saved_units": round(saved_units, 1),
    }

    return {
        "appliances": rows,
        "summary": summary,
        "bill": month_bill,
        "categories": category_breakdown(appliances, settings),
        "suggestions": suggestions,
        "alert": alert,
        "settings": settings,
    }
