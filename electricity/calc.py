"""Energy and bill calculations.

1 unit of electricity = 1 kilowatt-hour (kWh). Kerala bills are written in
"units", so this program uses that word too.

    units per day   = watts x hours_per_day x quantity / 1000
    units per month = units per day x days_per_month
"""

from __future__ import annotations

import numpy as np

from .models import Appliance

# KSEB LT-1A domestic tariff, single phase.
# Source: KSERC tariff order, rates in force 1 April 2025 - 31 March 2027.
#
# Up to 250 units a month the tariff is "telescopic": each slab is charged at
# its own rate, like income tax. Above 250 units the whole bill switches to a
# single rate, which is why the bill jumps at that point.
TELESCOPIC_SLABS: list[tuple[int, float]] = [
    (50, 3.35),   # first 50 units
    (100, 4.25),  # 51 to 100
    (150, 5.35),  # 101 to 150
    (200, 7.20),  # 151 to 200
    (250, 8.50),  # 201 to 250
]

# Above 250 units: one rate for every unit used.
NON_TELESCOPIC_SLABS: list[tuple[int | None, float]] = [
    (300, 6.75),
    (350, 7.60),
    (400, 7.95),
    (500, 8.25),
    (None, 9.20),  # anything above 500
]

TELESCOPIC_LIMIT = 250

# Monthly fixed charge (single phase), chosen by the consumption slab.
FIXED_CHARGES: list[tuple[int | None, float]] = [
    (50, 50),
    (100, 85),
    (150, 105),
    (200, 140),
    (250, 160),
    (300, 220),
    (350, 240),
    (400, 260),
    (500, 285),
    (None, 310),
]


def days_per_month(settings: dict) -> int:
    return int(settings.get("days_per_month", 30))


def daily_units(appliance: Appliance) -> float:
    """Units one appliance group uses in a day."""
    return appliance.watts * appliance.hours_per_day * appliance.quantity / 1000.0


def monthly_units(appliance: Appliance, days: int | None = None) -> float:
    """Units one appliance group uses in a billing month."""
    return daily_units(appliance) * (days if days is not None else 30)


def monthly_units_array(appliances: list[Appliance], days: int) -> np.ndarray:
    """Monthly units for every appliance, as a NumPy array."""
    if not appliances:
        return np.zeros(0, dtype=float)
    return np.array([monthly_units(a, days) for a in appliances], dtype=float)


def group_units(appliances: list[Appliance], days: int) -> dict[str, float]:
    """Monthly units added up per category."""
    totals: dict[str, float] = {}
    for appliance in appliances:
        totals[appliance.category] = totals.get(appliance.category, 0.0) + monthly_units(
            appliance, days
        )
    return totals


def energy_charge(units: float) -> tuple[float, list[dict]]:
    """Energy charge for ``units``, plus the slab-by-slab rows for the bill."""
    units = max(float(units), 0.0)

    if units <= TELESCOPIC_LIMIT:
        rows: list[dict] = []
        charge = 0.0
        lower = 0
        for upper, rate in TELESCOPIC_SLABS:
            used = max(0.0, min(units, upper) - lower)
            if used > 0:
                rows.append(
                    {
                        # KSEB writes the first slab as 0-50 and the rest as 51-100, etc.
                        "label": f"{lower}-{upper}" if lower == 0 else f"{lower + 1}-{upper}",
                        "units": used,
                        "rate": rate,
                        "amount": used * rate,
                    }
                )
                charge += used * rate
            lower = upper
        return charge, rows

    rate = 9.20
    for limit, slab_rate in NON_TELESCOPIC_SLABS:
        if limit is None or units <= limit:
            rate = slab_rate
            break
    return units * rate, [
        {"label": "Every unit", "units": units, "rate": rate, "amount": units * rate}
    ]


def fixed_charge(units: float) -> float:
    """Fixed charge for the slab the monthly consumption falls into."""
    for limit, amount in FIXED_CHARGES:
        if limit is None or units <= limit:
            return float(amount)
    return 310.0


def bill(units: float, settings: dict) -> dict:
    """Build the whole KSEB-style bill for ``units`` of consumption."""
    units = max(float(units), 0.0)
    energy, rows = energy_charge(units)

    if units <= 0:
        return {
            "units": 0.0,
            "mode": "telescopic",
            "slab_rows": [],
            "energy": 0.0,
            "fixed": 0.0,
            "duty": 0.0,
            "meter_rent": 0.0,
            "fuel_surcharge": 0.0,
            "total": 0.0,
            "average_rate": 0.0,
        }

    duty_percent = float(settings.get("duty_percent", 10.0))
    duty = energy * duty_percent / 100
    meter = float(settings.get("meter_rent", 6.0))
    fuel = units * float(settings.get("fuel_surcharge_per_unit", 0.10))
    fixed = fixed_charge(units)

    total = energy + fixed + duty + meter + fuel

    return {
        "units": units,
        "mode": "telescopic" if units <= TELESCOPIC_LIMIT else "non-telescopic",
        "slab_rows": rows,
        "energy": energy,
        "fixed": fixed,
        "duty": duty,
        "duty_percent": duty_percent,
        "meter_rent": meter,
        "fuel_surcharge": fuel,
        "total": total,
        "average_rate": total / units,
    }


# The consumption points where the next slab starts. Crossing one of these can
# cost far more than a single unit, because KSEB changes the rate (and the
# fixed charge) for the whole bill.
LIMITS = [250, 300, 350, 400, 500]


def next_limit_alert(units: float, settings: dict, within: float = 25.0) -> dict | None:
    """Warn when the household is about to cross into a costlier slab."""
    if units <= 0:
        return None

    for limit in LIMITS:
        if units >= limit:
            continue
        if limit - units > within:
            return None
        now = bill(units, settings)["total"]
        after = bill(limit + 1, settings)["total"]
        return {
            "limit": limit,
            "units_to_go": round(limit - units, 1),
            "extra_cost": round(after - now, 2),
            "bill_after": round(after, 2),
        }
    return None
