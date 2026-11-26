"""PeepsIQ API and first-party demo workspace."""
import csv
import hmac
import time
import io
import json
import os
import re
import sqlite3
import secrets
from contextlib import contextmanager
from contextvars import ContextVar
from tempfile import TemporaryDirectory
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.concurrency import run_in_threadpool

from hosted import BlobSnapshots, Conflict, StorageError, WORKSPACE_AGE
from openpyxl import load_workbook

from seed import AS_OF, ROOT, connect, initialize

HOSTED = os.getenv('PEEPSIQ_HOSTED') == '1'
HOSTED_SEED = TemporaryDirectory(prefix='peepsiq-seed-') if HOSTED else None
DB = Path(HOSTED_SEED.name)/'seed.sqlite' if HOSTED else Path(os.getenv('PEEPSIQ_DB', ROOT/'peepsiq.sqlite'))
initialize(DB)
SNAPSHOTS = BlobSnapshots(os.environ['BLOB_READ_WRITE_TOKEN']) if HOSTED else None
workspace_db = ContextVar('workspace_db', default=None)

@contextmanager
def database():
    db = connect(workspace_db.get() or DB)
    try:
        with db:
            yield db
    finally:
        db.close()

SESSION_KEY = os.environ['PEEPSIQ_SESSION_KEY'].encode() if 'PEEPSIQ_SESSION_KEY' in os.environ else os.urandom(32)
app = FastAPI(title='PeepsIQ', version='1.0.0')
app.mount('/assets', StaticFiles(directory=ROOT/'web'), name='assets')
ROLES = {'hr':'E0005','hrit':'E0009','manager':'E0001','employee':'E0011'}
STAGES = ['Applied','Screening','Shortlisted','Interview','Offer','Hired']
APPROVERS = {'manager','hr','hrit'}
AS_OF_DAY = date.fromisoformat(AS_OF)
FACT_TABLES = {'attendance','review'}

def fail(message, status=422):
    raise HTTPException(status, message)

def rows(db, sql, params=()):
    return [dict(row) for row in db.execute(sql,params)]

def one(db, sql, params=()):
    result=db.execute(sql,params).fetchone()
    if result is None:
        fail('Record not found.',404)
    return dict(result)

def value(db, sql, params=()):
    return db.execute(sql,params).fetchone()[0]

def signature(message):
    return hmac.digest(SESSION_KEY,message.encode(),'sha256').hex()

def demo_workspace(request):
    token = request.cookies.get('peepsiq_workspace','')
    identity, _, proof = token.partition('.')
    if re.fullmatch(r'[a-f0-9]{32}', identity) and hmac.compare_digest(signature('workspace:' + identity), proof):
        return identity
    return None

@app.middleware('http')
async def hosted_workspace(request, call_next):
    path = request.url.path
    if not HOSTED or not path.startswith('/api/') or path in {'/api/session','/api/demo-preview'} or not request.cookies.get('peepsiq'):
        return await call_next(request)
    identity = demo_workspace(request)
    if not identity:
        return JSONResponse({'detail':'Choose a demo role to reopen your workspace.'},status_code=401)
    pathname = f'demo-v1/{identity}.sqlite.gz'
    try:
        actor(request)
        payload, tag = await run_in_threadpool(SNAPSHOTS.fetch, pathname)
        if payload is None and request.method == 'GET':
            response = await call_next(request)
        else:
            with TemporaryDirectory(prefix='peepsiq-workspace-') as directory:
                filename = Path(directory)/'workspace.sqlite'
                filename.write_bytes(payload if payload is not None else DB.read_bytes())
                epoch = workspace_db.set(filename)
                try:
                    response = await call_next(request)
                    if request.method == 'POST' and response.status_code < 300:
                        content = filename.read_bytes()
                        if content != (payload if payload is not None else DB.read_bytes()):
                            await run_in_threadpool(SNAPSHOTS.save, pathname, content, tag)
                finally:
                    workspace_db.reset(epoch)
        response.headers['Cache-Control'] = 'private, no-store'
        return response
    except HTTPException as error:
        return JSONResponse({'detail':error.detail},status_code=error.status_code)
    except Conflict as error:
        return JSONResponse({'detail':str(error)},status_code=409)
    except StorageError:
        return JSONResponse({'detail':'Demo storage is temporarily unavailable. Please retry.'},status_code=503)

def actor(request, allowed=ROLES):
    token=request.cookies.get('peepsiq','')
    try:
        role,deadline,proof=token.split('.')
        message=f'{role}.{deadline}'
        if not hmac.compare_digest(signature(message),proof) or int(deadline)<time.time():
            raise ValueError
    except ValueError:
        fail('Choose a demo role to continue.',401)
    if role not in allowed:
        fail('This role cannot access that operation.',403)
    return role

def scope(role, alias='e'):
    if role=='employee':
        return f'{alias}.id = ?', [ROLES[role]]
    if role=='manager':
        return f'({alias}.manager = ? OR {alias}.id = ?)', [ROLES[role]]*2
    return '1=1', []

def numeric(raw, minimum=0, maximum=100000000):
    try:
        answer=int(str(raw))
    except (TypeError,ValueError):
        fail('Enter a whole number.')
    if not minimum<=answer<=maximum:
        fail(f'Enter a number from {minimum} to {maximum}.')
    return answer

def date_value(raw):
    if isinstance(raw,datetime):
        return raw.date().isoformat()
    for fmt in ('%Y-%m-%d','%d/%m/%Y','%Y-%m-%d %H:%M:%S'):
        try:
            return datetime.strptime(str(raw),fmt).date().isoformat()
        except ValueError:
            pass
    fail('Use YYYY-MM-DD or DD/MM/YYYY for dates.')

