#!/usr/bin/env python3
"""Structural check of a .pbit the way Power BI Desktop sees it.

    python3 validate_pbit.py path/to/file.pbit

Reports: name collisions (measure vs column, duplicate names), measure references that do not
resolve, visual fields that are not in the model, projections that point nowhere, and
relationships whose key columns do not exist on both sides.
"""
import json
import re
import sys
import zipfile

MEASURE_REF = re.compile(r"\[([^\]]+)\]")
QUALIFIED_REF = re.compile(r"'([^']+)'\[([^\]]+)\]")


def load(path):
    z = zipfile.ZipFile(path)
    model = json.loads(z.read("DataModelSchema").decode("utf-16-le"))["model"]
    layout = json.loads(z.read("Report/Layout").decode("utf-16-le"))
    return model, layout


def model_index(model):
    tables = {}
    for table in model["tables"]:
        columns = {c["name"] for c in table.get("columns", [])}
        measures = {m["name"] for m in table.get("measures", [])}
        tables[table["name"]] = {"columns": columns, "measures": measures}
    return tables


def check_model(model, problems):
    tables = model_index(model)
    for name, spec in tables.items():
        lowered_cols = {c.lower(): c for c in spec["columns"]}
        seen = {}
        for measure in spec["measures"]:
            key = measure.lower()
            if key in lowered_cols:
                problems.append(f"[collision] measure '{name}'[{measure}] has the same name as column "
                                f"'{name}'[{lowered_cols[key]}]")
            if key in seen:
                problems.append(f"[collision] two measures named '{measure}' in '{name}'")
            seen[key] = measure
        seen_cols = {}
        for column in spec["columns"]:
            key = column.lower()
            if key in seen_cols:
                problems.append(f"[collision] two columns named '{column}' in '{name}'")
            seen_cols[key] = column

    # every measure reference resolves
    for table in model["tables"]:
        for measure in table.get("measures", []):
            expr = measure.get("expression", "")
            for qualified_table, column in QUALIFIED_REF.findall(expr):
                if qualified_table not in tables:
                    problems.append(f"[dax] measure '{measure['name']}' references unknown table '{qualified_table}'")
                elif column.lower() not in {c.lower() for c in tables[qualified_table]["columns"]}:
                    problems.append(f"[dax] measure '{measure['name']}' references unknown column "
                                    f"'{qualified_table}'[{column}]")
            for ref in MEASURE_REF.findall(QUALIFIED_REF.sub("", expr)):
                found = any(ref.lower() in {m.lower() for m in spec["measures"]} for spec in tables.values())
                found = found or any(ref.lower() in {c.lower() for c in spec["columns"]} for spec in tables.values())
                if not found:
                    problems.append(f"[dax] measure '{measure['name']}' references unknown field [{ref}]")

    # relationships point at real columns
    for rel in model.get("relationships", []):
        for side in ("from", "to"):
            table_name = rel.get(f"{side}Table")
            column_name = rel.get(f"{side}Column")
            if table_name not in tables:
                problems.append(f"[rel] relationship '{rel.get('name')}' uses unknown table '{table_name}'")
            elif column_name.lower() not in {c.lower() for c in tables[table_name]["columns"]}:
                problems.append(f"[rel] relationship '{rel.get('name')}' uses unknown column "
                                f"'{table_name}'[{column_name}]")
    return tables


ILLEGAL_IN_NAME = set('[]:=,"\'')


