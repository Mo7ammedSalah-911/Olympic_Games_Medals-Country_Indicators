#!/usr/bin/env python3
"""Author the Power BI source project (PbixProj) for the Olympic dashboard.

Reads only data/final/*.csv (plus powerbi/model/quality_checks.csv, itself generated
from those files) and writes a PbixProj folder that pbi-tools compiles into a .pbit.

    python3 author_pbit.py            # writes ./Olympic_Dashboard_PBI/
"""
import csv, json, os, re, shutil, collections
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent                      # project root
_FINAL_CANDIDATES = [ROOT / "data" / "final",
                     HERE.parent.parent / "dashboard" / "data" / "final",
                     HERE.parent.parent / "data" / "final"]
FINAL = next((path for path in _FINAL_CANDIDATES if path.is_dir()), _FINAL_CANDIDATES[0])
# OLYMPIC_INLINE=1 builds the self-contained variant: every table is written into the M
# expressions as literal rows, so the .pbit needs no ProjectFolder parameter and no files.
INLINE = os.environ.get("OLYMPIC_INLINE") == "1"
OUT = HERE / ("Olympic_Dashboard_Standalone" if INLINE else "Olympic_Dashboard_PBI")

GOLD, SILVER, BRONZE = "#F6C445", "#C6D2E4", "#CF8A57"
TEAL, VIOLET, ROSE, BLUE = "#38D9BE", "#8B7CF6", "#F26B8A", "#4A90E2"
INK = "#0B1220"          # canvas
CARD = "#111A2E"         # visual card fill
LINE = "#22304A"         # card border / rules
TEXT = "#F4F7FB"         # primary text on ink
MUTED = "#93A2BC"        # secondary text
THEME_FILE = "OlympicTheme-6f2c41a8.json"
BG_IMAGE = "olympic_bg.png"

# --------------------------------------------------------------------------
# model definition
# --------------------------------------------------------------------------
# (name, type, source column, summarize)
TABLES = {
    "FactMedals": dict(file="medals_by_games_team.csv", cols=[
        ("games_year", "int64", "summarizeBy", "none"),
        ("team_clean", "string", "summarizeBy", "none"),
        ("gold", "int64", "sum", None),
        ("silver", "int64", "sum", None),
        ("bronze", "int64", "sum", None),
        ("total_calc", "int64", "sum", None),
        ("rank_clean", "double", "none", None),
        ("host_flag", "boolean", "none", None),
        ("indicator_available", "boolean", "none", None),
        ("population", "double", "sum", None),
        ("gdp_usd", "double", "sum", None),
    ]),
    "DimTeam": dict(file="medals_by_games_team.csv", derived=True, cols=[
        ("team_clean", "string", "none", None),
        ("country_code", "string", "none", None),
        ("mapping_type", "string", "none", None),
        ("name_common", "string", "none", None),
        ("region", "string", "none", None),
        ("subregion", "string", "none", None),
    ]),
    "DimGames": dict(file="medals_by_games_team.csv", derived=True, cols=[
        ("games_year", "int64", "none", None),
        ("held_year", "int64", "none", None),
        ("host_team", "string", "none", None),
        ("teams", "int64", "sum", None),
        ("medals", "int64", "sum", None),
    ]),
    "DimCountry": dict(file="medals_by_games_team.csv", derived=True, cols=[
        ("country_code", "string", "none", None),
        ("name_common", "string", "none", None),
        ("region", "string", "none", None),
        ("subregion", "string", "none", None),
    ]),
    "FactEfficiency": dict(file="efficiency_ranking.csv", cols=[
        ("country_code", "string", "none", None),
        ("name_common", "string", "none", None),
        ("games_year", "int64", "none", None),
        ("total_calc", "int64", "sum", None),
        ("medals_per_million", "double", "sum", None),
        ("medals_per_billion_gdp", "double", "sum", None),
        ("rank", "int64", "none", None),
    ]),
    "MissingByColumn": dict(file="medals_by_games_team.csv", derived=True, cols=[
        ("column_name", "string", "none", None),
        ("missing", "int64", "sum", None),
        ("pct", "double", "sum", None),
    ]),
    "QualityChecks": dict(file="quality_checks.csv", cols=[
        ("check_name", "string", "none", None),
        ("result", "string", "none", None),
        ("detail", "string", "none", None),
        ("passed", "boolean", "none", None),
    ]),
}