def clean(raw, field, maxlen=180):
    answer=str(raw or '').strip()
    if not 1<=len(answer)<=maxlen:
        fail(f'{field} must have 1–{maxlen} characters.')
    return answer

def clock():
    return datetime.now(timezone.utc).isoformat(timespec='seconds')

def audit(db, role, action, target):
    db.execute('INSERT INTO audit(actor,action,target,at) VALUES(?,?,?,?)',(role,action,str(target),clock()))

def rate(n,d):
    return round(100*n/d,1) if d else None

def metrics(db, end, dept=0):
    month=end[:7]
    first=month+'-01'
    dep=' AND e.department=?' if dept else ''
    ds=[dept] if dept else []
    current=value(db,'SELECT COUNT(*) FROM employee e WHERE e.joined<=? AND (e.exited IS NULL OR e.exited>?)'+dep,[end,end]+ds)
    opening=value(db,'SELECT COUNT(*) FROM employee e WHERE e.joined<? AND (e.exited IS NULL OR e.exited>=?)'+dep,[first,first]+ds)
    retained=value(db,'SELECT COUNT(*) FROM employee e WHERE e.joined<? AND (e.exited IS NULL OR e.exited>?)'+dep,[first,end]+ds)
    hires=value(db,'SELECT COUNT(*) FROM employee e WHERE e.joined BETWEEN ? AND ?'+dep,[first,end]+ds)
    exits=value(db,'SELECT COUNT(*) FROM employee e WHERE e.exited BETWEEN ? AND ?'+dep,[first,end]+ds)
    stats=one(db,'SELECT ROUND(AVG(julianday(?) - julianday(e.joined))/365.25,1) tenure, ROUND(AVG(e.satisfaction),2) satisfaction, COALESCE(SUM(e.annual_ctc)/12,0) payroll FROM employee e WHERE e.joined<=? AND (e.exited IS NULL OR e.exited>?)'+dep,[end,end,end]+ds)
    budget=value(db,'SELECT SUM(budget) FROM departments'+(' WHERE id=?' if dept else ''),ds) or 0
    att=one(db,'SELECT COALESCE(SUM(a.absent),0) absent,COALESCE(SUM(a.scheduled),0) scheduled,COALESCE(SUM(a.overtime),0) overtime FROM attendance a JOIN employee e ON e.id=a.employee WHERE a.month=?'+dep,[month]+ds)
    cand=one(db,"SELECT COUNT(*) applications, COALESCE(SUM(c.cost),0) recruiting_spend, COUNT(CASE WHEN c.hired<=? THEN 1 END) hired, COUNT(CASE WHEN c.offer<=? THEN 1 END) offers, ROUND(AVG(CASE WHEN c.hired<=? THEN julianday(c.hired)-julianday(c.applied) END),1) time_to_hire, ROUND(AVG(CASE WHEN c.hired<=? THEN julianday(c.hired)-julianday(r.opened) END),1) time_to_fill FROM candidate c JOIN requisition r ON r.id=c.req JOIN departments e ON e.id=r.department WHERE c.applied BETWEEN ? AND ?"+(' AND e.id=?' if dept else ''),[end]*4+[first,end]+ds)
    return dict(cost_per_hire=round(cand['recruiting_spend']/cand['hired']) if cand['hired'] else None, active=current, opening=opening, hires=hires, exits=exits, turnover=rate(exits,(opening+current)/2), retention=rate(retained,opening), growth=rate(current-opening,opening), **stats, **att, budget=budget, variance=stats['payroll']-budget, absence=rate(att['absent'],att['scheduled']), **cand, conversion=rate(cand['hired'],cand['applications']), offer_acceptance=rate(cand['hired'],cand['offers']))

@app.get('/')
def home():
    return FileResponse(ROOT/'web'/'index.html')

@app.get('/download/{name}')
def download(name:str):
    path=ROOT/'docs'/name
    if name not in {'implementation.md','PeepsIQ-HR-MIS.xlsx','PeepsIQ-UAT.xlsx','executive-brief.pdf','management-review.pptx','three-minute-demo.md'} or not path.is_file():
        fail('Download unavailable.',404)
    return FileResponse(path,filename=name)

@app.get('/sample/{name}')
def sample(name:str):
    if name not in {'legacy-employees.csv','legacy-employees.xlsx'}:
        fail('Sample unavailable.',404)
    return FileResponse(ROOT/'data'/name,filename=name)

@app.post('/api/session')
async def session(request:Request, response:Response):
    body=await request.json()
    role=body.get('role')
    if not isinstance(role,str) or role not in ROLES:
        fail('Unknown demo role.')
    message=f'{role}.{int(time.time())+28800}'
    response.set_cookie('peepsiq',message+'.'+signature(message),httponly=True,samesite='strict',secure=os.getenv('PEEPSIQ_HTTPS')=='1',max_age=28800)
    if HOSTED:
        identity = demo_workspace(request) or secrets.token_hex(16)
        proof = signature('workspace:' + identity)
        response.set_cookie('peepsiq_workspace',identity+'.'+proof,httponly=True,samesite='strict',secure=True,max_age=WORKSPACE_AGE)
    return {'role':role,'employee':ROLES[role]}

@app.get('/api/bootstrap')
def bootstrap(request:Request):
    role=actor(request)
    with database() as db:
        return {'role':role,'employee':ROLES[role],'date':AS_OF,'departments':rows(db,'SELECT id,name,cost_centre FROM departments ORDER BY id')}

