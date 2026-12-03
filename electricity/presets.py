"""Typical Kerala household appliances.

Each preset has:
    name          what it is called
    watts         power rating
    hours_per_day hours it actually draws full power
    category      one of models.CATEGORIES
    note          a short hint shown under the name
    keywords      extra words people might search for ("fridge", "ac", "tv")
    common        True for the appliances nearly every Kerala home has, so the
                  picker can show them first

The "hours" values are the time the appliance draws power in a day, not the time
it is plugged in. That matters for a fridge: its compressor runs for about five
hours a day even though it is on for twenty-four.
"""

from __future__ import annotations

from typing import Any

PRESETS: list[dict[str, Any]] = [
    # ---------- common appliances (shown first) ----------
    {"name": "Refrigerator (180 L)", "watts": 120, "hours_per_day": 5, "category": "Kitchen",
     "note": "Compressor runs about 5 h a day", "keywords": "fridge freezer refrigerator", "common": True},
    {"name": "Split AC (1.5 ton)", "watts": 1500, "hours_per_day": 4, "category": "Cooling",
     "note": "Living room", "keywords": "ac air conditioner cooling", "common": True},
    {"name": "Ceiling fan", "watts": 75, "hours_per_day": 8, "category": "Cooling",
     "note": "Ordinary fan, per fan", "keywords": "fan", "common": True},
    {"name": "Water heater / geyser", "watts": 2000, "hours_per_day": 0.5, "category": "Water Heating",
     "note": "About 30 minutes a day", "keywords": "geyser water heater boiler", "common": True},
    {"name": "Washing machine", "watts": 500, "hours_per_day": 0.5, "category": "Laundry",
     "note": "One load every two days", "keywords": "washer laundry washing", "common": True},
    {"name": "LED bulb (9 W)", "watts": 9, "hours_per_day": 5, "category": "Lighting",
     "note": "Per bulb", "keywords": "bulb light lamp", "common": True},
    {"name": "LED tube light (20 W)", "watts": 20, "hours_per_day": 6, "category": "Lighting",
     "note": "Per tube", "keywords": "tube light batten", "common": True},
    {"name": "LED TV (32-43 inch)", "watts": 80, "hours_per_day": 4, "category": "Entertainment",
     "note": "Evening viewing", "keywords": "tv television", "common": True},
    {"name": "Set-top box", "watts": 10, "hours_per_day": 24, "category": "Entertainment",
     "note": "Stays on all day", "keywords": "set top box cable dth", "common": True},
    {"name": "Wi-Fi router", "watts": 12, "hours_per_day": 24, "category": "Entertainment",
     "note": "Always on", "keywords": "router internet wifi", "common": True},
    {"name": "Mixer grinder", "watts": 750, "hours_per_day": 0.2, "category": "Kitchen",
     "note": "About 12 minutes a day", "keywords": "mixer grinder blender", "common": True},
    {"name": "Induction cooktop", "watts": 2000, "hours_per_day": 0.5, "category": "Kitchen",
     "note": "Two meals a day", "keywords": "induction stove cooktop", "common": True},

    # ---------- the rest ----------
    {"name": "Refrigerator (250 L)", "watts": 180, "hours_per_day": 6, "category": "Kitchen",
     "note": "Double door, about 6 h of compressor", "keywords": "fridge freezer refrigerator"},
    {"name": "Electric rice cooker", "watts": 700, "hours_per_day": 0.5, "category": "Kitchen",
     "note": "One pot of rice", "keywords": "rice cooker"},
    {"name": "Microwave oven", "watts": 1200, "hours_per_day": 0.2, "category": "Kitchen",
     "note": "Reheating only", "keywords": "microwave oven"},
    {"name": "Electric kettle", "watts": 1500, "hours_per_day": 0.2, "category": "Kitchen",
     "note": "Three or four boils", "keywords": "kettle"},

    {"name": "Split AC (1 ton)", "watts": 1000, "hours_per_day": 4, "category": "Cooling",
     "note": "Bedroom, night use", "keywords": "ac air conditioner cooling"},
    {"name": "BLDC ceiling fan", "watts": 28, "hours_per_day": 8, "category": "Cooling",
     "note": "Energy-saving fan", "keywords": "fan bldc"},
    {"name": "Table fan", "watts": 45, "hours_per_day": 6, "category": "Cooling",
     "note": "Per fan", "keywords": "fan table"},
    {"name": "Air cooler", "watts": 180, "hours_per_day": 6, "category": "Cooling",
     "note": "Summer months", "keywords": "cooler air cooler"},

    {"name": "Instant water heater", "watts": 3000, "hours_per_day": 0.2, "category": "Water Heating",
     "note": "Bathroom tap heater", "keywords": "geyser water heater instant"},

    {"name": "Iron box", "watts": 1000, "hours_per_day": 0.2, "category": "Laundry",
     "note": "Weekly ironing, averaged", "keywords": "iron press"},

    {"name": "Old tube light (40 W)", "watts": 40, "hours_per_day": 6, "category": "Lighting",
     "note": "Replace with LED", "keywords": "tube light fluorescent"},
    {"name": "Incandescent bulb (60 W)", "watts": 60, "hours_per_day": 4, "category": "Lighting",
     "note": "Per bulb, worth replacing", "keywords": "bulb lamp filament"},

    {"name": "Laptop", "watts": 65, "hours_per_day": 6, "category": "Entertainment",
     "note": "Charging plus use", "keywords": "laptop computer"},
    {"name": "Desktop computer", "watts": 200, "hours_per_day": 5, "category": "Entertainment",
     "note": "Work or study", "keywords": "desktop computer pc"},

    {"name": "Water pump (1 HP)", "watts": 750, "hours_per_day": 0.5, "category": "Other",
     "note": "Tank filling", "keywords": "pump motor water"},
    {"name": "Vacuum cleaner", "watts": 1200, "hours_per_day": 0.2, "category": "Other",
     "note": "Weekly cleaning, averaged", "keywords": "vacuum cleaner"},
]