MEASURES = [
    ("Total Medals", "SUM(FactMedals[total_calc])", "#,0", "FactMedals"),
    ("Medal Gold", "SUM(FactMedals[gold])", "#,0", "FactMedals"),
    ("Medal Silver", "SUM(FactMedals[silver])", "#,0", "FactMedals"),
    ("Medal Bronze", "SUM(FactMedals[bronze])", "#,0", "FactMedals"),
    ("Rows in Final Table", "COUNTROWS(FactMedals)", "#,0", "FactMedals"),
    ("Teams", "DISTINCTCOUNT(DimTeam[team_clean])", "#,0", "DimTeam"),
    ("Games", "DISTINCTCOUNT(DimGames[games_year])", "#,0", "DimGames"),
    ("Medals per Games", "DIVIDE([Total Medals], [Games])", "#,0", "FactMedals"),
    ("Host Medals", "CALCULATE([Total Medals], FactMedals[host_flag] = TRUE())", "#,0", "FactMedals"),
    ("Host Share %", "DIVIDE([Host Medals], [Total Medals])", "0.0%", "FactMedals"),
    ("Gold Share %", "DIVIDE([Medal Gold], [Total Medals])", "0.0%", "FactMedals"),
    ("Indicator Coverage %",
     "DIVIDE(CALCULATE(COUNTROWS(FactMedals), FactMedals[indicator_available] = TRUE()), COUNTROWS(FactMedals))",
     "0.0%", "FactMedals"),
    ("Medals per Million",
     "DIVIDE(SUM(FactMedals[total_calc]), DIVIDE(SUM(FactMedals[population]), 1000000))", "#,0.000", "FactMedals"),
    ("Medals per Billion GDP",
     "DIVIDE(SUM(FactMedals[total_calc]), DIVIDE(SUM(FactMedals[gdp_usd]), 1000000000))", "#,0.000", "FactMedals"),
    ("Egypt Medals", 'CALCULATE([Total Medals], DimTeam[country_code] = "EGY")', "#,0", "DimTeam"),
    ("Egypt Population", 'CALCULATE(SUM(FactMedals[population]), DimTeam[country_code] = "EGY")', "#,0", "DimTeam"),
    ("Egypt GDP", 'CALCULATE(SUM(FactMedals[gdp_usd]), DimTeam[country_code] = "EGY")', "#,0", "DimTeam"),
    ("Egypt Medals per Million", 'CALCULATE([Medals per Million], DimTeam[country_code] = "EGY")', "#,0.000", "DimTeam"),
    ("Unmapped Rows", "CALCULATE(COUNTROWS(FactMedals), FILTER(DimTeam, ISBLANK(DimTeam[country_code])))", "#,0", "DimTeam"),
    ("Rank by Medals", "RANKX(ALL(DimTeam[team_clean]), [Total Medals], , DESC, Dense)", "#,0", "DimTeam"),
    ("Countries Ranked", "DISTINCTCOUNT(FactEfficiency[country_code])", "#,0", "FactEfficiency"),
    ("Checks Passed", "COUNTROWS(FILTER(QualityChecks, QualityChecks[passed] = TRUE()))", "#,0", "QualityChecks"),
    ("Best Medals per Million", "MAXX(VALUES(DimTeam[team_clean]), [Medals per Million])", "#,0.000", "DimTeam"),
    ("Missing Values", "SUM(MissingByColumn[missing])", "#,0", "MissingByColumn"),
]

RELATIONSHIPS = [
    ("rel_fact_team", "FactMedals", "team_clean", "DimTeam", "team_clean"),
    ("rel_fact_games", "FactMedals", "games_year", "DimGames", "games_year"),
    ("rel_eff_games", "FactEfficiency", "games_year", "DimGames", "games_year"),
    ("rel_eff_country", "FactEfficiency", "country_code", "DimCountry", "country_code"),
    ("rel_team_country", "DimTeam", "country_code", "DimCountry", "country_code"),
]

# --------------------------------------------------------------------------
# M expressions - every one reads a file from the ProjectFolder parameter
# --------------------------------------------------------------------------
MT = {"int64": "Int64.Type", "string": "Text.Type", "double": "Double.Type",
      "boolean": "Logical.Type", "dateTime": "Date.Type"}


def m_read(path_expr, cols):
    """M step list reading a CSV and typing its columns."""
    types = ", ".join('{"%s", %s}' % (c[0], MT[c[1]]) for c in cols)
    return f'''let
    Source = Csv.Document(File.Contents(ProjectFolder & "{path_expr}"),[Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Promoted, {{{types}}})
in
    Typed'''


def m_medals():
    return m_read("\\data\\final\\medals_by_games_team.csv", TABLES["FactMedals"]["cols"])


def m_dim_team():
    return '''let
    Source = Csv.Document(File.Contents(ProjectFolder & "\\data\\final\\medals_by_games_team.csv"),[Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Picked = Table.SelectColumns(Promoted,{"team_clean", "country_code", "mapping_type", "name_common", "region", "subregion"}),
    Typed = Table.TransformColumnTypes(Picked,{{"team_clean", Text.Type}, {"country_code", Text.Type}, {"mapping_type", Text.Type}, {"name_common", Text.Type}, {"region", Text.Type}, {"subregion", Text.Type}}),
    Distinct = Table.Distinct(Typed, {"team_clean"})
in
    Distinct'''


def m_dim_games():
    return '''let
    Source = Csv.Document(File.Contents(ProjectFolder & "\\data\\final\\medals_by_games_team.csv"),[Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Promoted,{{"games_year", Int64.Type}, {"held_year", Int64.Type}, {"team_clean", Text.Type}, {"host_flag", Logical.Type}, {"total_calc", Int64.Type}}),
    HostRows = Table.SelectRows(Typed, each ([host_flag] = true)),
    HostOnly = Table.SelectColumns(HostRows, {"games_year", "team_clean"}),
    HostRenamed = Table.RenameColumns(HostOnly, {{"team_clean", "host_team"}}),
    Grouped = Table.Group(Typed, {"games_year"}, {
        {"held_year", each List.First([held_year]), Int64.Type},
        {"teams", each Table.RowCount(_), Int64.Type},
        {"medals", each List.Sum([total_calc]), Int64.Type}}),
    Merged = Table.NestedJoin(Grouped, {"games_year"}, HostRenamed, {"games_year"}, "host", JoinKind.LeftOuter),
    Expanded = Table.ExpandTableColumn(Merged, "host", {"host_team"}, {"host_team"}),
    Final = Table.SelectColumns(Expanded, {"games_year", "held_year", "host_team", "teams", "medals"})
in
    Final'''


def m_dim_country():
    return '''let
    Source = Csv.Document(File.Contents(ProjectFolder & "\\data\\final\\medals_by_games_team.csv"),[Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Picked = Table.SelectColumns(Promoted,{"country_code", "name_common", "region", "subregion"}),
    Typed = Table.TransformColumnTypes(Picked,{{"country_code", Text.Type}, {"name_common", Text.Type}, {"region", Text.Type}, {"subregion", Text.Type}}),
    Kept = Table.SelectRows(Typed, each ([country_code] <> null)),
    Distinct = Table.Distinct(Kept, {"country_code"})
in
    Distinct'''


def m_fact_eff():
    return m_read("\\data\\final\\efficiency_ranking.csv", TABLES["FactEfficiency"]["cols"])


