"""Build an editable Power BI Project with an embedded synthetic snapshot."""
import argparse
import base64
import csv
from datetime import date
import hashlib
import json
from pathlib import Path
import zlib

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = "https://developer.microsoft.com/json-schemas/fabric"
REPORT = SCHEMA + "/item/report/definition"
NAME = "PeepsIQ"
INK, MUTED, ACCENT, CANVAS, SURFACE = "#F0F1E9", "#BEC7BA", "#D8EF98", "#101310", "#181D17"

def write(path, document):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(document, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

def records(path):
    with (ROOT / path).open(newline="", encoding="utf-8") as source:
        return list(csv.DictReader(source))

def uid(text):
    return hashlib.sha256(text.encode()).hexdigest()[:20]

def column_names(names):
    return [item if isinstance(item, tuple) else (item, "string") for item in names]

def table(name, columns, rows, hidden=False):
    columns = column_names(columns)
    raw = json.dumps(rows, ensure_ascii=False, separators=(",", ":")).encode()
    compressor = zlib.compressobj(level=9, wbits=-15)
    payload = base64.b64encode(compressor.compress(raw) + compressor.flush()).decode()
    types = {"string": "type text", "int64": "Int64.Type", "double": "type number"}
    names = json.dumps([item[0] for item in columns], ensure_ascii=False).replace("[","{").replace("]","}")
    mapping = ", ".join(f'{{"{field}", {types[kind]}}}' for field, kind in columns)
    chunks = [payload[i:i+8000] for i in range(0, len(payload), 8000)]
    source = ["let", "    Encoded = Text.Combine({"]
    source.extend('        "' + chunk + '"' + ("," if i+1<len(chunks) else "") for i,chunk in enumerate(chunks))
    source += [
        "    }),",
        '    Rows = Json.Document(Binary.Decompress(Binary.FromText(Encoded, BinaryEncoding.Base64), Compression.Deflate)),',
        f"    Data = Table.FromRows(Rows, {names}),",
        f'    Typed = Table.TransformColumnTypes(Data, {{{mapping}}}, "en-US")',
        "in", "    Typed",
    ]
    return {
        "name": name,
        "isHidden": hidden,
        "columns": [{"name": field, "sourceColumn": field, "dataType": kind, "summarizeBy": "none",
                     **({"isHidden": True} if field.endswith("Key") else {})} for field,kind in columns],
        "partitions": [{"name": name, "mode": "import", "source": {"type": "m", "expression": source}}],
    }

def model():
    snapshot = records("bi/monthly-kpis.csv")
    employees = records("data/employee.csv")
    departments = records("data/departments.csv")
    candidates = records("data/candidate.csv")
    requisitions = records("data/requisition.csv")
    attendance = records("data/attendance.csv")
    reviews = records("data/review.csv")
    periods = sorted({r["month"] for r in snapshot})
    month_rows = [[month, month[:4]+" Q"+str((int(month[5:])-1)//3+1)] for month in periods]
    int_fields = {
        "active":"Active", "opening":"Opening", "hires":"Hires", "exits":"Exits", "payroll":"Payroll",
        "budget":"Budget", "absent":"Absent", "scheduled":"Scheduled", "overtime":"Overtime",
    }
    def snapshot_row(row):
        month = row["month"]
        department = int(row["department_id"])
        end = next((m+"-01" for m in periods if m>month),"2026-11-27")
        retained = sum(
            (department==0 or int(e["department"])==department)
            and e["joined"]<month+"-01" and (not e["exited"] or e["exited"]>=end)
            for e in employees
        )
        return [month, *[int(row[key]) for key in int_fields],retained]
    shared = ["Month Key", *[(label,"int64") for label in int_fields.values()],("Retained","int64")]
    tables = [
        table("Month", ["Month","Quarter"], month_rows),
        table("Department", [("Department Key","int64"),"Department","Cost Centre"], [[int(r["id"]),r["name"],r["cost_centre"]] for r in departments]),
        table("Workforce Snapshot", [("Department Key","int64"),*shared], [[int(r["department_id"]),*snapshot_row(r)] for r in snapshot if r["department_id"]!="0"], True),
        table("Company Snapshot", shared, [snapshot_row(r) for r in snapshot if r["department_id"]=="0"], True),
        table("Employee", ["Employee Key",("Department Key","int64"),"Job Title","Location","Contract","Exit Type","Exit Month Key"],
              [[r["id"],int(r["department"]),r["title"],r["location"],r["contract"],r["exit_type"] or None,r["exited"][:7] or None] for r in employees]),
        table("Requisition", [("Requisition Key","int64"),("Department Key","int64"),"Requisition","Status"],
              [[int(r["id"]),int(r["department"]),r["title"]+" / "+r["id"],r["status"]] for r in requisitions]),
        table("Candidate", [("Candidate Key","int64"),("Requisition Key","int64"),"Month Key","Source","Stage",("Cost","int64"),("Days to Hire","int64")],
              [[int(r["id"]),int(r["req"]),r["applied"][:7],r["source"],r["stage"],int(r["cost"] or "0"),
                (date.fromisoformat(r["hired"])-date.fromisoformat(r["applied"])).days if r["hired"] else None] for r in candidates]),
        table("Attendance", ["Employee Key","Month Key",("Scheduled Days","int64"),("Absent Days","int64"),("Overtime","int64")],
              [[r["employee"],r["month"],int(r["scheduled"]),int(r["absent"]),int(r["overtime"])] for r in attendance], True),
        table("Review", ["Employee Key","Month Key",("Rating","double"),("Goals","double"),"Training"],
              [[r["employee"],r["month"],float(r["rating"]),float(r["goals"]),r["training"]] for r in reviews], True),
        table("Metrics", ["Measure Group"], [["PeepsIQ"]]),
    ]
    tables[-1]["columns"][0]["isHidden"] = True
    relationships = []
    for child,key,parent,pkey in [
        ("Workforce Snapshot","Department Key","Department","Department Key"),
        ("Employee","Department Key","Department","Department Key"),
        ("Requisition","Department Key","Department","Department Key"),
        ("Candidate","Requisition Key","Requisition","Requisition Key"),
        ("Attendance","Employee Key","Employee","Employee Key"),
        ("Review","Employee Key","Employee","Employee Key"),
        *((t,"Month Key","Month","Month") for t in ("Workforce Snapshot","Company Snapshot","Candidate","Attendance","Review")),
    ]:
        relationships.append({"name":uid(f"{child}.{key}"),"fromTable":child,"fromColumn":key,
                              "toTable":parent,"toColumn":pkey,"crossFilteringBehavior":"oneDirection"})
    tables[-1]["measures"] = measures()
    return {"name":NAME,"compatibilityLevel":1567,"model":{"culture":"en-US","defaultPowerBIDataSourceVersion":"powerBI_V3",
             "tables":tables,"relationships":relationships}}

def measures():
    result = []
    count, pct, currency, decimal = "#,0", "0.0%", '"INR " #,0', "0.0"
    def add(name, expression, fmt=count, description="", folder="Executive"):
        result.append(dict(name=name,expression=expression,formatString=fmt,description=description,displayFolder=folder))
    for key in ("Active","Opening","Hires","Exits","Retained","Payroll","Budget","Absent","Scheduled","Overtime"):
        add("Snapshot "+key,
            f'VAR P = MAX(\'Month\'[Month]) RETURN CALCULATE(IF(ISFILTERED(\'Department\'), SUM(\'Workforce Snapshot\'[{key}]), SUM(\'Company Snapshot\'[{key}])), KEEPFILTERS(\'Month\'[Month] = P))',
            currency if key in {"Payroll","Budget"} else count,
            "Latest visible month. Uses the company snapshot when no department filter applies.", "Snapshot")
    add("Headcount","[Snapshot Active]",description="Employees active at the end of the selected reporting month.")
    add("Hires","[Snapshot Hires]")
    add("Exits","[Snapshot Exits]")
    add("Turnover","DIVIDE([Exits], DIVIDE([Snapshot Opening] + [Headcount], 2))",pct,"Exits divided by average opening and closing headcount.")
    add("Retention","DIVIDE([Snapshot Retained], [Snapshot Opening])",pct,"Opening employees who remained active divided by the opening cohort.")
    add("Payroll","[Snapshot Payroll]",currency, "Monthly normalized salary in INR, using the source snapshot calculation.","Compensation")
    add("Payroll Budget","[Snapshot Budget]",currency,folder="Compensation")
    add("Payroll Variance","[Payroll] - [Payroll Budget]",currency,"Payroll minus budget. Positive variance is overspend.","Compensation")
    add("Absence Rate","DIVIDE([Snapshot Absent], [Snapshot Scheduled])",pct,"Absent days divided by scheduled days in the latest visible month.","Compensation")
    add("Overtime Hours","SUM('Attendance'[Overtime])",count,folder="Compensation")
    add("Prior Month Headcount",'''VAR P = MAX('Month'[Month])
VAR PriorMonth = FORMAT(EDATE(DATE(VALUE(LEFT(P,4)),VALUE(RIGHT(P,2)),1),-1),"yyyy-MM")
RETURN CALCULATE([Headcount], REMOVEFILTERS('Month'), 'Month'[Month] = PriorMonth)''')
    add("Headcount MoM","IF(NOT ISBLANK([Prior Month Headcount]), [Headcount] - [Prior Month Headcount])",description="Headcount change from the preceding calendar month.")
    add("Applications","COUNTROWS('Candidate')",folder="Recruiting")
    add("Candidate Hires","COUNT('Candidate'[Days to Hire])",folder="Recruiting")
    add("Recruiting Conversion","DIVIDE([Candidate Hires], [Applications])",pct,"Share of application-cohort candidates with a recorded hire.","Recruiting")
    add("Time to Hire","AVERAGE('Candidate'[Days to Hire])",decimal,"Mean days from application to hire. Unfilled applications are excluded.","Recruiting")
    add("Recruiting Spend","SUM('Candidate'[Cost])",currency,folder="Recruiting")
    add("Departures by Type",'''CALCULATE(COUNTROWS('Employee'), TREATAS(VALUES('Month'[Month]),'Employee'[Exit Month Key]), KEEPFILTERS('Employee'[Exit Type] <> BLANK()))''',folder="Workforce")
    add("Review Count","COUNTROWS('Review')",folder="Performance")
    add("Average Rating","AVERAGE('Review'[Rating])",decimal,folder="Performance")
    add("Goal Completion","DIVIDE(AVERAGE('Review'[Goals]),100)",pct,folder="Performance")
    add("Training Completion",'''DIVIDE(CALCULATE([Review Count], 'Review'[Training] = "Complete"), [Review Count])''',pct,folder="Performance")
    add("KPI Context",''' "Latest displayed month: " & MAX('Month'[Month]) & " | Change vs prior month: " & IF(ISBLANK([Headcount MoM]), "n/a", FORMAT([Headcount MoM], "+0;-0;0")) ''',"General","Updates with period and department selections.")
    return result

def field(table_name, name, kind="Column"):
    return {kind:{"Expression":{"SourceRef":{"Entity":table_name}},"Property":name}}

def measure(name):
    return field("Metrics",name,"Measure")

def projection(value):
    binding = next(iter(value.values()))
    entity = binding["Expression"]["SourceRef"]["Entity"]
    name = binding["Property"]
    return {"field":value,"queryRef":f"{entity}.{name}","nativeQueryRef":name,"active":True}

def literal(value):
    if isinstance(value,str):
        value = "'" + value.replace("'", "''") + "'"
    elif isinstance(value,bool):
        value = str(value).lower()
    else:
        value = str(value)+"D"
    return {"expr":{"Literal":{"Value":value}}}

def fill(hex_color):
    return {"solid":{"color":literal(hex_color)}}

def properties(**values):
    return [{"properties":values}]

class Page:
    """Collect visual containers, bindings and interactions for one page."""
    def __init__(self, root, title, deck, key=None):
        self.name = uid(key or title)
        self.path = root / self.name
        self.index = 0
        self.document = {"$schema":REPORT+"/page/2.1.0/schema.json",
                         "name":self.name,"displayName":title,"displayOption":"FitToPage","height":800,"width":1440,
                         "objects":{"background":properties(color=fill(CANVAS),transparency=literal(0))}}
        self.text("PEEPSIQ / WORKFORCE INTELLIGENCE", 25, 14, 1300, 25, "10pt", ACCENT)
        self.text(title, 25, 40, 1360, 45, "26pt", INK)
        self.text(deck, 25, 86, 1360, 33, "11pt", MUTED)

    def visual(self, kind, box, bindings=None, title=None, sort=None, objects=None, no_surface=False):
        self.index += 1
        ident = uid(f"{self.name}:{self.index}")
        x,y,w,h = box
        visual = {"visualType":kind,"drillFilterOtherVisuals":True}
        if bindings:
            visual["query"] = {"queryState":{role:{"projections":[projection(v) for v in values]} for role,values in bindings.items()}}
            if sort:
                visual["query"]["sortDefinition"] = {"sort":[{"field":sort,"direction":"Ascending"}],"isDefaultSort":False}
        if objects:
            visual["objects"] = objects
        chrome = {"background":properties(show=literal(not no_surface),color=fill(SURFACE),transparency=literal(0))}
        if title:
            chrome["title"] = properties(show=literal(True),text=literal(title),fontColor=fill(INK),fontSize=literal(13))
        visual["visualContainerObjects"] = chrome
        doc = {"$schema":REPORT+"/visualContainer/2.7.0/schema.json","name":ident,
               "position":{"x":x,"y":y,"z":self.index*100,"width":w,"height":h,"tabOrder":self.index*100},"visual":visual}
        write(self.path/"visuals"/ident/"visual.json",doc)
        return ident

    def text(self,value,x,y,w,h,size,color):
        return self.visual("textbox",(x,y,w,h),objects={"general":properties(paragraphs=[{
            "textRuns":[{"value":value,"textStyle":{"fontFamily":"Segoe UI","fontSize":size,"color":color}}]
        }])},no_surface=True)

    def filters(self, department=True, extra=None):
        selectors = [("Period",field("Month","Month"))]
        if department:
            selectors.append(("Department",field("Department","Department")))
        if extra:
            selectors.append(extra)
        for i,(label,value) in enumerate(selectors):
            self.visual("slicer",(25+268*i,127,252,65),{"Values":[value]},label,
                        objects={"data":properties(mode=literal("Dropdown"))})

    def cards(self, labels):
        count = len(labels)
        width = (1390-(count-1)*14)//count
        for i,label in enumerate(labels):
            self.visual("card",(25+i*(width+14),208,width,111),{"Values":[measure(label)]},label,
                        objects={"categoryLabels":properties(show=literal(False))})

    def chart(self, kind, title, box, category, values, tips=(), time=False):
        bindings = {"Category":[category],"Y":[measure(n) for n in values]}
        if tips:
            bindings["Tooltips"] = [measure(n) for n in tips]
        return self.visual(kind,box,bindings,title,sort=category if time else None)

    def detail(self,title,box,values):
        return self.visual("tableEx",box,{"Values":values},title)

    def cross_filter(self,source,target):
        self.document.setdefault("visualInteractions",[]).append({"source":source,"target":target,"type":"DataFilter"})

    def drillthrough(self, binding):
        name = "Filter"+uid(self.name)
        self.document["visibility"] = "HiddenInViewMode"
        self.document["filterConfig"] = {"filters":[{"name":name,"field":binding,"type":"Categorical","howCreated":"Drillthrough"}]}
        self.document["pageBinding"] = {"name":"Pod","type":"Drillthrough","parameters":[
            {"name":"Param_"+name,"boundFilter":name,"fieldExpr":binding}]}

    def save(self):
        write(self.path/"page.json",self.document)
        return self.name

def report_pages(root):
    month,dept = field("Month","Month"),field("Department","Department")
    L,R = (25,335,797,425),(838,335,577,425)
    pages = []
    p = Page(root,"Executive HR Overview","Synthetic snapshot through November 2026. KPI cards use the latest visible month.")
    p.filters()
    p.visual("card",(575,127,840,65),{"Values":[measure("KPI Context")]},
             objects={"categoryLabels":properties(show=literal(False)),"labels":properties(fontSize=literal(14))})
    p.cards(["Headcount","Hires","Exits","Turnover","Retention","Payroll Variance"])
    trend = p.chart("lineChart","Headcount and prior-month comparison",L,month,("Headcount","Prior Month Headcount"),("Headcount MoM","Turnover"),True)
    detail = p.detail("Department scorecard · drill through on a department",R,[dept,*map(measure,("Headcount","Turnover","Retention","Payroll Variance"))])
    p.cross_filter(trend,detail)
    pages.append(p.save())

    p = Page(root,"Recruitment and Talent Acquisition","Application cohorts by the month each candidate applied. Stage charts show the recorded snapshot status.")
    p.filters(extra=("Application source",field("Candidate","Source")))
    p.cards(["Applications","Candidate Hires","Recruiting Conversion","Time to Hire","Recruiting Spend"])
    source = p.chart("columnChart","Applications by source",(25,335,716,235),field("Candidate","Source"),("Applications",),("Recruiting Conversion","Time to Hire"))
    stage = p.chart("columnChart","Candidates by recorded stage",(25,585,716,175),field("Candidate","Stage"),("Applications",),("Candidate Hires",))
    detail = p.detail("Requisition performance",(758,335,657,425),[field("Requisition","Requisition"),*map(measure,("Applications","Candidate Hires","Recruiting Conversion","Time to Hire"))])
    p.cross_filter(source,detail)
    p.cross_filter(stage,detail)
    pages.append(p.save())

    p = Page(root,"Workforce and Attrition Intelligence","Compare monthly headcount, then inspect department exits and recorded departure types.")
    p.filters()
    p.cards(["Headcount","Headcount MoM","Exits","Turnover","Retention"])
    p.chart("lineChart","Headcount by month",L,month,("Headcount","Prior Month Headcount"),("Headcount MoM","Exits","Turnover"),True)
    detail = p.detail("Department exits and retention",(838,335,577,219),[dept,*map(measure,("Headcount","Exits","Turnover","Retention"))])
    depart = p.chart("barChart","Departures by exit type",(838,569,577,191),field("Employee","Exit Type"),("Departures by Type",),("Departures by Type",))
    p.cross_filter(detail,depart)
    pages.append(p.save())

    p = Page(root,"Compensation and Attendance","Payroll values are synthetic INR. Positive variance means payroll is above the allocated budget.")
    p.filters()
    p.cards(["Payroll","Payroll Budget","Payroll Variance","Absence Rate","Overtime Hours"])
    p.chart("columnChart","Department payroll vs budget",L,dept,("Payroll","Payroll Budget"),("Payroll Variance","Absence Rate"))
    trend = p.chart("lineChart","Attendance trend",(838,335,577,208),month,("Absence Rate",),("Overtime Hours",),True)
    detail = p.detail("Attendance and payroll detail",(838,558,577,202),[dept,*map(measure,("Payroll Variance","Absence Rate","Overtime Hours"))])
    p.cross_filter(trend,detail)
    pages.append(p.save())

    p = Page(root,"Performance and Employee Engagement","Review outcomes by reporting quarter and department. Rates use submitted reviews as the denominator.")
    p.filters(extra=("Quarter",field("Month","Quarter")))
    p.cards(["Review Count","Average Rating","Goal Completion","Training Completion"])
    quality = p.chart("columnChart","Average review rating by department",L,dept,("Average Rating",),("Review Count","Goal Completion","Training Completion"))
    trend = p.chart("lineChart","Goals and training by quarter",(838,335,577,208),field("Month","Quarter"),("Goal Completion","Training Completion"),("Review Count",),True)
    detail = p.detail("Department review outcomes",(838,558,577,202),[dept,*map(measure,("Review Count","Average Rating","Goal Completion","Training Completion"))])
    p.cross_filter(quality,detail)
    p.cross_filter(trend,detail)
    pages.append(p.save())

    p = Page(root,"Department Detail","Drill-through from a department row or bar. Use the report page tabs or Power BI Back to return.")
    p.drillthrough(dept)
    p.filters(department=False)
    p.cards(["Headcount","Hires","Exits","Turnover","Payroll Variance"])
    p.chart("lineChart","Department headcount history",L,month,("Headcount","Prior Month Headcount"),("Headcount MoM","Retention"),True)
    p.detail("Role and location profile",R,[field("Employee","Job Title"),field("Employee","Location"),field("Employee","Contract")])
    pages.append(p.save())
    return pages

def build(target):
    report_folder = target/(NAME+".Report")
    semantic_folder = target/(NAME+".SemanticModel")
    definition = report_folder/"definition"
    write(target/(NAME+".pbip"),{"$schema":SCHEMA+"/pbip/pbipProperties/1.0.0/schema.json",
          "version":"1.0","artifacts":[{"report":{"path":NAME+".Report"}}],"settings":{"enableAutoRecovery":True}})
    write(report_folder/"definition.pbir",{"$schema":SCHEMA+"/item/report/definitionProperties/2.0.0/schema.json",
          "version":"4.0","datasetReference":{"byPath":{"path":"../"+NAME+".SemanticModel"}}})
    write(semantic_folder/"definition.pbism",{"$schema":SCHEMA+"/item/semanticModel/definitionProperties/1.0.0/schema.json",
          "version":"1.0","settings":{"qnaEnabled":False}})
    write(semantic_folder/"model.bim",model())
    write(definition/"version.json",{"$schema":REPORT+"/versionMetadata/1.0.0/schema.json","version":"2.0.0"})
    base_version = {"visual":"1.8.95","report":"2.0.95","page":"1.3.95"}
    custom_version = {"visual":"2.1.0","report":"2.1.0","page":"2.0.0"}
    theme_name = "PeepsIQ-Dark.json"
    write(definition/"report.json",{
        "$schema":REPORT+"/report/3.0.0/schema.json",
        "themeCollection":{
            "baseTheme":{"name":"CY24SU10","reportVersionAtImport":base_version,"type":"SharedResources"},
            "customTheme":{"name":theme_name,"reportVersionAtImport":custom_version,"type":"RegisteredResources"},
        },
        "resourcePackages":[
            {"name":"SharedResources","type":"SharedResources","items":[{"name":"CY24SU10","path":"BaseThemes/CY24SU10.json","type":"BaseTheme"}]},
            {"name":"RegisteredResources","type":"RegisteredResources","items":[{"name":theme_name,"path":theme_name,"type":"CustomTheme"}]},
        ],
        "settings":{"defaultDrillFilterOtherVisuals":True,"useEnhancedTooltips":True,"exportDataMode":"AllowSummarized"},
    })
    write(report_folder/"StaticResources"/"RegisteredResources"/theme_name,{
        "name":"PeepsIQ Dark","background":CANVAS,"foreground":INK,"tableAccent":ACCENT,
        "dataColors":[ACCENT,"#8AB7A6","#DBAC8C","#90A8D1","#BBA1CD","#D1B86F"],
        "textClasses":{
            "label":{"fontFace":"Segoe UI","color":MUTED,"fontSize":11},
            "title":{"fontFace":"Segoe UI Semibold","color":INK,"fontSize":13},
            "callout":{"fontFace":"Segoe UI Semibold","color":INK,"fontSize":24},
            "header":{"fontFace":"Segoe UI Semibold","color":INK,"fontSize":12},
        },
        "good":ACCENT,"neutral":"#D1B86F","bad":"#DBAC8C",
    })
    order = report_pages(definition/"pages")
    write(definition/"pages"/"pages.json",{"$schema":REPORT+"/pagesMetadata/1.0.0/schema.json","pageOrder":order,"activePageName":order[0]})

if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--output",type=Path,default=ROOT/"bi"/"power-bi")
    build(cli.parse_args().output)
