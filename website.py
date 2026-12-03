"""The WattWise website.

Start it with:

    python website.py

Then open the address it prints (http://127.0.0.1:5000) in your browser.
"""

from __future__ import annotations

import os

from flask import Flask, abort, flash, redirect, render_template, request, url_for

from electricity import analysis, calc, models, storage
from electricity import presets as appliance_presets

app = Flask(__name__)
# Needed for the "message sent to the next page" feature (flash messages).
# This is a local project, so a fixed development key is enough.
app.secret_key = os.environ.get("SECRET_KEY", "wattwise-local-development-key")

store = storage.Store(os.environ.get("ELECTRICITY_STATE_FILE") or None)

CATEGORY_COLORS = {
    "Kitchen": "#f9a825",
    "Cooling": "#38bdf8",
    "Water Heating": "#fb7185",
    "Laundry": "#a78bfa",
    "Lighting": "#facc15",
    "Entertainment": "#34d399",
    "Other": "#94a3b8",
}


# --------------------------------------------------------------------------
# Small helpers used inside the HTML templates
# --------------------------------------------------------------------------
@app.template_filter("money")
def money(value) -> str:
    """1234.5 -> ₹1,234.50"""
    try:
        return f"₹{float(value):,.2f}"
    except (TypeError, ValueError):
        return "₹0.00"


@app.template_filter("units")
def units_filter(value) -> str:
    """1234.56 -> 1,234.6 (one decimal place is enough for units)."""
    try:
        return f"{float(value):,.1f}"
    except (TypeError, ValueError):
        return "0.0"


@app.template_filter("percent")
def percent_filter(value) -> str:
    try:
        return f"{float(value):g}%"
    except (TypeError, ValueError):
        return "0%"


@app.template_global()
def category_color(name: str) -> str:
    return CATEGORY_COLORS.get(name, CATEGORY_COLORS["Other"])


def current_overview() -> dict:
    """Load the saved data and calculate everything the pages show."""
    state = store.load()
    appliances = [models.parse_appliance(item) for item in state["appliances"]]
    return analysis.build_overview(appliances, state["settings"])


def ordered_presets() -> list[dict]:
    """Common appliances first, then the rest, keeping the list order."""
    return sorted(appliance_presets.PRESETS, key=lambda preset: not preset.get("common"))


def search_presets(query: str) -> list[dict]:
    """Every preset whose name, category, note or keywords contains ``query``."""
    needle = (query or "").strip().lower()
    presets = ordered_presets()
    if not needle:
        return presets

    found = []
    for preset in presets:
        haystack = " ".join(
            str(preset.get(field, "")) for field in ("name", "category", "note", "keywords")
        ).lower()
        if needle in haystack:
            found.append(preset)
    return found


def preset_context(query: str = "") -> dict:
    """What the appliance picker needs: results split into common and the rest."""
    results = search_presets(query)
    return {
        "query": query,
        "common": [p for p in results if p.get("common")],
        "others": [p for p in results if not p.get("common")],
        "result_count": len(results),
        "preset_count": len(appliance_presets.PRESETS),
    }


def tariff_rows():
    """The KSEB rate table, taken from the numbers used in calc.py."""
    telescopic = []
    lower = 0
    for upper, rate in calc.TELESCOPIC_SLABS:
        label = f"{lower}-{upper}" if lower == 0 else f"{lower + 1}-{upper}"
        telescopic.append(
            {"label": label, "rate": rate, "fixed": calc.fixed_charge(upper)}
        )
        lower = upper

    flat = []
    lower = calc.TELESCOPIC_LIMIT
    for upper, rate in calc.NON_TELESCOPIC_SLABS:
        label = f"{lower + 1}-{upper}" if upper else f"{lower + 1} and above"
        flat.append(
            {
                "label": label,
                "rate": rate,
                "fixed": calc.fixed_charge(upper or 599),
            }
        )
        lower = upper or calc.TELESCOPIC_LIMIT
    return telescopic, flat


# --------------------------------------------------------------------------
# Pages
# --------------------------------------------------------------------------
@app.get("/")
def dashboard():
    return render_template("index.html", overview=current_overview())