def m_missing():
    return '''let
    Source = Csv.Document(File.Contents(ProjectFolder & "\\data\\final\\medals_by_games_team.csv"),[Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Profile = Table.Profile(Promoted),
    Picked = Table.SelectColumns(Profile, {"Column", "NullCount", "Count"}),
    WithPct = Table.AddColumn(Picked, "pct", each Number.Round(100 * [NullCount] / ([NullCount] + [Count]), 2), type number),
    Renamed = Table.RenameColumns(WithPct, {{"Column", "column_name"}, {"NullCount", "missing"}}),
    Final = Table.SelectColumns(Renamed, {"column_name", "missing", "pct"}),
    Sorted = Table.Sort(Final, {{"missing", Order.Descending}})
in
    Sorted'''


def m_checks():
    return m_read("\\powerbi\\model\\quality_checks.csv", TABLES["QualityChecks"]["cols"])


def _m_value(value, ctype):
    """Render one CSV cell as an M literal."""
    text = "" if value is None else str(value)
    if ctype == "string":
        return '"' + text.replace('"', '""') + '"'
    if text.strip() == "":
        return "null"
    if ctype == "boolean":
        return "true" if text.strip().lower() in ("true", "1") else "false"
    return text


def m_inline(table, spec):
    """Every row of the table's source file, written as M literal rows (self-contained build)."""
    source = HERE / "quality_checks.csv" if spec["file"] == "quality_checks.csv" else FINAL / spec["file"]
    with source.open(encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    cols = [c[0] for c in spec["cols"]]
    lines = []
    for row in rows:
        cells = ", ".join(_m_value(row.get(col, ""), ctype) for col, ctype, _, _ in spec["cols"])
        lines.append("            {" + cells + "}")
    header = ", ".join('"%s"' % col for col in cols)
    types = ", ".join('{"%s", %s}' % (col, MT[ctype]) for col, ctype, _, _ in spec["cols"])
    return (
        "let\n"
        "    Source = Table.FromRows(\n"
        "        {\n" + ",\n".join(lines) + "\n        },\n"
        '        {' + header + "}\n"
        "    ),\n"
        "    Typed = Table.TransformColumnTypes(Source, {" + types + "})\n"
        "in\n"
        "    Typed"
    )


QUERIES = {
    "FactMedals": m_medals(),
    "DimTeam": m_dim_team(),
    "DimGames": m_dim_games(),
    "DimCountry": m_dim_country(),
    "FactEfficiency": m_fact_eff(),
    "MissingByColumn": m_missing(),
    "QualityChecks": m_checks(),
}

# --------------------------------------------------------------------------
# report helpers
# --------------------------------------------------------------------------
def ref(kind, entity, prop, alias):
    if kind == "measure":
        return {"Measure": {"Expression": {"SourceRef": {"Source": alias}}, "Property": prop},
                "Name": f"{entity}.{prop}", "NativeReferenceName": prop}
    return {"Column": {"Expression": {"SourceRef": {"Source": alias}}, "Property": prop},
            "Name": f"{entity}.{prop}", "NativeReferenceName": prop}


def build_query(fields):
    """fields: list of (entity, prop, kind). Returns (From, Select) with aliases."""
    aliases, frm, sel = {}, [], []
    for entity, prop, kind in fields:
        if entity not in aliases:
            alias = "t%d" % (len(aliases) + 1)
            aliases[entity] = alias
            frm.append({"Name": alias, "Entity": entity, "Type": 0})
        sel.append(ref(kind, entity, prop, aliases[entity]))
    return frm, sel, aliases


def literal(v, kind="num"):
    if kind == "str":
        return {"expr": {"Literal": {"Value": "'%s'" % v}}}
    if kind == "bool":
        return {"expr": {"Literal": {"Value": "true" if v else "false"}}}
    return {"expr": {"Literal": {"Value": "%sD" % v}}}


def solid(hexcolor):
    return {"solid": {"color": hexcolor}}


def visual(vtype, x, y, w, h, fields=(), roles=None, name=None, objects=None, sort=None, z=0):
    frm, sel, aliases = build_query(list(fields))
    proto = {"Version": 2, "From": frm, "Select": sel}
    if sort:
        ent, prop, kind, direction = sort
        alias = None
        for e, a in aliases.items():
            if e == ent:
                alias = a
        alias = alias or frm[0]["Name"]
        proto["OrderBy"] = [{"Direction": direction,
                             "Expression": {("Measure" if kind == "measure" else "Column"):
                                            {"Expression": {"SourceRef": {"Source": alias}},
                                             "Property": prop}}}]
    sv = {"visualType": vtype, "projections": {}, "prototypeQuery": proto, "drillFilterOtherVisuals": True}
    for role, idx in (roles or {}).items():
        sv["projections"][role] = [{"queryRef": sel[i]["Name"]} for i in idx]
    if objects:
        sv["objects"] = objects
    return {"pos": {"x": x, "y": y, "width": w, "height": h, "z": z},
            "name": name, "config": {"name": name, "layouts": [{"id": 0, "position": {"x": x, "y": y, "z": z, "width": w, "height": h}}],
                                     "singleVisual": sv}}


def title(text, size=11, color=TEXT):
    """A chart title that reads on the ink canvas, set in the project's type ramp."""
    return [{"properties": {
        "show": literal(True, "bool"),
        "text": literal(text, "str"),
        "fontSize": literal(size),
        "fontFamily": literal("Segoe UI Semibold", "str"),
        "fontColor": solid(color),
        "alignment": {"expr": {"Literal": {"Value": "'left'"}}},
    }}]


def datacolors(*colors):
    return {"dataPoint": [{"properties": {"fill": solid(colors[0])}}]} if len(colors) == 1 else {
        "dataPoint": [{"properties": {"fill": solid(colors[0])}}]}


def textbox(text, x, y, w, h, size=13, color="#0B1220", bold=False, align="left", name=None):
    runs = [{"value": text, "textStyle": {"fontSize": f"{size}pt", "color": color,
                                          "fontWeight": "bold" if bold else "normal"}}]
    cfg = {"name": name, "layouts": [{"id": 0, "position": {"x": x, "y": y, "z": 0, "width": w, "height": h}}],
           "singleVisual": {"visualType": "textbox", "objects": {"general": [{"properties": {
               "paragraphs": [{"textRuns": runs, "horizontalTextAlignment": align}]}}]},
               "drillFilterOtherVisuals": True}}
    return {"pos": {"x": x, "y": y, "width": w, "height": h, "z": 0}, "name": name, "config": cfg}


def card(label, field, x, y, w=232, h=76):
    """KPI card: one number, one muted caption, the same geometry on every page."""
    return visual("card", x, y, w, h, [field], {"Values": [0]}, name=None,
                  objects={"labels": [{"properties": {"fontSize": literal(30), "color": solid(TEXT),
                                                      "fontFamily": literal("Segoe UI Semibold", "str")}}],
                           "categoryLabels": [{"properties": {"fontSize": literal(10), "color": solid(MUTED)}}]})


def nav_button(label, target_page, x, y, w, h, name):
    """A small outline button that moves to another page (visualLink PageNavigation)."""
    sv = {"visualType": "actionButton", "drillFilterOtherVisuals": True,
          "objects": {
              "text": [{"properties": {"text": literal(label, "str"), "fontSize": literal(9),
                                       "fontColor": solid(SILVER),
                                       "fontFamily": literal("Segoe UI", "str")}}],
              "fill": [{"properties": {"fillColor": solid("#16203A")}}],
              "outline": [{"properties": {"show": literal(True, "bool"), "lineColor": solid(LINE),
                                          "weight": literal(1)}}],
          },
          "visualContainerObjects": {"visualLink": [{"properties": {
              "show": literal(True, "bool"),
              "type": literal("PageNavigation", "str"),
              "navigationSection": literal(target_page, "str"),
              "tooltip": literal(label.strip(), "str"),
          }}]}}
    cfg = {"name": name,
           "layouts": [{"id": 0, "position": {"x": x, "y": y, "z": 91, "width": w, "height": h}}],
           "singleVisual": sv}
    return {"pos": {"x": x, "y": y, "width": w, "height": h, "z": 91}, "name": name, "config": cfg}


def theme_json():
    """The project's own theme: ink canvas, medal palette, one type ramp, no default chrome."""
    axis = [{"properties": {
        "labelColor": {"solid": {"color": MUTED}},
        "titleShow": False,
        "gridlineColor": {"solid": {"color": "#1B2740"}},
        "gridlineThickness": 1,
        "fontSize": 9,
    }}]
    legend = [{"position": "Top", "labelColor": {"solid": {"color": MUTED}}, "fontSize": 9}]
    return {
        "name": "Olympic Ink and Medal",
        "dataColors": [GOLD, SILVER, BRONZE, TEAL, VIOLET, ROSE, BLUE, "#7FB2F0", "#E0B84C", "#9AA7BD"],
        "good": TEAL, "neutral": MUTED, "bad": ROSE,
        "maximum": GOLD, "center": MUTED, "minimum": LINE,
        "background": INK, "foreground": TEXT, "tableAccent": GOLD,
        "textClasses": {
            "callout": {"fontSize": 30, "fontFace": "Segoe UI Semibold", "color": TEXT},
            "title": {"fontSize": 12, "fontFace": "Segoe UI Semibold", "color": TEXT},
            "header": {"fontSize": 10, "fontFace": "Segoe UI", "color": MUTED},
            "label": {"fontSize": 9, "fontFace": "Segoe UI", "color": MUTED},
        },
        "visualStyles": {
            "*": {"*": {
                "background": [{"show": True, "color": {"solid": {"color": CARD}}, "transparency": 0}],
                "border": [{"show": True, "color": {"solid": {"color": LINE}}, "radius": 8, "width": 1}],
                "dropShadow": [{"show": False}],
                "title": [{"show": False}],
                "visualHeader": [{"show": False}],
                "padding": [{"top": 8, "bottom": 8, "left": 10, "right": 10}],
                "visualTooltip": [{"themedTitleFontColor": {"solid": {"color": TEXT}},
                                   "themedValueFontColor": {"solid": {"color": TEXT}},
                                   "themedBackgroundColor": {"solid": {"color": "#16203A"}}}],
            }},
            "textbox": {"*": {"background": [{"show": False}], "border": [{"show": False}]}},
            "actionButton": {"*": {
                "text": [{"fontSize": 9, "fontFamily": "Segoe UI",
                          "fontColor": {"solid": {"color": SILVER}}}],
                "fill": [{"fillColor": {"solid": {"color": "#16203A"}}}],
                "outline": [{"show": True, "lineColor": {"solid": {"color": LINE}}, "weight": 1}],
            }},
            "pageNavigator": {"*": {
                "fill": [{"fillColor": {"solid": {"color": "#16203A"}}}],
                "text": [{"fontColor": {"solid": {"color": SILVER}}, "fontSize": 9,
                          "fontFamily": "Segoe UI"}],
                "outline": [{"show": True, "lineColor": {"solid": {"color": LINE}}}],
            }},
            "card": {"*": {
                "labels": [{"fontSize": 30, "fontFamily": "Segoe UI Semibold",
                            "color": {"solid": {"color": TEXT}}}],
                "categoryLabels": [{"fontSize": 10, "fontFamily": "Segoe UI",
                                    "color": {"solid": {"color": MUTED}}}],
            }},
            "slicer": {"*": {
                "header": [{"fontColor": {"solid": {"color": MUTED}}, "fontSize": 9}],
                "items": [{"fontColor": {"solid": {"color": TEXT}}, "fontSize": 9}],
            }},
            "tableEx": {"*": {
                "columnHeaders": [{"fontColor": {"solid": {"color": MUTED}},
                                   "backColor": {"solid": {"color": "#16203A"}},
                                   "fontSize": 9, "bold": True}],
                "values": [{"fontColor": {"solid": {"color": TEXT}},
                            "backColor": {"solid": {"color": CARD}}, "fontSize": 9}],
                "grid": [{"gridVertical": False, "gridHorizontal": True,
                          "gridHorizontalColor": {"solid": {"color": "#1B2740"}}, "rowPadding": 2}],
            }},
            "clusteredColumnChart": {"*": {"categoryAxis": axis, "valueAxis": axis, "legend": legend}},
            "columnChart": {"*": {"categoryAxis": axis, "valueAxis": axis, "legend": legend}},
            "barChart": {"*": {"categoryAxis": axis, "valueAxis": axis, "legend": legend}},
            "lineChart": {"*": {"categoryAxis": axis, "valueAxis": axis, "legend": legend}},
            "scatterChart": {"*": {"categoryAxis": axis, "valueAxis": axis, "legend": legend}},
        },
    }


# --------------------------------------------------------------------------
# pages
# --------------------------------------------------------------------------
PAGE_W, PAGE_H = 1280, 720
HDR = "#0B1220"
SUB = "#4A5872"


def page_visuals(idx):
    """Returns the list of visual dicts for page idx (0-based)."""
    T = "Total Medals"
    v = []
    titles = [
        ("01 · Overview", "Every medal, every Games", "Medals, teams and the shape of the whole record, 1896 to 2024."),
        ("02 · Nations", "Who wins, and for how long", "All-time leaderboard, medal mix and the teams that keep returning."),
        ("03 · Efficiency", "Medals per person, medals per dollar", "Which countries beat their own size, and what the denominators do to the ranking."),
        ("04 · Egypt", "Egypt, Games by Games", "A century of Egyptian medals against population and GDP."),
        ("05 · Hosts", "The advantage of hosting", "What hosts win, and how far above their usual haul."),
        ("06 · Data quality", "What the data can and cannot say", "Coverage, missing values, unmapped teams and ten checks."),
    ]
    eye, head, sub = titles[idx]
    v.append(textbox(eye, 24, 16, 500, 18, 9, GOLD, True))
    v.append(textbox(head, 24, 34, 780, 36, 22, TEXT, True))
    v.append(textbox(sub, 24, 70, 940, 20, 10, MUTED))

    if idx == 0:
        v += [
            card("", ("FactMedals", T, "measure"), 24, 94, 296, 78),
            card("", ("FactMedals", "Medal Gold", "measure"), 332, 94, 296, 78),
            card("", ("DimTeam", "Teams", "measure"), 640, 94, 296, 78),
            card("", ("FactMedals", "Medals per Games", "measure"), 948, 94, 308, 78),
            visual("clusteredColumnChart", 24, 186, 760, 268,
                   [("DimGames", "games_year", "column"), ("FactMedals", "Medal Gold", "measure"),
                    ("FactMedals", "Medal Silver", "measure"), ("FactMedals", "Medal Bronze", "measure")],
                   {"Category": [0], "Y": [1, 2, 3]}, name="p1_col",
                   objects={"title": title("Medals by Games, 1896-2024"),
                            "legend": [{"properties": {"position": {"expr": {"Literal": {"Value": "'Top'"}}}}}]}),
            visual("barChart", 796, 186, 460, 268,
                   [("DimTeam", "team_clean", "column"), ("FactMedals", T, "measure")],
                   {"Category": [0], "Y": [1]}, name="p1_bar",
                   sort=("FactMedals", T, "measure", 2),
                   objects={"title": title("All-time medal table (top teams)")}),
            visual("tableEx", 24, 466, 760, 232,
                   [("DimGames", "games_year", "column"), ("DimGames", "host_team", "column"),
                    ("DimGames", "teams", "column"), ("DimGames", "medals", "column")],
                   {"Values": [0, 1, 2, 3]}, name="p1_tbl",
                   sort=("DimGames", "games_year", "column", 2),
                   objects={"title": title("The most recent Games, one row each")}),
            textbox("Read it this way: the record grows because the Games grew. 1896 awarded 122 medals to 11 teams; "
                    "Paris 2024 awarded 1,044 to 92. Every share chart on the next pages exists because raw totals are not comparable across eras.",
                    796, 466, 460, 232, 10, SUB),
        ]
    elif idx == 1:
        v += [
            card("", ("DimTeam", "Teams", "measure"), 24, 94, 296, 78),
            card("", ("FactMedals", "Medal Gold", "measure"), 332, 94, 296, 78),
            card("", ("FactMedals", "Gold Share %", "measure"), 640, 94, 296, 78),
            card("", ("DimGames", "Games", "measure"), 948, 94, 308, 78),
            visual("barChart", 24, 186, 620, 268,
                   [("DimTeam", "team_clean", "column"), ("FactMedals", T, "measure"),
                    ("FactMedals", "Medal Gold", "measure")],
                   {"Category": [0], "Y": [1, 2]}, name="p2_bar",
                   sort=("FactMedals", T, "measure", 2),
                   objects={"title": title("All-time totals, top teams")}),
            visual("barChart", 656, 186, 600, 268,
                   [("DimTeam", "team_clean", "column"), ("FactMedals", "Gold Share %", "measure")],
                   {"Category": [0], "Y": [1]}, name="p2_gold",
                   sort=("FactMedals", "Gold Share %", "measure", 2),
                   objects={"title": title("Gold share of each team's medals")}),
            visual("tableEx", 24, 466, 1232, 232,
                   [("DimTeam", "team_clean", "column"), ("DimTeam", "region", "column"),
                    ("FactMedals", "Medal Gold", "measure"), ("FactMedals", "Medal Silver", "measure"),
                    ("FactMedals", "Medal Bronze", "measure"), ("FactMedals", T, "measure"),
                    ("DimGames", "Games", "measure")],
                   {"Values": [0, 1, 2, 3, 4, 5, 6]}, name="p2_tbl",
                   sort=("FactMedals", T, "measure", 2),
                   objects={"title": title("Leaderboard with region and Games attended")}),
        ]
    elif idx == 2:
        v += [
            card("", ("FactEfficiency", "Countries Ranked", "measure"), 24, 94, 296, 78),
            card("", ("DimTeam", "Best Medals per Million", "measure"), 332, 94, 296, 78),
            card("", ("FactMedals", "Medals per Million", "measure"), 640, 94, 296, 78),
            card("", ("FactMedals", "Indicator Coverage %", "measure"), 948, 94, 308, 78),
            visual("scatterChart", 24, 186, 620, 268,
                   [("DimTeam", "team_clean", "column"), ("FactMedals", "Medals per Million", "measure"),
                    ("FactMedals", T, "measure")],
                   {"Category": [0], "X": [1], "Y": [2]}, name="p3_scatter",
                   objects={"title": title("Medals against medals per million")}),
            visual("barChart", 656, 186, 600, 268,
                   [("DimTeam", "team_clean", "column"), ("FactMedals", "Medals per Billion GDP", "measure")],
                   {"Category": [0], "Y": [1]}, name="p3_pb",
                   sort=("FactMedals", "Medals per Billion GDP", "measure", 2),
                   objects={"title": title("Medals per billion dollars of GDP")}),
            visual("tableEx", 24, 466, 1232, 232,
                   [("FactEfficiency", "name_common", "column"), ("DimGames", "games_year", "column"),
                    ("FactEfficiency", "total_calc", "measure"), ("FactEfficiency", "medals_per_million", "measure"),
                    ("FactEfficiency", "medals_per_billion_gdp", "measure"), ("FactEfficiency", "rank", "column")],
                   {"Values": [0, 1, 2, 3, 4, 5]}, name="p3_tbl",
                   sort=("FactEfficiency", "medals_per_million", "measure", 2),
                   objects={"title": title("The published efficiency ranking, country by Games")}),
        ]
    elif idx == 3:
        v += [
            card("", ("DimTeam", "Egypt Medals", "measure"), 24, 94, 296, 78),
            card("", ("DimTeam", "Egypt Medals per Million", "measure"), 332, 94, 296, 78),
            card("", ("DimTeam", "Egypt Population", "measure"), 640, 94, 296, 78),
            card("", ("DimTeam", "Egypt GDP", "measure"), 948, 94, 308, 78),
            visual("clusteredColumnChart", 24, 186, 760, 268,
                   [("DimGames", "games_year", "column"), ("FactMedals", "Medal Gold", "measure"),
                    ("FactMedals", "Medal Silver", "measure"), ("FactMedals", "Medal Bronze", "measure")],
                   {"Category": [0], "Y": [1, 2, 3]}, name="p4_col",
                   objects={"title": title("Egypt's medals at every Games (1960 = United Arab Republic)")}),
            visual("lineChart", 796, 186, 460, 268,
                   [("DimGames", "games_year", "column"), ("DimTeam", "Egypt Population", "measure"),
                    ("DimTeam", "Egypt GDP", "measure")],
                   {"Category": [0], "Y": [1, 2]}, name="p4_line",
                   objects={"title": title("The denominators, in the year of each Games")}),
            visual("tableEx", 24, 466, 1232, 232,
                   [("DimGames", "games_year", "column"), ("FactMedals", "Medal Gold", "measure"),
                    ("FactMedals", "Medal Silver", "measure"), ("FactMedals", "Medal Bronze", "measure"),
                    ("DimTeam", "Egypt Medals", "measure"), ("DimTeam", "Egypt Medals per Million", "measure")],
                   {"Values": [0, 1, 2, 3, 4, 5]}, name="p4_tbl",
                   sort=("DimGames", "games_year", "column", 2),
                   objects={"title": title("Egypt Games by Games, with the per-million figure")}),
        ]
    elif idx == 4:
        v += [
            card("", ("FactMedals", "Host Medals", "measure"), 24, 94, 296, 78),
            card("", ("FactMedals", "Host Share %", "measure"), 332, 94, 296, 78),
            card("", ("FactMedals", T, "measure"), 640, 94, 296, 78),
            card("", ("FactMedals", "Medals per Games", "measure"), 948, 94, 308, 78),
            visual("clusteredColumnChart", 24, 186, 760, 268,
                   [("DimGames", "games_year", "column"), ("FactMedals", "Host Medals", "measure")],
                   {"Category": [0], "Y": [1]}, name="p5_col",
                   objects={"title": title("Medals won by the host nation, Games by Games")}),
            visual("barChart", 796, 186, 460, 268,
                   [("DimGames", "host_team", "column"), ("FactMedals", "Host Medals", "measure")],
                   {"Category": [0], "Y": [1]}, name="p5_bar",
                   sort=("FactMedals", "Host Medals", "measure", 2),
                   objects={"title": title("Medals won while hosting")}),
            visual("tableEx", 24, 466, 1232, 232,
                   [("DimGames", "games_year", "column"), ("DimGames", "host_team", "column"),
                    ("FactMedals", "Host Medals", "measure"), ("FactMedals", T, "measure"),
                    ("FactMedals", "Host Share %", "measure")],
                   {"Values": [0, 1, 2, 3, 4]}, name="p5_tbl",
                   sort=("DimGames", "games_year", "column", 2),
                   objects={"title": title("Hosts, their haul and their share of the table")}),
        ]
    else:
        v += [
            card("", ("FactMedals", "Rows in Final Table", "measure"), 24, 94, 296, 78),
            card("", ("FactMedals", "Indicator Coverage %", "measure"), 332, 94, 296, 78),
            card("", ("DimTeam", "Unmapped Rows", "measure"), 640, 94, 296, 78),
            card("", ("QualityChecks", "Checks Passed", "measure"), 948, 94, 308, 78),
            visual("barChart", 24, 186, 620, 268,
                   [("MissingByColumn", "column_name", "column"), ("MissingByColumn", "missing", "measure")],
                   {"Category": [0], "Y": [1]}, name="p6_miss",
                   sort=("MissingByColumn", "missing", "measure", 2),
                   objects={"title": title("Missing values by column, from the final table")}),
            visual("tableEx", 656, 186, 600, 268,
                   [("QualityChecks", "check_name", "column"), ("QualityChecks", "result", "column"),
                    ("QualityChecks", "detail", "column")],
                   {"Values": [0, 1, 2]}, name="p6_checks",
                   objects={"title": title("Ten validation checks, re-run on the final data")}),
            visual("tableEx", 24, 466, 1232, 232,
                   [("DimTeam", "team_clean", "column"), ("DimTeam", "mapping_type", "column"),
                    ("FactMedals", T, "measure"), ("FactMedals", "Rows in Final Table", "measure")],
                   {"Values": [0, 1, 2, 3]}, name="p6_tbl",
                   sort=("FactMedals", T, "measure", 2),
                   objects={"title": title("Teams kept as their own entity, with no current country")}),
        ]
    # Footer: provenance on the left, position in the deck on the right.
    v.append(textbox("Olympic Games Medals & Country Indicators  \u00b7  source: data/final  \u00b7  "
                     "1896-2024, 30 Games, 166 teams", 24, 700, 720, 16, 8, MUTED, name=f"foot{idx}"))
    v.append(textbox(f"{idx + 1} / {len(PAGES)}", 1148, 700, 84, 16, 8, MUTED, align="right",
                     name=f"footnum{idx}"))
    # Page-to-page movement: two buttons wired with the documented PageNavigation action.
    prev_page = f"ReportSection{(idx - 1) % len(PAGES)}"
    next_page = f"ReportSection{(idx + 1) % len(PAGES)}"
    v.append(nav_button("\u2039  Prev", prev_page, 1000, 698, 96, 22, f"prev{idx}"))
    v.append(nav_button("Next  \u203a", next_page, 1104, 698, 96, 22, f"next{idx}"))
    v.append({"pos": {"x": 1032, "y": 16, "width": 224, "height": 44, "z": 90},
              "name": f"nav{idx}",
              "config": {"name": f"nav{idx}",
                         "layouts": [{"id": 0, "position": {"x": 1032, "y": 16, "z": 90, "width": 224, "height": 44}}],
                         "singleVisual": {"visualType": "pageNavigator", "drillFilterOtherVisuals": True}}})
    return v


PAGES = [
    ("Overview", "01 Overview"), ("Nations", "02 Nations"), ("Efficiency", "03 Efficiency"),
    ("Egypt", "04 Egypt"), ("Hosts", "05 Hosts"), ("Quality", "06 Data quality"),
]

# --------------------------------------------------------------------------
# writers
# --------------------------------------------------------------------------
def write_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False), encoding="utf-8")