def check_structure(model, tables, problems):
    """The other things Power BI refuses at open time."""
    names = {}
    for table in model["tables"]:
        name = table["name"]
        if name.lower() in names:
            problems.append(f"[table] two tables named '{name}'")
        names[name.lower()] = name
        if not table.get("columns"):
            problems.append(f"[table] '{name}' has no columns")
        for field in list(table.get("columns", [])) + list(table.get("measures", [])):
            field_name = field["name"]
            if field_name != field_name.strip():
                problems.append(f"[name] '{name}'[{field_name}] has leading or trailing spaces")
            bad = ILLEGAL_IN_NAME & set(field_name)
            if bad:
                problems.append(f"[name] '{name}'[{field_name}] contains {sorted(bad)}")
        for measure in table.get("measures", []):
            if not str(measure.get("expression", "")).strip():
                problems.append(f"[dax] measure '{name}'[{measure['name']}] has an empty expression")

    types = {}
    for table in model["tables"]:
        for column in table.get("columns", []):
            types[(table["name"], column["name"])] = column.get("dataType")

    for rel in model.get("relationships", []):
        left = (rel.get("fromTable"), rel.get("fromColumn"))
        right = (rel.get("toTable"), rel.get("toColumn"))
        if left[0] not in tables or right[0] not in tables:
            continue
        if left not in types or right not in types:
            continue
        if types[left] != types[right]:
            problems.append(f"[rel] '{rel.get('name')}' joins {left[0]}[{left[1]}] ({types[left]}) to "
                            f"{right[0]}[{right[1]}] ({types[right]}) - data types differ")
        if rel.get("fromTable") == rel.get("toTable"):
            problems.append(f"[rel] '{rel.get('name')}' joins a table to itself")


def check_queries(model, problems):
    """Every table needs a query behind it, or the refresh has nothing to load."""
    for table in model["tables"]:
        partition = table.get("partitions") or []
        source = None
        for part in partition:
            source = part.get("source") or {}
        if not partition:
            problems.append(f"[query] table '{table['name']}' has no partition/source")


def check_report(layout, tables, problems):
    for section in layout["sections"]:
        page = section.get("displayName", section.get("name"))
        for container in section["visualContainers"]:
            config = json.loads(container["config"]) if isinstance(container["config"], str) else container["config"]
            visual = config.get("singleVisual", {})
            vtype = visual.get("visualType", "?")
            proto = visual.get("prototypeQuery") or {}
            aliases = {entry["Name"]: entry["Entity"] for entry in proto.get("From", [])}
            for entity in aliases.values():
                if entity not in tables:
                    problems.append(f"[visual] {page}/{vtype}: unknown table '{entity}'")
            for select in proto.get("Select", []):
                ref = select.get("Column") or select.get("Measure") or select.get("Aggregation")
                if not ref:
                    continue
                source = ref.get("Expression", {}).get("SourceRef", {}).get("Source")
                entity = aliases.get(source, source)
                prop = ref.get("Property")
                if entity not in tables:
                    problems.append(f"[visual] {page}/{vtype}: field '{prop}' on unknown table '{entity}'")
                    continue
                known = {x.lower() for x in tables[entity]["columns"]} | {x.lower() for x in tables[entity]["measures"]}
                if prop.lower() not in known:
                    problems.append(f"[visual] {page}/{vtype}: '{entity}'[{prop}] does not exist in the model")
            for role, entries in (visual.get("projections") or {}).items():
                for entry in entries:
                    query_ref = entry.get("queryRef", "")
                    if "." not in query_ref:
                        continue
                    entity, prop = query_ref.split(".", 1)
                    prop = prop.split(".")[0]
                    if entity not in tables:
                        problems.append(f"[visual] {page}/{vtype}: projection '{query_ref}' on unknown table")
                        continue
                    known = {x.lower() for x in tables[entity]["columns"]} | {x.lower() for x in tables[entity]["measures"]}
                    if prop.lower() not in known:
                        problems.append(f"[visual] {page}/{vtype}: projection '{query_ref}' is not in the model")


def main():
    path = sys.argv[1]
    model, layout = load(path)
    problems = []
    tables = check_model(model, problems)
    check_structure(model, tables, problems)
    check_queries(model, problems)
    check_report(layout, tables, problems)
    print(f"{path}: {len(problems)} problem(s)")
    for item in problems:
        print("  -", item)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
