"""Saving appliances and settings in one JSON file.

The file is written to a temporary name first and then renamed, so a crash in
the middle of saving cannot leave a half-written file behind.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Iterable

from . import models

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_STATE_PATH = PROJECT_ROOT / "data" / "state.json"


class Store:
    """Reads and writes the appliances plus the tariff settings."""

    def __init__(self, path: str | Path | None = None) -> None:
        self.path = Path(path) if path else DEFAULT_STATE_PATH

    def load(self) -> dict[str, Any]:
        state: dict[str, Any] = {
            "appliances": [],
            "settings": dict(models.DEFAULT_SETTINGS),
        }
        if not self.path.exists():
            return state

        try:
            with self.path.open("r", encoding="utf-8") as handle:
                data = json.load(handle)
        except (json.JSONDecodeError, OSError, UnicodeDecodeError):
            return state

        if not isinstance(data, dict):
            return state

        for item in data.get("appliances") or []:
            if not isinstance(item, dict):
                continue
            try:
                state["appliances"].append(models.parse_appliance(item).to_dict())
            except models.ValidationError:
                continue  # ignore an old or broken record instead of crashing

        stored_settings = data.get("settings")
        if isinstance(stored_settings, dict):
            try:
                state["settings"] = models.parse_settings({}, stored_settings)
            except models.ValidationError:
                pass
        return state

    def save(self, state: dict[str, Any]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.path.with_suffix(".tmp")
        with temporary.open("w", encoding="utf-8") as handle:
            json.dump(state, handle, indent=2)
        os.replace(temporary, self.path)

    # -- things the website does ------------------------------------------
    def add_appliance(self, form: dict[str, Any]) -> dict[str, Any]:
        values = {k: v for k, v in (form or {}).items() if k != "id"}
        appliance = models.parse_appliance(values)
        state = self.load()
        state["appliances"].append(appliance.to_dict())
        self.save(state)
        return appliance.to_dict()

    def update_appliance(self, appliance_id: str, form: dict[str, Any]) -> dict[str, Any]:
        state = self.load()
        for index, item in enumerate(state["appliances"]):
            if item.get("id") == appliance_id:
                updated = models.parse_appliance(form or {}, appliance_id=appliance_id)
                state["appliances"][index] = updated.to_dict()
                self.save(state)
                return updated.to_dict()
        raise KeyError(appliance_id)

    def delete_appliance(self, appliance_id: str) -> None:
        state = self.load()
        remaining = [a for a in state["appliances"] if a.get("id") != appliance_id]
        if len(remaining) == len(state["appliances"]):
            raise KeyError(appliance_id)
        state["appliances"] = remaining
        self.save(state)

    def replace_appliances(self, rows: Iterable[dict[str, Any]]) -> None:
        cleaned = []
        for row in rows:
            values = {k: v for k, v in (row or {}).items() if k != "id"}
            cleaned.append(models.parse_appliance(values).to_dict())
        state = self.load()
        state["appliances"] = cleaned
        self.save(state)

    def save_settings(self, settings: dict[str, Any]) -> dict[str, Any]:
        cleaned = models.parse_settings({}, settings)
        state = self.load()
        state["settings"] = cleaned
        self.save(state)
        return cleaned
