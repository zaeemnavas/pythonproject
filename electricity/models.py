"""Appliance records, categories and input checking.

Every value typed into the website goes through ``parse_appliance`` or
``parse_settings`` before it is saved, so the rest of the program can trust it.
"""

from __future__ import annotations

from dataclasses import dataclass
import math
import uuid
from typing import Any, Mapping

# Household categories used across the website.
CATEGORIES: tuple[str, ...] = (
    "Kitchen",
    "Cooling",
    "Water Heating",
    "Laundry",
    "Lighting",
    "Entertainment",
    "Other",
)

MAX_WATTS = 20_000.0
MAX_HOURS = 24.0
MAX_QUANTITY = 99
MAX_NAME_LENGTH = 60

# Defaults for a Kerala (KSEB) domestic single-phase connection.
DEFAULT_SETTINGS: dict[str, Any] = {
    "days_per_month": 30,
    "fuel_surcharge_per_unit": 0.10,  # KSEB fuel surcharge, varies month to month
    "duty_percent": 10.0,             # electricity duty on the energy charge
    "meter_rent": 6.0,                # single-phase meter rent
}


class ValidationError(ValueError):
    """Raised when the entered data cannot be accepted."""


@dataclass(frozen=True)
class Appliance:
    """One appliance, stored exactly as it is written to the JSON file."""

    id: str
    name: str
    watts: float
    hours_per_day: float
    quantity: int = 1
    category: str = "Other"

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "watts": self.watts,
            "hours_per_day": self.hours_per_day,
            "quantity": self.quantity,
            "category": self.category,
        }


def _number(
    value: Any,
    label: str,
    *,
    low: float | None = None,
    high: float | None = None,
    low_exclusive: bool = False,
) -> float:
    """Turn ``value`` into a finite number and check its limits."""
    if isinstance(value, bool):
        raise ValidationError(f"{label} must be a number.")
    try:
        number = float(value)
    except (TypeError, ValueError):
        raise ValidationError(f"{label} must be a number.") from None
    if not math.isfinite(number):
        raise ValidationError(f"{label} must be a number.")
    if low is not None:
        if low_exclusive and number <= low:
            raise ValidationError(f"{label} must be more than {low:g}.")
        if not low_exclusive and number < low:
            raise ValidationError(f"{label} cannot be less than {low:g}.")
    if high is not None and number > high:
        raise ValidationError(f"{label} cannot be more than {high:g}.")
    return number


def _whole(value: Any, label: str, *, low: int, high: int) -> int:
    """Turn ``value`` into a whole number between ``low`` and ``high``."""
    if isinstance(value, bool):
        raise ValidationError(f"{label} must be a whole number.")
    try:
        number = float(value)
    except (TypeError, ValueError):
        raise ValidationError(f"{label} must be a whole number.") from None
    if not math.isfinite(number) or number != int(number):
        raise ValidationError(f"{label} must be a whole number.")
    whole = int(number)
    if whole < low or whole > high:
        raise ValidationError(f"{label} must be between {low} and {high}.")
    return whole


def parse_appliance(
    payload: Mapping[str, Any], *, appliance_id: str | None = None
) -> Appliance:
    """Check the form values and return a clean Appliance."""
    if not isinstance(payload, Mapping):
        raise ValidationError("Appliance data must be an object.")

    name = str(payload.get("name") or "").strip()
    if not name:
        raise ValidationError("Give the appliance a name.")
    if len(name) > MAX_NAME_LENGTH:
        raise ValidationError(
            f"The name cannot be longer than {MAX_NAME_LENGTH} characters."
        )

    watts = _number(
        payload.get("watts"),
        "Power rating (W)",
        low=0,
        high=MAX_WATTS,
        low_exclusive=True,
    )
    hours = _number(
        payload.get("hours_per_day"), "Hours used per day", low=0, high=MAX_HOURS
    )
    quantity = _whole(payload.get("quantity", 1), "Quantity", low=1, high=MAX_QUANTITY)

    category = str(payload.get("category") or "Other").strip().title()
    if category not in CATEGORIES:
        raise ValidationError("Choose a category from: " + ", ".join(CATEGORIES) + ".")

    identifier = str(appliance_id or payload.get("id") or "").strip()
    if not identifier:
        identifier = uuid.uuid4().hex[:12]

    return Appliance(
        id=identifier,
        name=name,
        watts=round(watts, 1),
        hours_per_day=round(hours, 2),
        quantity=quantity,
        category=category,
    )


def parse_settings(
    payload: Mapping[str, Any], current: Mapping[str, Any] | None = None
) -> dict[str, Any]:
    """Merge the submitted settings with the current ones and check them."""
    if not isinstance(payload, Mapping):
        raise ValidationError("Settings must be an object.")

    merged: dict[str, Any] = dict(DEFAULT_SETTINGS)
    if isinstance(current, Mapping):
        merged.update({k: v for k, v in current.items() if k in DEFAULT_SETTINGS})
    merged.update({k: v for k, v in payload.items() if k in DEFAULT_SETTINGS})

    return {
        "days_per_month": _whole(
            merged.get("days_per_month"), "Billing days", low=1, high=31
        ),
        "fuel_surcharge_per_unit": round(
            _number(
                merged.get("fuel_surcharge_per_unit"),
                "Fuel surcharge per unit",
                low=0,
                high=5,
            ),
            4,
        ),
        "duty_percent": round(
            _number(merged.get("duty_percent"), "Electricity duty", low=0, high=30), 2
        ),
        "meter_rent": round(
            _number(merged.get("meter_rent"), "Meter rent", low=0, high=500), 2
        ),
    }