def reporting_month_end(month):
    year, number = map(int, month.split('-'))
    next_month = date(year+1,1,1) if number==12 else date(year,number+1,1)
    return min(AS_OF_DAY,next_month-timedelta(days=1)).isoformat()

def reporting_series(db, month, department=0):
    year, number = map(int, month.split('-'))
    points = []
    for offset in range(5,-1,-1):
        point_year, index = divmod(year*12+number-1-offset,12)
        period = f'{point_year}-{index+1:02d}'
        points.append({'month':period,**metrics(db,reporting_month_end(period),department)})
    return points

@app.get('/api/demo-preview')
def demo_preview():
    with database() as db:
        series = reporting_series(db, AS_OF[:7])
        latest = series[-1]
        payload = {
            'as_of': AS_OF,
            'series': [{'month':point['month'],'active':point['active']} for point in series],
            'latest': {key:latest[key] for key in ('active','turnover','absence')},
            'pipeline': rows(db, 'SELECT stage,COUNT(*) count FROM candidate GROUP BY stage'),
            'counts': {
                'employee':value(db,'SELECT COUNT(*) FROM employee'),
                'candidate':value(db,'SELECT COUNT(*) FROM candidate'),
                'department':value(db,'SELECT COUNT(*) FROM departments'),
                'workflow':value(db,'SELECT COUNT(*) FROM workflow'),
            },
        }
    return JSONResponse(payload,headers={'Cache-Control':'no-store'})

@app.get('/api/overview')
def overview(request:Request, month:str='2026-11', department:int=0):
    role=actor(request,{'hr','hrit','manager'})
    if not re.fullmatch(r'202[56]-(0[1-9]|1[012])',month) or month>AS_OF[:7]:
        fail('Select a reporting month between January 2025 and November 2026.')
    with database() as db:
        if role=='manager':
            department=value(db,'SELECT department FROM employee WHERE id=?',(ROLES[role],))
        dep=department
        points=reporting_series(db,month,dep)
        latest=points[-1]
        end=reporting_month_end(month)
        departments=rows(db,"SELECT d.name, COUNT(e.id) active FROM departments d LEFT JOIN employee e ON d.id=e.department AND e.joined<=? AND (e.exited IS NULL OR e.exited>?) WHERE (?=0 OR d.id=?) GROUP BY d.id ORDER BY active DESC,d.name",(end,end,dep,dep))
        if role!='hr':
            for point in points:
                for field in ('payroll','budget','variance'):
                    point.pop(field)
        return {'latest':latest,'series':points,'departments':departments}

@app.get('/api/employees')
def employees(request:Request, query:str='', department:int=0, employee:str=''):
    role=actor(request)
    condition,params=scope(role)
    with database() as db:
        fields='e.*' if role=='hr' else 'e.id,e.name,e.department,e.title,e.manager,e.joined,e.exited,e.location,e.contract,e.skill'
        items=rows(db,f"""SELECT {fields},d.name department_name,d.cost_centre,m.name manager_name
           FROM employee e JOIN departments d ON d.id=e.department LEFT JOIN employee m ON m.id=e.manager
           WHERE {condition} AND (?=0 OR e.department=?) AND (?='' OR e.id=?)
           AND (e.name LIKE ? OR e.id LIKE ? OR e.title LIKE ?) ORDER BY e.id""",
           params+[department,department,employee,employee]+[f'%{query.strip()}%']*3)
        if employee and items:
            record=items[0]
            for table in FACT_TABLES|{'history','task'}:
                record[table]=rows(db,f'SELECT * FROM {table} WHERE employee=? ORDER BY 1 DESC',(employee,))
            if role!='hr':
                record['history']=[h for h in record['history'] if h['field']!='annual_ctc']
            record['balance']=value(db,'SELECT days FROM balance WHERE employee=?',(employee,))
            return record
        return items

def employee_data(db,b):
    code=clean(b.get('id'),'Employee ID',20).upper()
    if not re.fullmatch(r'[A-Z][A-Z0-9-]{2,19}',code):
        fail('Use 3–20 letters, numbers or hyphens, starting with a letter.')
    dept=numeric(b.get('department'),1)
    one(db,'SELECT id FROM departments WHERE id=?',(dept,))
    joined=date_value(b.get('joined'))
    if joined>AS_OF:
        fail('Start date must be within the demo reporting horizon.')
    return (code,clean(b.get('name'),'Name'),dept,clean(b.get('title'),'Title'),joined,
            clean(b.get('location','Pune'),'Location'),clean(b.get('contract','Permanent'),'Contract'),
            numeric(b.get('annual_ctc',0)))

def insert_employee(db,data):
    db.execute('INSERT INTO employee(id,name,department,title,joined,location,contract,annual_ctc,manager) VALUES(?,?,?,?,?,?,?,?,?)',data+(f'E{data[2]:04d}',))
    db.execute('INSERT INTO balance VALUES(?,18)',(data[0],))

def change(db, employee, field, new, effective):
    if field not in {'department','manager','title','name','location','contract','annual_ctc','exited','exit_type'}:
        fail('Unsupported employee field.')
    current=one(db,f'SELECT {field},joined FROM employee WHERE id=?',(employee,))
    latest=value(db,'SELECT MAX(effective) FROM history WHERE employee=? AND field=?',(employee,field))
    if effective<current['joined'] or effective>AS_OF or (latest and effective<latest):
        fail('Effective date conflicts with employment dates or recorded history.')
    if str(current[field])==str(new):
        return
    db.execute('''INSERT INTO history(employee,effective,field,old,new) VALUES(?,?,?,?,?)
       ON CONFLICT(employee,effective,field) DO UPDATE SET new=excluded.new''',(employee,effective,field,current[field],new))
    db.execute(f'UPDATE employee SET {field}=? WHERE id=?',(new,employee))

