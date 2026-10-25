"""VintageAnima prompt constructor node."""

from __future__ import annotations

import importlib.util
import os

from typing_extensions import override

from comfy_api.latest import ComfyExtension, io


def _load_prompt():
    path = os.path.join(os.path.dirname(os.path.realpath(__file__)), "prompt.py")
    spec = importlib.util.spec_from_file_location("vintageanima_prompt", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


prompt = _load_prompt()
CATALOG_DATA = prompt.load_catalog()
CATALOG = prompt.Catalog(CATALOG_DATA)

SERIES_OPTIONS = ["none", *[row["label"] for row in CATALOG_DATA["series"]]]
CHARACTER_OPTIONS = ["none", *[row["label"] for row in CATALOG_DATA["characters"]]]
ARTIST_OPTIONS = ["from series", "none", *[row["label"] for row in CATALOG_DATA["designers"]]]
YEAR_OPTIONS = ["from series", "omit", *sorted({str(int(row["year"])) for row in CATALOG_DATA["series"] if row.get("year")})]
SCAN_OPTIONS = ["from series", "hires", "lowres", "omit"]


class VintageAnimaPrompt(io.ComfyNode):
    @classmethod
    def define_schema(cls) -> io.Schema:
        return io.Schema(
            node_id="VintageAnimaPrompt",
            display_name="VintageAnima Prompt",
            category="VintageAnima",
            description=(
                "Build a VintageAnima caption. Series, year, cast, and character designer "
                "come first. The description sits in the middle. Scan size, the designer credit, "
                "and quality tags follow. The negative can take the quality tags from the other scan."
            ),
            search_aliases=["vintage anima", "anime screenshot", "retro prompt"],
            inputs=[
                io.Boolean.Input(
                    "prefix",
                    display_name="Prefix",
                    default=True,
                    tooltip="Training captions start with anime screenshot.",
                ),
                io.Combo.Input(
                    "series",
                    options=SERIES_OPTIONS,
                    display_name="Series",
                    default="none",
                    tooltip="The series token is written after the character names. From series copies this title's year, scan, and character designer.",
                ),
                io.Combo.Input(
                    "year",
                    options=YEAR_OPTIONS,
                    display_name="Year",
                    default="from series",
                    tooltip="From series uses the year on the selected title. Omit leaves the year and the decade out.",
                ),
                io.Boolean.Input(
                    "include_decade",
                    display_name="Decade",
                    default=True,
                    tooltip="Writes the decade after the year. A missing year leaves the decade out too.",
                ),
                io.Boolean.Input(
                    "limit_to_series",
                    display_name="Limit characters to this series",
                    default=True,
                    tooltip="Filters the character menus to the selected series. The caption still uses whichever names are selected.",
                ),
                io.Combo.Input(
                    "character",
                    options=CHARACTER_OPTIONS,
                    display_name="Character",
                    default="none",
                    tooltip="Character names are written before the series.",
                ),
                io.Combo.Input(
                    "character_2",
                    options=CHARACTER_OPTIONS,
                    display_name="Character 2",
                    default="none",
                ),
                io.Combo.Input(
                    "character_3",
                    options=CHARACTER_OPTIONS,
                    display_name="Character 3",
                    default="none",
                ),
                io.Combo.Input(
                    "artist",
                    options=ARTIST_OPTIONS,
                    display_name="Character designer",
                    default="from series",
                    tooltip="From series uses the designer credited on the selected title. None leaves the designer out.",
                ),
                io.String.Input(
                    "body",
                    display_name="Description",
                    default="",
                    multiline=True,
                    dynamic_prompts=False,
                    placeholder="Tags or a sentence for the middle of the caption",
                    tooltip="Written between the series and the scan. Lowercased, with comma spacing cleaned up.",
                ),
                io.Combo.Input(
                    "scan",
                    options=SCAN_OPTIONS,
                    display_name="Scan",
                    default="from series",
                    tooltip="hires or lowres, from the print this series was trained on. This also chooses the default negative.",
                ),
                io.MultiCombo.Input(
                    "quality",
                    options=list(prompt.QUALITY),
                    display_name="Quality",
                    default=[],
                    chip=True,
                    placeholder="Quality tags",
                    tooltip="Hires stills were trained with hq cel animation. The tags shared by both scans stay out of the automatic negative.",
                ),
                io.Boolean.Input(
                    "default_negative",
                    display_name="Default negative",
                    default=True,
                    tooltip="On a hires caption, the negative lists the lowres-only quality tags. On a lowres caption, it lists the hires-only tags.",
                ),
                io.String.Input(
                    "extra_negative",
                    display_name="Extra negative",
                    default="",
                    multiline=True,
                    dynamic_prompts=False,
                    placeholder="Anything else to keep out",
                    tooltip="Added after the default negative. Leave the default off to use only this text.",
                ),
            ],
            outputs=[
                io.String.Output(
                    "positive",
                    display_name="positive",
                    tooltip="Caption in training order.",
                ),
                io.String.Output(
                    "negative",
                    display_name="negative",
                    tooltip="Opposite scan quality, plus any extra negative text.",
                ),
            ],
        )

    @classmethod
    def execute(
        cls,
        prefix=True,
        series="none",
        year="from series",
        include_decade=True,
        limit_to_series=True,
        character="none",
        character_2="none",
        character_3="none",
        artist="from series",
        body="",
        scan="from series",
        quality=None,
        default_negative=True,
        extra_negative="",
    ) -> io.NodeOutput:
        # The series limit only changes which names the menus show.
        del limit_to_series
        positive, negative = prompt.assemble(
            CATALOG,
            prefix=prefix,
            series=series,
            year=year,
            include_decade=include_decade,
            characters=(character, character_2, character_3),
            artist=artist,
            body=body,
            scan=scan,
            quality=quality,
            default_negative=default_negative,
            extra_negative=extra_negative,
        )
        return io.NodeOutput(positive, negative)


class VintageAnimaExtension(ComfyExtension):
    @override
    async def get_node_list(self) -> list[type[io.ComfyNode]]:
        return [VintageAnimaPrompt]