# A realistic two-bedroom Kerala home using about 242 units a month: just below
# the 250-unit limit, which is exactly where many households try to stay.
SAMPLE_HOUSEHOLD: list[dict[str, Any]] = [
    {"name": "Split AC (1.5 ton)", "watts": 1500, "hours_per_day": 2, "quantity": 1, "category": "Cooling"},
    {"name": "Refrigerator (180 L)", "watts": 120, "hours_per_day": 5, "quantity": 1, "category": "Kitchen"},
    {"name": "Ceiling fan", "watts": 75, "hours_per_day": 8, "quantity": 3, "category": "Cooling"},
    {"name": "LED bulb (9 W)", "watts": 9, "hours_per_day": 5, "quantity": 6, "category": "Lighting"},
    {"name": "LED tube light (20 W)", "watts": 20, "hours_per_day": 6, "quantity": 2, "category": "Lighting"},
    {"name": "LED TV (32-43 inch)", "watts": 80, "hours_per_day": 4, "quantity": 1, "category": "Entertainment"},
    {"name": "Set-top box", "watts": 10, "hours_per_day": 24, "quantity": 1, "category": "Entertainment"},
    {"name": "Wi-Fi router", "watts": 12, "hours_per_day": 24, "quantity": 1, "category": "Entertainment"},
    {"name": "Mixer grinder", "watts": 750, "hours_per_day": 0.2, "quantity": 1, "category": "Kitchen"},
    {"name": "Induction cooktop", "watts": 2000, "hours_per_day": 0.3, "quantity": 1, "category": "Kitchen"},
    {"name": "Washing machine", "watts": 500, "hours_per_day": 0.5, "quantity": 1, "category": "Laundry"},
    {"name": "Water pump (1 HP)", "watts": 750, "hours_per_day": 0.4, "quantity": 1, "category": "Other"},
]