@app.exception_handler(sqlite3.IntegrityError)
async def conflict(request, error):
    return JSONResponse({'detail':'The change conflicts with an existing record or required relationship.'},status_code=409)

@app.post('/api/employees')
async def save_employee(request:Request):
    role=actor(request,{'hr'})
    b=await request.json()
    with database() as db:
        db.execute('BEGIN IMMEDIATE')
        data=employee_data(db,b)
        if b.get('edit'):
            effective=date_value(b.get('effective', AS_OF))
            record=one(db,'SELECT * FROM employee WHERE id=?',(data[0],))
            if data[4]!=record['joined']:
                fail('Joining date is fixed after employee creation.')
            for field,pos in [('name',1),('department',2),('title',3),('location',5),('contract',6),('annual_ctc',7)]:
                change(db,data[0],field,data[pos],effective)
            if data[2]!=record['department']:
                if not record['manager']:
                    fail('Department lead transfers require reassignment outside this demo.')
                change(db,data[0],'manager',f'E{data[2]:04d}',effective)
        else:
            insert_employee(db,data)
        audit(db,role,'Employee updated' if b.get('edit') else 'Employee created',data[0])
    return {'id':data[0]}

@app.get('/api/recruiting')
def recruiting(request:Request, query:str='', stage:str=''):
    actor(request,{'hr'})
    with database() as db:
        stats=rows(db,'SELECT stage,COUNT(*) count FROM candidate GROUP BY stage')
        listing=rows(db,"SELECT c.*,r.title,d.name department FROM candidate c JOIN requisition r ON r.id=c.req JOIN departments d ON d.id=r.department WHERE (c.name LIKE ? OR r.title LIKE ?) AND (?='' OR c.stage=?) ORDER BY c.id DESC LIMIT 100",(f'%{query}%',f'%{query}%',stage,stage))
        req=rows(db,'SELECT r.*,d.name department_name FROM requisition r JOIN departments d ON r.department=d.id ORDER BY r.id DESC')
        sources=rows(db,"SELECT source,COUNT(*) applications,SUM(stage='Hired') hired FROM candidate GROUP BY source ORDER BY hired*1.0/applications DESC")
        return {'items':listing,'stages':stats,'requisitions':req,'sources':sources}

@app.post('/api/candidates')
async def candidate_change(request:Request):
    role=actor(request,{'hr'})
    b=await request.json()
    with database() as db:
        db.execute('BEGIN IMMEDIATE')
        if not b.get('id'):
            req=numeric(b.get('req'),1)
            if one(db,'SELECT status FROM requisition WHERE id=?',(req,))['status']!='Open':
                fail('Select an open requisition.')
            identity=db.execute('INSERT INTO candidate(name,req,applied,source,stage) VALUES(?,?,?,?,?)',(clean(b.get('name'),'Candidate'),req,AS_OF,clean(b.get('source'),'Source'),'Applied')).lastrowid
        else:
            identity=numeric(b['id'],1)
            c=one(db,'SELECT c.*,r.department,r.title FROM candidate c JOIN requisition r ON r.id=c.req WHERE c.id=?',(identity,))
            before=c['stage']
            after=b.get('stage',before)
            options={'Rejected','Withdrawn'}
            if before in options:
                options={'Applied'}
            elif before=='Hired':
                options=set()
            else:
                options.add(STAGES[STAGES.index(before)+1])
            if after!=before and after not in options:
                fail('Choose the next pipeline stage or a permitted closure.')
            link=c['employee']
            if after=='Hired' and after!=before:
                link=f'H{identity:05d}'
                insert_employee(db,(link,c['name'],c['department'],c['title'],AS_OF,'Pune','Permanent',numeric(b.get('annual_ctc',0))))
                add_tasks(db,link,'Onboarding')
                submit(db,'Onboarding',link,'New hire from recruitment',0)
            offer=AS_OF if after=='Offer' and before!=after else c['offer']
            if before in {'Rejected','Withdrawn'} and after=='Applied':
                offer=None
            db.execute('UPDATE candidate SET stage=?, notes=?,offer=?,hired=?,employee=? WHERE id=?',(after,str(b.get('notes',c['notes']))[:2000],offer,AS_OF if after=='Hired' and before!=after else c['hired'],link,identity))
            if b.get('scheduled'):
                scheduled=clean(b['scheduled'],'Interview date and time')
                try:
                    datetime.fromisoformat(scheduled)
                except ValueError:
                    fail('Choose an interview date and time.')
                db.execute('INSERT INTO interview(candidate,scheduled,interviewer,feedback) VALUES(?,?,?,?)',(identity,scheduled,clean(b.get('interviewer'),'Interviewer'),str(b.get('feedback',''))[:2000]))
        audit(db,role,'Candidate saved',identity)
    return {'id':identity}

@app.get('/api/interviews/{candidate}')
def interviews(candidate:int,request:Request):
    actor(request,{'hr'})
    with database() as db:
        return rows(db,'SELECT * FROM interview WHERE candidate=? ORDER BY scheduled DESC',(candidate,))