if INLINE:
    _ORIGINAL = dict(QUERIES)
    # The three real files are written in as literal rows; the four derived tables keep their
    # exact M logic and simply read the inlined FactMedals query instead of a file on disk.
    QUERIES = {name: m_inline(name, spec) for name, spec in TABLES.items()
               if name in ("FactMedals", "FactEfficiency", "QualityChecks")}
    for _derived in ("DimTeam", "DimGames", "DimCountry", "MissingByColumn"):
        _out = []
        _rewired = 0
        for _line in _ORIGINAL[_derived].split("\n"):
            if _line.startswith("    Source = Csv.Document"):
                _out.append("    Source = FactMedals,")
                _rewired += 1
            elif _line.startswith("    Promoted = Table.PromoteHeaders"):
                _out.append("    Promoted = Source,")
                _rewired += 1
            else:
                _out.append(_line)
        if _rewired != 2:
            raise SystemExit("inline mode could not rewire " + _derived)
        QUERIES[_derived] = "\n".join(_out)


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)

    write_json(OUT / ".pbixproj.json", {"version": "1.0", "settings": {"model": {"serializationMode": "Default"}}})
    (OUT / "Version.txt").write_text("1.25", encoding="utf-8")
    write_json(OUT / "ReportMetadata.json", {"Version": 5, "AutoCreatedRelationships": [], "FileDescription": ("Olympic Games Medals and Country Indicators - self-contained build (data inlined)" if INLINE
                                 else "Olympic Games Medals and Country Indicators - dashboard built from data/final"), "CreatedFrom": "Cloud", "CreatedFromRelease": "2021.11"})
    write_json(OUT / "ReportSettings.json", {"Version": 1, "ReportSettings": {}, "QueriesSettings": {
        "TypeDetectionEnabled": True, "RelationshipImportEnabled": True, "RunBackgroundAnalysis": True,
        "Version": "2.81.5831.821"}})

    # diagram layout: one node per table
    nodes = []
    for i, name in enumerate(TABLES):
        nodes.append({"location": {"x": 40 + (i % 3) * 300, "y": 40 + (i // 3) * 240},
                      "nodeIndex": name, "size": {"height": 200, "width": 230}, "zIndex": i})
    write_json(OUT / "DiagramLayout.json", {"version": "1.1.0", "diagrams": [{
        "ordinal": 0, "scrollPosition": {"x": 0, "y": 0}, "nodes": nodes, "name": "All tables",
        "zoomValue": 100, "pinKeyFieldsToTop": False, "showExtraHeaderInfo": False,
        "hideKeyFieldsWhenCollapsed": False}], "selectedDiagram": "All tables", "defaultDiagram": "All tables"})

    # model
    model = {
        "name": "Olympic Games Medals and Country Indicators",
        "compatibilityLevel": 1550,
        "model": {
            "culture": "en-US",
            "dataAccessOptions": {"legacyRedirects": True, "returnErrorValuesAsNull": True},
            "defaultPowerBIDataSourceVersion": "powerBI_V3",
            "discourageImplicitMeasures": True,
            "sourceQueryCulture": "en-US",
            "expressions": [] if INLINE else [{
                "name": "ProjectFolder", "kind": "m",
                "expression": '"C:\\Olympic_Games_Medals-Country_Indicators" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]',
                "annotations": [{"name": "PBI_NavigationStepName", "value": "Navigation"},
                                {"name": "PBI_ResultType", "value": "Text"}]
            }],
            "relationships": [{"name": n, "fromTable": ft, "fromColumn": fc, "toTable": tt, "toColumn": tc}
                              for (n, ft, fc, tt, tc) in RELATIONSHIPS],
            "annotations": [
                {"name": "__PBI_TimeIntelligenceEnabled", "value": "0"},
                {"name": "PBI_QueryOrder", "value": json.dumps(list(TABLES), separators=(",", ":"))},
                {"name": "PBIDesktopVersion", "value": "2.99.621.0 (21.11)"},
            ],
        },
    }
    write_json(OUT / "Model" / "database.json", model)

    for tname, spec in TABLES.items():
        (OUT / "Model" / "queries" / f"{tname}.m").parent.mkdir(parents=True, exist_ok=True)
        (OUT / "Model" / "queries" / f"{tname}.m").write_text(QUERIES[tname], encoding="utf-8")
        tdir = OUT / "Model" / "tables" / tname
        write_json(tdir / "table.json", {"name": tname})
        for (cname, ctype, summode, _) in spec["cols"]:
            col = {"name": cname, "dataType": ctype, "sourceColumn": cname,
                   "summarizeBy": "sum" if summode == "sum" else "none"}
            if summode == "sum":
                col["annotations"] = [{"name": "SummarizationSetBy", "value": "User"}]
            write_json(tdir / "columns" / f"{cname}.json", col)

    # measures.dax is generated from the same list, so the text file cannot drift from the model
    dax_lines = ["// Olympic Games Medals & Country Indicators - DAX measure library",
                 "// Generated from author_pbit.py. Home table in brackets.", ""]
    for (mname, dax, fmt, home) in MEASURES:
        dax_lines += [f"// {home}  |  format: {fmt}", f"{mname} =", f"    {dax}", ""]
    (HERE.parent / "measures.dax").write_text("\n".join(dax_lines), encoding="utf-8")

    for (mname, dax, fmt, home) in MEASURES:
        mdir = OUT / "Model" / "tables" / home / "measures"
        mdir.mkdir(parents=True, exist_ok=True)
        (mdir / f"{mname}.dax").write_text(dax, encoding="utf-8")
        (mdir / f"{mname}.xml").write_text(
            f'<Measure Name="{mname}">\n  <FormatString>{fmt}</FormatString>\n</Measure>', encoding="utf-8")

    # report
    write_json(OUT / "Report" / "report.json", {
        "id": 0, "layoutOptimization": 0,
        "resourcePackages": [
            {"resourcePackage": {"disabled": False, "items": [
                {"name": "CY19SU12", "path": "BaseThemes/CY19SU12.json", "type": 202}],
                "name": "SharedResources", "type": 2}},
            {"resourcePackage": {"disabled": False, "items": [
                {"name": THEME_FILE, "path": f"RegisteredResources/{THEME_FILE}", "type": 202},
                {"name": BG_IMAGE, "path": f"RegisteredResources/{BG_IMAGE}", "type": 100}],
                "name": "RegisteredResources", "type": 2}}]})
    write_json(OUT / "Report" / "config.json", {
        "version": "5.9",
        "themeCollection": {"baseTheme": {"name": "CY19SU12", "version": "5.3", "type": 2},
                            "customTheme": {"name": THEME_FILE, "version": "1.0", "type": 202}},
        "activeSectionIndex": 0, "defaultDrillFilterOtherVisuals": True,
        "settings": {"useStylableVisualContainerHeader": True, "exportDataMode": 1,
                     "useNewFilterPaneExperience": True, "allowChangeFilterTypes": True}})

    for i, (folder, display) in enumerate(PAGES):
        pdir = OUT / "Report" / "sections" / f"{i:03d}_{folder}"
        write_json(pdir / "section.json", {"displayName": display, "displayOption": 1,
                                           "height": PAGE_H, "name": f"ReportSection{i}", "ordinal": i, "width": PAGE_W})
        page_bg = {
            "objects": {
                "background": [
                    {"properties": {
                        "color": solid(INK),
                        "transparency": "0D",
                        "image": {"image": {
                            "name": BG_IMAGE,
                            "url": {"ResourcePackageItem": {
                                "PackageName": "RegisteredResources",
                                "PackageType": 1,
                                "ItemName": BG_IMAGE}},
                            "scaling": "Fill"}},
                    }}
                ],
                "outspace": [{"properties": {"color": solid("#070C16")}}],
            }
        }
        write_json(pdir / "config.json", page_bg)
        write_json(pdir / "filters.json", [])
        for j, vis in enumerate(page_visuals(i)):
            vname = vis["name"] or f"v{i}{j}"
            vis["config"]["name"] = vname
            base = pdir / "visualContainers" / f"{j:05d}_{vis['config']['singleVisual']['visualType']} ({vname})"
            write_json(base / "visualContainer.json", vis["pos"])
            write_json(base / "config.json", vis["config"])
            write_json(base / "filters.json", [])

    # the project theme and the page background art sit beside the base theme
    reg = OUT / "StaticResources" / "RegisteredResources"
    reg.mkdir(parents=True, exist_ok=True)
    write_json(reg / THEME_FILE, theme_json())
    bg_src = HERE / "assets" / BG_IMAGE
    if not bg_src.exists():
        raise SystemExit(f"missing page background art: {bg_src}")
    shutil.copy(bg_src, reg / BG_IMAGE)

    theme_src = HERE / "assets" / "CY19SU12.json"
    if not theme_src.exists():
        raise SystemExit(f"missing base theme: {theme_src}")
    dst = OUT / "StaticResources" / "SharedResources" / "BaseThemes" / "CY19SU12.json"
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(theme_src, dst)

    print("wrote PbixProj to", OUT)
    print("tables", len(TABLES), "measures", len(MEASURES), "pages", len(PAGES))


if __name__ == "__main__":
    main()
