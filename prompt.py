"""Assemble a VintageAnima caption in the order used for training.

The caption is:

    anime screenshot, year, decade, characters, series, description,
    hires or lowres, character designer, quality

Empty slots are left out. The description is lowercased, and comma spacing
is collapsed, so a tag list and a sentence land in the same place.
"""

from __future__ import annotations

import json
import os
import re

HI_QUALITY = (
    "hq cel animation",
    "clean lineart",
)
BOTH_QUALITY = (
    "film grain",
    "dust and scratches",
    "soft focus",
    "oversharpened",
    "color banding",
    "faded colors",
)
LO_QUALITY = (
    "blurry",
    "low contrast",
    "aliasing",
    "telecine",
    "dirty scan",
    "ringing artifacts",
    "vhs",
    "rainbowing",
    "composite artifacts",
    "dot crawl",
)
QUALITY = HI_QUALITY + BOTH_QUALITY + LO_QUALITY

_SPACE = re.compile(r"\s+")


def norm(value) -> str:
    text = str(value or "").replace("_", " ")
    return _SPACE.sub(" ", text).strip().lower()


def decade_of(year) -> str:
    try:
        number = int(str(year).strip())
    except (TypeError, ValueError):
        return ""
    if number <= 0:
        return ""
    return f"{(number // 10) * 10}s"


def clean_parts(text) -> list[str]:
    parts = []
    for part in str(text or "").split(","):
        item = norm(part)
        if item:
            parts.append(item)
    return parts


def as_bool(value, default=False) -> bool:
    if isinstance(value, bool):
        return value
    if value is None:
        return default
    if isinstance(value, str):
        return value.strip().lower() in {"1", "true", "yes", "on"}
    return bool(value)


def load_catalog(path=None) -> dict:
    if path is None:
        path = os.path.join(os.path.dirname(os.path.realpath(__file__)), "catalog.json")
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def _by_label(rows) -> dict:
    return {row["label"]: row for row in rows}


class Catalog:
    def __init__(self, data: dict):
        self.series = _by_label(data["series"])
        self.characters = _by_label(data["characters"])
        self.designers = _by_label(data["designers"])

    def series_row(self, label: str):
        if not label or label == "none":
            return None
        return self.series.get(label)

    def character_prompt(self, label: str) -> str:
        if not label or label == "none":
            return ""
        row = self.characters.get(label)
        if not row:
            return ""
        return norm(row.get("prompt"))

    def designer_prompt(self, label: str, series_row) -> str:
        if not label or label == "none":
            return ""
        if label == "from series":
            if not series_row:
                return ""
            return norm(series_row.get("designer"))
        row = self.designers.get(label)
        if not row:
            return ""
        return norm(row.get("prompt"))

    def year_value(self, choice: str, series_row) -> str:
        if not choice or choice == "omit":
            return ""
        if choice == "from series":
            if not series_row or series_row.get("year") in (None, ""):
                return ""
            return str(int(series_row["year"]))
        text = str(choice).strip()
        return text if text.isdigit() else ""

    def scan_value(self, choice: str, series_row) -> str:
        if not choice or choice == "omit":
            return ""
        if choice == "from series":
            if not series_row:
                return ""
            return "hires" if series_row.get("hires") else "lowres"
        if choice in {"hires", "lowres"}:
            return choice
        return ""


def _quality_tags(quality) -> list[str]:
    raw = quality or []
    if isinstance(raw, str):
        raw = [raw]
    chosen = {norm(tag) for tag in raw}
    return [tag for tag in QUALITY if tag in chosen]


def assemble(
    catalog: Catalog,
    *,
    prefix=True,
    series="none",
    year="from series",
    include_decade=True,
    characters=(),
    artist="from series",
    body="",
    scan="from series",
    quality=(),
    default_negative=True,
    extra_negative="",
) -> tuple[str, str]:
    series_row = catalog.series_row(series)
    slots = []

    def add(text):
        value = str(text or "").strip()
        if value:
            slots.append(value)

    if as_bool(prefix, default=True):
        add("anime screenshot")

    resolved_year = catalog.year_value(year, series_row)
    add(resolved_year)
    if as_bool(include_decade, default=True) and resolved_year:
        add(decade_of(resolved_year))

    seen_characters = set()
    for label in characters or ():
        token = catalog.character_prompt(label)
        if token and token not in seen_characters:
            seen_characters.add(token)
            add(token)

    if series_row:
        add(norm(series_row.get("prompt")))

    for part in clean_parts(body):
        add(part)

    resolved_scan = catalog.scan_value(scan, series_row)
    add(resolved_scan)
    add(catalog.designer_prompt(artist, series_row))

    selected = _quality_tags(quality)
    for tag in selected:
        add(tag)

    positive = ", ".join(slots)

    negative_parts = []
    if as_bool(default_negative, default=True):
        if resolved_scan == "hires":
            opposite = LO_QUALITY
        elif resolved_scan == "lowres":
            opposite = HI_QUALITY
        else:
            opposite = ()
        selected_set = set(selected)
        negative_parts.extend(tag for tag in opposite if tag not in selected_set)

    seen_negative = set(negative_parts)
    for part in clean_parts(extra_negative):
        if part not in seen_negative:
            seen_negative.add(part)
            negative_parts.append(part)

    return positive, ", ".join(negative_parts)