def add_tasks(db, employee, kind):
    labels={'Onboarding':['Verify joining documents','Complete IT induction','Read people policies'],'Offboarding':['Return equipment','Complete handover','Confirm final paperwork']}
    db.executemany('INSERT OR IGNORE INTO task(employee,kind,label,owner) VALUES(?,?,?,?)',[(employee,kind,label,'employee' if kind=='Onboarding' else 'hr') for label in labels[kind]])

def submit(db, kind, employee, detail, amount):
    config=one(db,'SELECT * FROM workflow WHERE kind=?',(kind,))
    stages=json.loads(config['stages'])
    if kind=='Leave' and config['threshold'] and amount<=config['threshold']:
        stages=stages[:1]
    return db.execute('INSERT INTO request(kind,employee,detail,amount,stages,created,due) VALUES(?,?,?,?,?,?,?)',
        (kind,employee,detail,amount,json.dumps(stages),AS_OF,(AS_OF_DAY+timedelta(days=config['days'])).isoformat())).lastrowid

@app.get('/api/requests')
def get_requests(request:Request):
    role=actor(request)
    condition,params=scope(role)
    with database() as db:
        result=rows(db,f'SELECT r.*,e.name FROM request r JOIN employee e ON r.employee=e.id WHERE {condition} ORDER BY r.id DESC',params)
        for row in result:
            row['stages']=json.loads(row['stages'])
            row['history']=rows(db,'SELECT stage,actor,decision,note,at FROM approval WHERE request=? ORDER BY id',(row['id'],))
        return result

@app.post('/api/requests')
async def create_request(request:Request):
    role=actor(request)
    b=await request.json()
    kind=b.get('kind')
    mode={'employee':{'Leave','Profile change','Document verification'},'manager':{'Leave','Transfer','Requisition','Offboarding'},'hr':{'Leave','Transfer','Requisition','Offer','Onboarding','Offboarding','Profile change','Document verification'},'hrit':{'Document verification'}}
    if kind not in mode[role]:
        fail('This role cannot create that request.',403)
    employee=b.get('employee') or ROLES[role]
    condition,params=scope(role)
    detail=clean(b.get('detail'),'Request details',500)
    amount=numeric(b.get('amount',0),1 if kind=='Leave' else 0,100000000)
    with database() as db:
        db.execute('BEGIN IMMEDIATE')
        one(db,f'SELECT e.id FROM employee e WHERE {condition} AND e.id=? AND e.exited IS NULL',params+[employee])
        if kind=='Leave' and amount>value(db,'SELECT days FROM balance WHERE employee=?',(employee,)):
            fail('Request exceeds the available leave balance.')
        if kind=='Transfer':
            one(db,'SELECT id FROM departments WHERE id=?',(amount,))
        if kind=='Offer' and one(db,'SELECT stage FROM candidate WHERE id=?',(amount,))['stage']!='Interview':
            fail('Offer approvals require an Interview-stage candidate ID.')
        identity=submit(db,kind,employee,detail,amount)
        audit(db,role,'Request submitted',identity)
    return {'id':identity}

def apply_request(db,row):
    employee=row['employee']
    kind=row['kind']
    amount=row['amount']
    if kind=='Leave':
        if not db.execute('UPDATE balance SET days=days-? WHERE employee=? AND days>=?',(amount,employee,amount)).rowcount:
            fail('Leave balance has changed. Reject this request or restore the balance.',409)
    elif kind=='Profile change':
        change(db,employee,'location',clean(row['detail'],'Location'),AS_OF)
    elif kind=='Transfer':
        if not value(db,'SELECT manager FROM employee WHERE id=?',(employee,)):
            fail('Department lead transfer requires reassignment.',409)
        change(db,employee,'department',amount,AS_OF)
        change(db,employee,'manager',f'E{amount:04d}',AS_OF)
    elif kind=='Requisition':
        dept=value(db,'SELECT department FROM employee WHERE id=?',(employee,))
        db.execute('INSERT INTO requisition(department,title,opened,status,budget) VALUES(?,?,?,?,?)',(dept,row['detail'],AS_OF,'Open',amount))
    elif kind=='Offer':
        if not db.execute("UPDATE candidate SET stage='Offer',offer=? WHERE id=? AND stage='Interview'",(AS_OF,amount)).rowcount:
            fail('The candidate is no longer at Interview.',409)
    elif kind in {'Onboarding','Offboarding'}:
        add_tasks(db,employee,kind)
        if kind=='Offboarding':
            if row['detail'] not in {'Voluntary','Involuntary'}:
                fail('Choose a valid exit classification.')
            change(db,employee,'exited',AS_OF,AS_OF)
            change(db,employee,'exit_type',row['detail'],AS_OF)
    elif kind=='Document verification':
        db.execute("UPDATE task SET done=1 WHERE employee=? AND label='Verify joining documents'",(employee,))

@app.post('/api/requests/{identity}/decision')
async def decision(identity:int,request:Request):
    role=actor(request,APPROVERS)
    b=await request.json()
    decision=b.get('decision')
    if decision not in {'Approve','Reject'}:
        fail('Select Approve or Reject.')
    with database() as db:
        db.execute('BEGIN IMMEDIATE')
        row=one(db,'SELECT * FROM request WHERE id=?',(identity,))
        if row['state']!='Pending':
            fail('Request has already been decided.',409)
        stages=json.loads(row['stages'])
        if role!=stages[row['step']]:
            fail('This request is assigned to a different approval role.',403)
        if role=='manager' and value(db,'SELECT manager FROM employee WHERE id=?',(row['employee'],))!=ROLES[role] and row['employee']!=ROLES[role]:
            fail('This employee is outside your team.',403)
        advance=row['step']+(decision=='Approve')
        state='Rejected' if decision=='Reject' else 'Approved' if advance==len(stages) else 'Pending'
        if state=='Approved':
            apply_request(db,row)
        db.execute('UPDATE request SET step=?,state=? WHERE id=?',(advance,state,identity))
        db.execute('INSERT INTO approval(request,stage,actor,decision,note,at) VALUES(?,?,?,?,?,?)',(identity,role,ROLES[role],decision,str(b.get('note',''))[:500],clock()))
        audit(db,role,decision+' request',identity)
    return {'state':state}

