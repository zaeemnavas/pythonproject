# WattWise — Kerala Household Electricity Website

A website that works out what each appliance in a Kerala home costs to run, builds the
KSEB bill line by line, ranks the appliances, and suggests where the family can save.

Built for the *Electricity Consumption Analyzer* project brief, with the tariff of a real
Kerala household instead of invented numbers.

## What the website does

- **Add appliances** with their wattage and hours used per day. 28 typical Kerala appliances
  (fridge, 1.5-ton split AC, ceiling fan, geyser, induction cooktop, set-top box…) are ready
  to pick from, so nothing has to be looked up.
- **Search the appliance list** — type `fan`, `fridge`, `AC`, `geyser`, `TV` and it filters as
  you type. Common appliances are listed first with a badge, and clicking one fills its
  wattage, hours and category into the form so you only adjust what is different.
- **Calculates daily and monthly units** for each appliance and for the whole house.
- **Builds the KSEB bill**: telescopic slab charges up to 250 units, the flat rate above it,
  the slab-based fixed charge, 10% electricity duty, fuel surcharge and meter rent.
- **Ranks appliances** by consumption and shows each one's share of the bill.
- **Suggests savings** — one rule-based tip per appliance, in rupees per month.
- **Warns before the 250-unit jump**, the point where a Kerala bill suddenly costs ₹300–400 more.
- **Saves everything** in `data/state.json`, so the data is still there next time.

## Run the website

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
source .venv/bin/activate       # macOS / Linux

pip install -r requirements.txt
python website.py
```

Then open **http://127.0.0.1:5000** in a browser. Press Ctrl+C in the terminal to stop it.

On the Appliances page use **Load sample** to fill the site with a realistic two-bedroom
Kerala home (about 242 units a month, just under the 250-unit limit).

## The KSEB tariff used

Rates from the KSERC tariff order in force from **1 April 2025 to 31 March 2027**
(LT-1A domestic, single phase).

| Monthly units | Energy charge | Fixed charge |
|---|---|---|
| 0 – 50 | ₹3.35 / unit | ₹50 |
| 51 – 100 | ₹4.25 / unit | ₹85 |
| 101 – 150 | ₹5.35 / unit | ₹105 |
| 151 – 200 | ₹7.20 / unit | ₹140 |
| 201 – 250 | ₹8.50 / unit | ₹160 |
| 251 – 300 | ₹6.75 / unit on **all** units | ₹220 |
| 301 – 350 | ₹7.60 / unit on all units | ₹240 |
| 351 – 400 | ₹7.95 / unit on all units | ₹260 |
| 401 – 500 | ₹8.25 / unit on all units | ₹285 |
| Above 500 | ₹9.20 / unit on all units | ₹310 |

Up to 250 units each slab is charged only on the units inside it (a *telescopic* tariff).
Above 250 units every unit is charged at one rate, which is why the bill jumps.

On top of the energy charge: **electricity duty 10%**, **fuel surcharge** (about ₹0.10 a unit,
it changes every month) and **meter rent ₹6**. All three can be edited on the Tariff page to
match your own bill.

## The formulas

```
units per day   = watts × hours_per_day × quantity ÷ 1000
units per month = units per day × days_per_month
energy charge   = sum of each slab's units × its rate        (up to 250 units)
                = all units × one rate                        (above 250 units)
duty            = energy charge × duty percent ÷ 100
total           = energy charge + fixed charge + duty + fuel surcharge + meter rent
average rate    = total ÷ units          (used to price each appliance)
```

Hours mean the time an appliance actually draws power. A fridge is plugged in all day, but its
compressor runs for about five hours — so the preset uses five, not twenty-four. This is the
single biggest reason a beginner's estimate comes out five times too high.

Saving percentages in the suggestions (15% here, 25% there) are typical figures, not
measurements. The website labels them as estimates.

## Pages

| Page | Address | Shows |
|---|---|---|
| Dashboard | `/` | Units, bill, biggest consumer, ranking, categories, 250-unit warning |
| Appliances | `/appliances` | Every appliance with edit and delete |
| Add / edit | `/appliances/new`, `/appliances/<id>/edit` | The appliance form |
| Bill report | `/report` | Slab-by-slab bill, cost per appliance, all suggestions, print button |
| Tariff | `/tariff` | Duty, fuel surcharge, meter rent, billing days, the rate tables |

## Project structure

```
website.py                  All the pages (Flask routes) - start here
electricity/
  models.py                 Appliance record, categories, input validation
  calc.py                   Units, KSEB slabs, fixed charge, duty, the 250-unit alert
  analysis.py               Ranking, category totals, saving suggestions
  storage.py                Reading and writing data/state.json
  presets.py                Kerala appliances and the sample household
templates/                  One HTML file per page, plus a shared base.html
static/css/styles.css       The styling, including a print layout for the report
static/js/site.js           Two small behaviours: preset autofill, delete confirmation
tests/                      106 tests with pytest
```

Roughly 60% of the code is Python; the rest is the HTML templates, CSS and a little JavaScript.

## Tests

```bash
pytest
```

The tests cover the unit formulas, every slab boundary including the 250-unit jump, the fixed
charge bands, duty and surcharge settings, ranking and bill allocation, each saving rule, the
JSON storage, and every page of the website (including adding, editing and deleting an
appliance).

## Three-person split

| Person | Files | Work |
|---|---|---|
| 1 | `electricity/models.py`, `electricity/storage.py`, `electricity/presets.py`, `tests/test_models.py`, `tests/test_storage.py` | Input, validation, data file, appliance list |
| 2 | `electricity/calc.py`, `tests/test_calc.py` | Units, KSEB slabs, bill, the 250-unit alert |
| 3 | `electricity/analysis.py`, `website.py`, `templates/`, `static/`, `tests/test_analysis.py`, `tests/test_website.py` | Ranking, suggestions, every page |

## Limits

- Wattage is the rating on the label. Real use varies with age, load and temperature; a plug-in
  energy meter gives better numbers.
- Hours are monthly averages, not a schedule.
- The tariff is single phase. A three-phase connection pays a higher fixed charge (₹130–₹310
  instead of ₹50–₹310).
- Solar panels, time-of-use tariffs and the BPL (₹1.50) rate are not modelled.
