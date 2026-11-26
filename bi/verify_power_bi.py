"""Verify PBIR schemas, model bindings and representative reconciliation values."""
import argparse
import base64
from concurrent.futures import ThreadPoolExecutor
from fractions import Fraction
from functools import lru_cache
import json
from pathlib import Path
import re
from urllib.request import urlopen
import zlib

from build_power_bi import NAME, ROOT, records

def read(path):
    return json.loads(path.read_text(encoding="utf-8"))

def payload(table):
    m = "\n".join(table["partitions"][0]["source"]["expression"])
    data = m.split("Encoded = Text.Combine({",1)[1].split("}),",1)[0]
    compressed = base64.b64decode("".join(re.findall(r'"([A-Za-z0-9+/=]+)"',data)),validate=True)
    return json.loads(zlib.decompress(compressed,-15))

def scan(value, catalog, found):
    if isinstance(value,dict):
        for key,child in value.items():
            if key in {"Column","Measure"} and isinstance(child,dict) and "Property" in child:
                entity = child["Expression"]["SourceRef"]["Entity"]
                assert child["Property"] in catalog[entity][key], (entity,key,child["Property"])
                found.append((entity,child["Property"]))
            scan(child,catalog,found)
    elif isinstance(value,list):
        for child in value:
            scan(child,catalog,found)

def validate_schemas(documents):
    from jsonschema import validators
    from referencing import Registry, Resource
    from referencing.jsonschema import DRAFT7
    @lru_cache(maxsize=None)
    def fetch(uri):
        if not uri.startswith("https://developer.microsoft.com/json-schemas/fabric/"):
            raise ValueError("Unrecognized schema endpoint: " + uri)
        with urlopen(uri,timeout=20) as response:
            return Resource.from_contents(json.load(response),default_specification=DRAFT7)
    uris = sorted({item["$schema"] for item in documents})
    with ThreadPoolExecutor(max_workers=8) as pool:
        schemas = dict(zip(uris,pool.map(fetch,uris)))
    registry = Registry(retrieve=fetch).with_resources(schemas.items())
    for item in documents:
        schema = schemas[item["$schema"]].contents
        validator = validators.validator_for(schema)
        validator(schema,registry=registry).validate(item)
    return len(documents)

def verify(project, schema=False):
    report = project/(NAME+".Report")
    semantic = project/(NAME+".SemanticModel")
    shortcut = read(project/(NAME+".pbip"))
    assert (project/shortcut["artifacts"][0]["report"]["path"]).resolve()==report.resolve()
    connection = read(report/"definition.pbir")
    assert (report/connection["datasetReference"]["byPath"]["path"]).resolve()==semantic.resolve()
    model = read(semantic/"model.bim")["model"]
    tables = {t["name"]:t for t in model["tables"]}
    rows = {name:payload(t) for name,t in tables.items()}
    catalog = {name:{key:{x["name"] for x in table.get(collection,[])}
                   for key,collection in [("Column","columns"),("Measure","measures")]}
               for name,table in tables.items()}
    def column(t,c):
        position = next(i for i,field in enumerate(tables[t]["columns"]) if field["name"]==c)
        return [r[position] for r in rows[t]]
    assert all(all(len(row)==len(tables[name]["columns"]) for row in values) for name,values in rows.items())
    for rel in model["relationships"]:
        parent = column(rel["toTable"],rel["toColumn"])
        child = column(rel["fromTable"],rel["fromColumn"])
        assert len(parent)==len(set(parent)) and set(child)<=set(parent),rel
    directory = report/"definition"/"pages"
    order = read(directory/"pages.json")["pageOrder"]
    assert len(order)==6 and len(set(order))==6
    found = []
    count = 0
    for ident in order:
        page = read(directory/ident/"page.json")
        assert page["name"]==ident
        visuals = {}
        for path in (directory/ident/"visuals").glob("*/visual.json"):
            visual = read(path)
            assert path.parent.name==visual["name"]
            box = visual["position"]
            assert 0<=box["x"]<box["x"]+box["width"]<=page["width"]
            assert 0<=box["y"]<box["y"]+box["height"]<=page["height"]
            scan(visual,catalog,found)
            visuals[visual["name"]] = visual
        for link in page.get("visualInteractions",[]):
            assert link["source"] in visuals and link["target"] in visuals
        if binding := page.get("pageBinding"):
            target = binding["parameters"][0]
            match = next(f for f in page["filterConfig"]["filters"] if f["name"]==target["boundFilter"])
            assert match["field"]==target["fieldExpr"] and match["howCreated"]=="Drillthrough"
            scan(target["fieldExpr"],catalog,found)
        count += len(visuals)
    source = next(r for r in records("bi/monthly-kpis.csv") if r["department_id"]=="0" and r["month"]=="2026-11")
    items = dict(zip([c["name"] for c in tables["Company Snapshot"]["columns"]], rows["Company Snapshot"][-1]))
    assert items["Month Key"]=="2026-11"
    assert (items["Active"],items["Hires"],items["Exits"],items["Payroll"],items["Payroll"]-items["Budget"])==(519,0,6,49735000,810000)
    turnover = Fraction(200*items["Exits"], items["Opening"]+items["Active"])
    absence = Fraction(100*items["Absent"],items["Scheduled"])
    retention = Fraction(100*items["Retained"],items["Opening"])
    assert [round(float(v),1) for v in (turnover,absence,retention)]==[float(source[key]) for key in ("turnover","absence","retention")]
    assert len(rows["Employee"])==600 and len(rows["Candidate"])==1500
    from openpyxl import load_workbook
    with (ROOT/"docs"/"PeepsIQ-HR-MIS.xlsx").open("rb") as stream:
        workbook = load_workbook(stream,read_only=True,data_only=True)
        cells = list(workbook["Executive MIS"].iter_rows(min_row=8,max_row=16,min_col=2,max_col=2,values_only=True))
        workbook.close()
    assert [r[0] for r in cells]==[519,0,6,1.1,98.9,1.7,None,49735000,810000]
    result = {
        "pages":len(order),"visuals":count,"field_projections":len(found),"relationships":len(model["relationships"]),
        "november_2026":{"headcount":519,"hires":0,"exits":6,"turnover_percent":1.1,
          "absence_percent":1.7,"retention_percent":98.9,"payroll_inr":49735000,"variance_inr":810000},
    }
    if schema:
        documents = [doc for path in project.rglob("*") if path.is_file() and path.suffix in {".json",".pbip",".pbir",".pbism"}
                     if "$schema" in (doc:=read(path))]
        result["schema_validated_documents"] = validate_schemas(documents)
    return result

if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--project",type=Path,default=ROOT/"bi"/"power-bi")
    cli.add_argument("--schemas",action="store_true")
    args = cli.parse_args()
    print(json.dumps(verify(args.project,args.schemas),indent=2))