@app.post('/api/tasks/{identity}')
def task(identity:int,request:Request):
    role=actor(request,{'hr','hrit','employee'})
    with database() as db:
        record=one(db,'SELECT * FROM task WHERE id=?',(identity,))
        if role=='employee' and (record['employee']!=ROLES[role] or record['owner']!='employee' or record['label']=='Verify joining documents'):
            fail('This task requires an HR approver or belongs to another employee.',403)
        db.execute('UPDATE task SET done=1 WHERE id=?',(identity,))
        audit(db,role,'Task completed',identity)
    return {'done':True}

@app.get('/api/control')
def control(request:Request):
    actor(request,{'hrit'})
    with database() as db:
        counts={t:value(db,f'SELECT COUNT(*) FROM {t}') for t in ('employee','request','incident','integration')}
        return {'counts':counts,'integrations':rows(db,'SELECT id,kind,status,records,detail,at FROM integration ORDER BY id DESC LIMIT 25'),
             'audit':rows(db,'SELECT * FROM audit ORDER BY id DESC LIMIT 30'),'workflows':rows(db,'SELECT * FROM workflow ORDER BY kind'),
             'quality':{'foreign_keys':len(rows(db,'PRAGMA foreign_key_check')),'duplicate_ids':value(db,'SELECT COUNT(*)-COUNT(DISTINCT id) FROM employee'),
                        'missing_manager':value(db,"SELECT COUNT(*) FROM employee WHERE manager IS NULL AND title <> 'Department Lead'")}}

@app.post('/api/workflows')
async def workflows(request:Request):
    role=actor(request,{'hrit'})
    b=await request.json()
    stages=b.get('stages')
    if not isinstance(stages,list) or not 1<=len(stages)<=3 or any(x not in APPROVERS for x in stages) or len(set(stages))!=len(stages):
        fail('Enter one to three distinct approver roles.')
    with database() as db:
        kind=clean(b.get('kind'),'Workflow')
        one(db,'SELECT kind FROM workflow WHERE kind=?',(kind,))
        db.execute('UPDATE workflow SET stages=?,days=?,threshold=? WHERE kind=?',
           (json.dumps(stages),numeric(b.get('days'),1,30),numeric(b.get('threshold',0),0,30),kind))
        audit(db,role,'Workflow configured',kind)
    return {'saved':True}

@app.get('/api/incidents')
def incidents(request:Request):
    role=actor(request)
    with database() as db:
        return rows(db,'SELECT * FROM incident WHERE (? IN (\'hr\',\'hrit\') OR employee=?) ORDER BY id DESC',(role,ROLES[role]))

@app.post('/api/incidents')
async def incident_save(request:Request):
    role=actor(request)
    b=await request.json()
    with database() as db:
        if b.get('id'):
            if role not in {'hr','hrit'}:
                fail('Only an administrator can triage incidents.',403)
            identity=numeric(b['id'],1)
            one(db,'SELECT id FROM incident WHERE id=?',(identity,))
            state=b.get('state')
            if state not in {'Open','Investigating','Resolved'}:
                fail('Select a valid incident state.')
            root=str(b.get('root','')).strip()[:500]
            resolution=str(b.get('resolution','')).strip()[:500]
            if state=='Resolved' and not (root and resolution):
                fail('Root cause and resolution notes are required to close a ticket.')
            db.execute('UPDATE incident SET state=?,owner=?,root=?,resolution=? WHERE id=?',(state,clean(b.get('owner'),'Owner'),root,resolution,identity))
        else:
            priority=b.get('priority')
            if priority not in {'Low','Normal','High','Critical'}:
                fail('Select a valid priority.')
            due=(AS_OF_DAY+timedelta(days={'Low':7,'Normal':4,'High':2,'Critical':1}[priority])).isoformat()
            identity=db.execute('INSERT INTO incident(employee,category,priority,summary,created,due) VALUES(?,?,?,?,?,?)',
              (ROLES[role],clean(b.get('category'),'Category'),priority,clean(b.get('summary'),'Summary',500),AS_OF,due)).lastrowid
        audit(db,role,'Incident saved',identity)
    return {'id':identity}