@app.get("/appliances")
def appliances():
    return render_template("appliances.html", overview=current_overview())


@app.route("/appliances/new", methods=["GET", "POST"])
def new_appliance():
    if request.method == "POST":
        try:
            store.add_appliance(request.form.to_dict())
        except models.ValidationError as error:
            flash(str(error), "error")
            return (
                render_template(
                    "appliance_form.html",
                    mode="add",
                    appliance=request.form,
                    picked="",
                    **preset_context(),
                ),
                400,
            )
        flash("Appliance added.", "ok")
        return redirect(url_for("appliances"))

    # Search (?q=fan) and the appliance chosen from the list (?pick=Ceiling fan).
    query = request.args.get("q", "").strip()
    picked_name = request.args.get("pick", "").strip()
    picked = next(
        (p for p in appliance_presets.PRESETS if p["name"] == picked_name), None
    )

    return render_template(
        "appliance_form.html",
        mode="add",
        appliance=picked,
        picked=picked_name,
        **preset_context(query),
    )


@app.route("/appliances/<appliance_id>/edit", methods=["GET", "POST"])
def edit_appliance(appliance_id: str):
    state = store.load()
    saved = next((a for a in state["appliances"] if a["id"] == appliance_id), None)
    if saved is None:
        abort(404)

    if request.method == "POST":
        try:
            store.update_appliance(appliance_id, request.form.to_dict())
        except models.ValidationError as error:
            flash(str(error), "error")
            return (
                render_template(
                    "appliance_form.html",
                    mode="edit",
                    appliance=dict(request.form, id=appliance_id),
                ),
                400,
            )
        flash("Appliance updated.", "ok")
        return redirect(url_for("appliances"))

    return render_template("appliance_form.html", mode="edit", appliance=saved)


@app.post("/appliances/<appliance_id>/delete")
def delete_appliance(appliance_id: str):
    try:
        store.delete_appliance(appliance_id)
    except KeyError:
        abort(404)
    flash("Appliance deleted.", "ok")
    return redirect(url_for("appliances"))


@app.post("/appliances/sample")
def load_sample():
    store.replace_appliances(appliance_presets.SAMPLE_HOUSEHOLD)
    flash("Loaded a sample Kerala household with 12 appliances.", "ok")
    return redirect(url_for("appliances"))


@app.post("/appliances/clear")
def clear_appliances():
    store.replace_appliances([])
    flash("All appliances removed.", "ok")
    return redirect(url_for("appliances"))


@app.get("/report")
def report():
    telescopic, flat = tariff_rows()
    return render_template(
        "report.html", overview=current_overview(), telescopic=telescopic, flat=flat
    )


@app.route("/tariff", methods=["GET", "POST"])
def tariff():
    state = store.load()

    if request.method == "POST":
        try:
            store.save_settings(
                models.parse_settings(request.form.to_dict(), state["settings"])
            )
        except models.ValidationError as error:
            flash(str(error), "error")
            telescopic, flat = tariff_rows()
            return (
                render_template(
                    "tariff.html",
                    settings=request.form,
                    telescopic=telescopic,
                    flat=flat,
                ),
                400,
            )
        flash("Tariff settings saved.", "ok")
        return redirect(url_for("tariff"))

    telescopic, flat = tariff_rows()
    return render_template(
        "tariff.html",
        settings=state["settings"],
        telescopic=telescopic,
        flat=flat,
    )


@app.errorhandler(404)
def page_not_found(error):
    return render_template("404.html"), 404


def _port() -> int:
    """Use PORT when it is a real port number, otherwise 5000."""
    raw = os.environ.get("PORT", "").strip()
    if raw.isdigit() and int(raw) > 0:
        return int(raw)
    return 5000


if __name__ == "__main__":
    port = _port()
    print()
    print("  WattWise is running.")
    print(f"  Open http://127.0.0.1:{port} in your browser.")
    print("  Press Ctrl+C to stop.")
    print()
    app.run(host="127.0.0.1", port=port, debug=os.environ.get("FLASK_DEBUG") == "1")