@app.post('/api/migration')
async def migration(request:Request, commit:bool=False):
    role=actor(request,{'hrit'})
    form=await request.form()
    upload=form.get('file')
    if upload is None:
        fail('Choose a CSV or Excel file.')
    content=await upload.read(2_000_001)
    if len(content)>2_000_000:
        fail('Files must be 2 MB or smaller.')
    try:
        mapping=json.loads(form.get('mapping','{}'))
    except (ValueError,TypeError):
        fail('Provide valid JSON field mapping.')
    keys={'id':'Staff Number','name':'Full Name','department':'Team','title':'Role','joined':'Start Date','annual_ctc':'Annual CTC'}
    if not isinstance(mapping,dict) or set(mapping)-set(keys):
        fail('Use supported target fields in the mapping.')
    keys.update(mapping)
    try:
        if upload.filename.lower().endswith('.xlsx'):
            import zipfile
            with zipfile.ZipFile(io.BytesIO(content)) as archive:
                if sum(entry.file_size for entry in archive.infolist())>12_000_000:
                    fail('Expanded workbook exceeds the import limit.')
            workbook=load_workbook(io.BytesIO(content),read_only=True,data_only=True)
            source=workbook.active.values
            header=list(next(source))
            def data():
                for row in source:
                    yield dict(zip(header,row))
        elif upload.filename.lower().endswith('.csv'):
            reader=csv.DictReader(io.StringIO(content.decode('utf-8-sig')))
            header=reader.fieldnames or []
            data=lambda:reader
        else:
            fail('Use a .csv or .xlsx file.')
        if not all(column in header for column in keys.values()):
            fail('Column names do not match the mapping.')
        from itertools import islice
        records=list(islice(data(),1001))
    except HTTPException:
        raise
    except Exception:
        fail('The file could not be read as a valid CSV or Excel sheet.')
    if len(records)>1000 or not records:
        fail('The file must contain between 1 and 1,000 data rows.')
    with database() as db:
        if commit:
            db.execute('BEGIN IMMEDIATE')
        depts={r['name'].lower():r['id'] for r in rows(db,'SELECT id,name FROM departments')}
        used={r['id'] for r in rows(db,'SELECT id FROM employee')}
        result=[]
        for line,row in enumerate(records,2):
            entry={field:row.get(column) for field,column in keys.items()}
            try:
                entry['department']=depts.get(str(entry['department']).strip().lower(),entry['department'])
                record=employee_data(db,entry)
                if record[0] in used:
                    fail('Duplicate employee ID.')
                used.add(record[0])
                if commit:
                    insert_employee(db,record)
                result.append({'line':line,'id':record[0],'name':record[1],'status':'Imported' if commit else 'Ready','detail':record[4]})
            except HTTPException as error:
                result.append({'line':line,'id':entry['id'],'name':entry['name'],'status':'Error','detail':error.detail})
        valid=sum(r['status']!='Error' for r in result)
        if commit:
            db.execute('INSERT INTO integration(kind,status,records,detail,at) VALUES(?,?,?,?,?)',('Legacy migration','Completed' if valid==len(result) else 'Partial' if valid else 'Failed',valid,f'{valid} inserted · {len(result)-valid} rejected',clock()))
            audit(db,role,'Legacy migration',f'{valid}/{len(result)}')
        return {'valid':valid,'failed':len(result)-valid,'rows':result}

def sync(db,kind,payload):
    if kind=='Payroll':
        month=AS_OF[:7]
        db.execute('DELETE FROM payroll_export WHERE month=?',(month,))
        return db.execute('INSERT INTO payroll_export SELECT id,?,annual_ctc/12 FROM employee WHERE joined<=? AND (exited IS NULL OR exited>?)',(month,AS_OF,AS_OF)).rowcount
    code=clean(payload.get('employee'),'Employee ID')
    one(db,'SELECT id FROM employee WHERE id=?',(code,))
    month=clean(payload.get('month'),'Month')
    if not re.fullmatch(r'202[56]-(0[1-9]|1[012])',month) or month>AS_OF[:7]:
        fail('Enter a month within the reporting horizon.')
    scheduled=numeric(payload.get('scheduled'),1,31)
    absent=numeric(payload.get('absent'),0,scheduled)
    overtime=numeric(payload.get('overtime',0),0,200)
    db.execute('INSERT INTO attendance VALUES(?,?,?,?,?) ON CONFLICT(employee,month) DO UPDATE SET scheduled=excluded.scheduled,absent=excluded.absent,overtime=excluded.overtime',(code,month,scheduled,absent,overtime))
    return 1

@app.post('/api/integrations')
async def integrations(request:Request):
    role=actor(request,{'hrit'})
    payload=await request.json()
    with database() as db:
        db.execute('BEGIN IMMEDIATE')
        if payload.get('retry'):
            old=one(db,"SELECT * FROM integration WHERE id=? AND status='Failed' AND payload IS NOT NULL",(numeric(payload['retry'],1),))
            payload=json.loads(old['payload'])
        kind=payload.get('kind')
        if kind not in {'Payroll','Attendance'}:
            fail('Select Payroll or Attendance.')
        try:
            count=sync(db,kind,payload)
            state,detail='Completed',f'{count} records reconciled'
        except HTTPException as error:
            count,state,detail=0,'Failed',error.detail
        identity=db.execute('INSERT INTO integration(kind,status,records,detail,at,payload) VALUES(?,?,?,?,?,?)',(kind,state,count,detail,clock(),json.dumps(payload))).lastrowid
        audit(db,role,'Integration '+state.lower(),identity)
    return {'status':state,'detail':detail,'id':identity}

@app.get('/api/analytics/{kind}')
def analytics(kind:str,request:Request):
    role=actor(request,{'hr','hrit','manager'})
    where,args=scope(role)
    with database() as db:
        if kind=='workforce':
            return rows(db,f"""SELECT d.name department,SUM(e.exited IS NULL) active,COUNT(*) headcount,
              SUM(e.exit_type='Voluntary') voluntary,SUM(e.exit_type='Involuntary') involuntary,
              ROUND(AVG(e.satisfaction),2) satisfaction,ROUND(AVG(e.overtime),1) overtime
              FROM employee e JOIN departments d ON d.id=e.department WHERE {where}
              GROUP BY d.id ORDER BY active DESC""",args)
        if kind=='attendance':
            return rows(db,f"""SELECT a.month,d.name department,SUM(a.scheduled) scheduled,SUM(a.absent) absent,SUM(a.overtime) overtime,ROUND(100.0*SUM(a.absent)/NULLIF(SUM(a.scheduled),0),2) absence
              FROM attendance a JOIN employee e ON a.employee=e.id JOIN departments d ON e.department=d.id WHERE {where}
              GROUP BY a.month,d.id ORDER BY a.month DESC, d.name""",args)
        if kind=='performance':
            return rows(db,f"""SELECT p.month,d.name department,ROUND(AVG(p.rating),2) rating,ROUND(AVG(p.goals),1) goals,SUM(p.training='Complete') trained,COUNT(*) reviewed
              FROM review p JOIN employee e ON p.employee=e.id JOIN departments d ON e.department=d.id WHERE {where}
              GROUP BY p.month,d.id ORDER BY p.month DESC, d.name""",args)
        if kind=='payroll' and role=='hr':
            return rows(db,"""SELECT d.name department,COUNT(e.id) active,SUM(e.annual_ctc) annual_ctc,
              SUM(e.annual_ctc)/12 gross,ROUND(SUM(e.annual_ctc)/24.0) basic,ROUND(SUM(e.annual_ctc)/48.0) hra,
              ROUND(SUM(e.annual_ctc)/60.0) allowances,ROUND(SUM(e.annual_ctc)/240.0) variable,
              ROUND(SUM(e.annual_ctc)/120.0) deduction,ROUND(SUM(e.annual_ctc)*0.90/12) net,
              d.budget,SUM(e.annual_ctc)/12-d.budget variance
              FROM departments d LEFT JOIN employee e ON d.id=e.department AND (e.exited IS NULL OR e.exited>?) AND e.joined<=?
              GROUP BY d.id ORDER BY gross DESC""",(AS_OF,AS_OF))
        fail('Analytics are unavailable for this role.',403)

@app.get('/api/payslip')
def payslip(request:Request):
    role=actor(request,{'employee'})
    with database() as db:
        ctc=value(db,'SELECT annual_ctc FROM employee WHERE id=?',(ROLES[role],))
    return {'month':AS_OF[:7],'gross':round(ctc/12,2),'deduction':round(ctc/120,2),'net':round(ctc*.9/12,2)}

@app.get('/api/model')
def model(request:Request):
    actor(request,{'hr','hrit','manager'})
    return FileResponse(ROOT/'data'/'model-results.json',media_type='application/json')

@app.get('/api/export/{kind}')
def export_csv(kind:str,request:Request):
    if kind=='payroll-feed':
        actor(request,{'hrit'})
        with database() as db:
            data=rows(db,'SELECT * FROM payroll_export ORDER BY employee')
    else:
        data=analytics(kind,request)
    output=io.StringIO()
    if data:
        writer=csv.DictWriter(output,fieldnames=list(data[0]))
        writer.writeheader()
        writer.writerows(data)
    return Response(output.getvalue(),media_type='text/csv',headers={'Content-Disposition':f'attachment; filename=peepsiq-{kind}.csv'})

@app.get('/api/copilot')
def copilot(request:Request,topic:str):
    actor(request,{'hr','hrit'})
    with database() as db:
        m=metrics(db,AS_OF)
        if topic=='turnover':
            values=[(metrics(db,AS_OF,d['id'])['turnover'],d['name']) for d in rows(db,'SELECT * FROM departments')]
            number,department=max((n,d) for n,d in values if n is not None)
            return {'answer':f'{department} has the highest November turnover rate at {number:.1f}%.','evidence':'November exits ÷ mean of opening and closing headcount, grouped by department.'}
        if topic=='hiring':
            days=m['time_to_hire']
            return {'answer':f'{days:.1f} days on average for {m["hired"]} converted November applicants.' if days is not None else 'No November applications had converted into hires by the reporting date.','evidence':'Mean calendar days from application to hire for November applicants hired by November 26.'}
        if topic=='summary':
            return {'answer':f'November closed at {m["active"]} active employees through November 26, with {m["hires"]} hires and {m["exits"]} exits. Recorded absence was {m["absence"]}%.','evidence':f'{m["absent"]} absent days / {m["scheduled"]} scheduled days. Staff counts are drawn from the employee master.'}
        if topic=='source':
            source=one(db,"SELECT source,COUNT(*) applications,SUM(stage='Hired') hires FROM candidate GROUP BY source HAVING COUNT(*)>0 ORDER BY hires*1.0/applications DESC,source LIMIT 1")
            return {'answer':f'{source["source"]} leads with {rate(source["hires"],source["applications"])}% conversion.','evidence':f'{source["hires"]} hired / {source["applications"]} applications across the available history.'}
        if topic=='headcount':
            counts=[metrics(db,day)['active'] for day in ['2026-06-30','2026-07-31','2026-08-31','2026-09-30','2026-10-31',AS_OF]]
            return {'answer':'June–November active headcount: '+', '.join(str(x) for x in counts)+'.','evidence':'Employee joined on or before each closing date and had no exit by that date.'}
        if topic=='budget':
            if actor(request)!='hr':
                fail('This topic requires the HR Administrator role.',403)
            data=analytics('payroll',request)
            exceeded=[f'{d["department"]} (₹{d["variance"]:,})' for d in data if (d['variance'] or 0)>0]
            return {'answer':', '.join(exceeded)+'.' if exceeded else 'No department exceeds its illustrative monthly payroll budget.','evidence':'Active annual CTC ÷ 12, less each department’s monthly budget.'}
        fail('Choose an available analytical topic.')
