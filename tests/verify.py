"""Run repeatable API acceptance cases against a fresh temporary SQLite DB."""
import json
import os
import sqlite3
import tempfile
from pathlib import Path

from fastapi.testclient import TestClient

if not __debug__:
    raise SystemExit("Run acceptance tests without -O or PYTHONOPTIMIZE; assertions must be enabled.")

ROOT=Path(__file__).resolve().parents[1]
session=tempfile.TemporaryDirectory()
os.environ['PEEPSIQ_DB']=str(Path(session.name)/'acceptance.sqlite')
from app import app, DB
from seed import connect
client=TestClient(app)
evidence=[]

def check(id, module, scenario, fn):
    try:
        actual=fn()
        status='PASS'
    except Exception as error:
        actual=f'{type(error).__name__}: {error}'
        status='FAIL'
    evidence.append({'id':id,'module':module,'scenario':scenario,'actual':actual,'status':status})
    print(id,status,actual)

def role(name):
    assert client.post('/api/session',json={'role':name}).status_code==200

def get(path, code=200):
    r=client.get(path)
    assert r.status_code==code, (path,r.status_code,r.text[:350])
    return r.json() if 'application/json' in r.headers.get('content-type','') else r.text

def post(path,b,code=200):
    r=client.post(path,json=b)
    assert r.status_code==code, (path,r.status_code,r.text[:350])
    return r.json()

def security():
    get('/api/employees',401)
    role('employee')
    assert [e['id'] for e in get('/api/employees')]==['E0011']
    assert get('/api/employees?employee=E0001')==[]
    get('/api/analytics/payroll',403)
    get('/api/control',403)
    get('/api/export/payroll-feed',403)
    get('/api/payslip')
    role('manager')
    assert all(e['id']=='E0001' or e['manager']=='E0001' for e in get('/api/employees'))
    assert 'payroll' not in get('/api/overview')['latest']
    role('hrit')
    get('/api/copilot?topic=budget',403)
    return '401 before login; employee scope, manager scope, compensation restrictions and 403s verified.'

def analytics():
    role('hr')
    m=get('/api/overview')['latest']
    with connect(DB) as db:
        n=db.execute("SELECT COUNT(*) FROM employee WHERE exited IS NULL").fetchone()[0]
        absence=db.execute("SELECT ROUND(100.0*SUM(absent)/SUM(scheduled),1) FROM attendance WHERE month='2026-11'").fetchone()[0]
    assert (m['active'],m['absence'])==(n,absence)
    assert get('/api/overview?department=1')['latest']['active']<n
    assert len(get('/api/model')['confusion'])==2
    preview=get('/api/demo-preview')
    assert preview['latest']['active']==n
    assert len(preview['series'])==6
    assert set(preview['latest'])=={'active','turnover','absence'}
    assert all(set(point)=={'month','active'} for point in preview['series'])
    assert 'Evidence' not in get('/api/copilot?topic=summary')['answer']
    assert 'scheduled' in get('/api/export/attendance').splitlines()[0]
    return f'Headcount {n}, absence {absence}%, six snapshots, department filter and CSV export checked.'

def hiring():
    role('hr')
    open_req=next(r['id'] for r in get('/api/recruiting')['requisitions'] if r['status']=='Open')
    id=post('/api/candidates',{'name':'UAT Test Person','req':open_req,'source':'Campus'})['id']
    post('/api/candidates',{'id':id,'stage':'Hired'},422)
    for stage in ['Screening','Shortlisted','Interview','Offer','Hired']:
        post('/api/candidates',{'id':id,'stage':stage,'annual_ctc':840000})
    code=f'H{id:05d}'
    employee=get('/api/employees?employee='+code)
    assert employee['annual_ctc']==840000 and len(employee['task'])==3
    assert any(r['employee']==code and r['kind']=='Onboarding' for r in get('/api/requests'))
    post('/api/candidates',{'id':id,'stage':'Hired','annual_ctc':840000})
    with connect(DB) as db:
        assert db.execute('SELECT COUNT(*) FROM employee WHERE id=?',(code,)).fetchone()[0]==1
    return 'Invalid jump rejected. Six stages completed, one employee and three onboarding tasks persisted.'

def leave():
    role('employee')
    before=get('/api/employees?employee=E0011')['balance']
    post('/api/requests',{'kind':'Leave','detail':'Over balance','amount':before+1},422)
    i=post('/api/requests',{'kind':'Leave','detail':'Travel','amount':2})['id']
    route=f'/api/requests/{i}/decision'
    post(route,{'decision':'Approve'},403)
    role('hr')
    post(route,{'decision':'Approve'},403)
    role('manager')
    assert post(route,{'decision':'Approve'})['state']=='Pending'
    role('employee')
    assert get('/api/employees?employee=E0011')['balance']==before
    role('hr')
    assert post(route,{'decision':'Approve'})['state']=='Approved'
    post(route,{'decision':'Approve'},409)
    role('employee')
    assert get('/api/employees?employee=E0011')['balance']==before-2
    return f'Two approval stages enforced. Balance {before} → {before-2}; repeat decision returned 409.'

def lifecycle():
    role('hr')
    item={'id':'UT001','name':'Lifecycle Tester','department':1,'title':'Analyst','joined':'2026-10-18','annual_ctc':500000}
    post('/api/employees',item)
    post('/api/employees',{**item,'edit':True,'title':'Lead Analyst','annual_ctc':600000})
    assert any(h['new']=='Lead Analyst' for h in get('/api/employees?employee=UT001')['history'])
    role('manager')
    assert all(h['field']!='annual_ctc' for h in get('/api/employees?employee=UT001')['history'])
    i=post('/api/requests',{'kind':'Offboarding','detail':'Voluntary','employee':'UT001'})['id']
    route=f'/api/requests/{i}/decision'
    post(route,{'decision':'Approve'})
    role('hr')
    post(route,{'decision':'Approve'})
    p=get('/api/employees?employee=UT001')
    assert p['exited']=='2026-11-26' and len(p['task'])==3
    return 'Created, edited, recorded dated changes and completed offboarding with three tasks; access to CTC history blocked.'

def configuration():
    role('hrit')
    post('/api/workflows',{'kind':'Leave','stages':['manager','manager'],'days':2},422)
    post('/api/workflows',{'kind':'Leave','stages':['manager','hr'],'days':2,'threshold':1})
    role('employee')
    i=post('/api/requests',{'kind':'Leave','detail':'One-day leave','amount':1})['id']
    r=next(x for x in get('/api/requests') if x['id']==i)
    assert r['stages']==['manager'] and r['due']=='2026-11-28'
    return 'Duplicate approvers rejected; configured threshold and new deadline applied.'

def migration():
    role('hrit')
    def upload(file,commit=False):
        r=client.post(f'/api/migration?commit={str(commit).lower()}',files={'file':(file,(ROOT/'data'/file).read_bytes())})
        assert r.status_code==200,r.text
        return r.json()
    for f in ['legacy-employees.csv','legacy-employees.xlsx']:
        p=upload(f)
        assert (p['valid'],p['failed'])==(1,2),p
    r=upload('legacy-employees.xlsx',True)
    assert (r['valid'],r['failed'])==(1,2)
    assert get('/api/employees?employee=L0001')['joined']=='2026-11-26'
    assert upload('legacy-employees.csv',True)['valid']==0
    return 'Both input formats previewed 1 valid and 2 rejected; Excel import persisted once; repeated CSV import inserted zero.'

def integration():
    role('hrit')
    bad=post('/api/integrations',{'kind':'Attendance','employee':'NO-SUCH-ID','month':'2026-11','scheduled':21,'absent':1})
    assert bad['status']=='Failed' and post('/api/integrations',{'retry':bad['id']})['status']=='Failed'
    good=post('/api/integrations',{'kind':'Attendance','employee':'E0011','month':'2026-11','scheduled':21,'absent':3,'overtime':2})
    assert good['status']=='Completed'
    assert post('/api/integrations',{'kind':'Payroll'})['status']=='Completed'
    export=get('/api/export/payroll-feed')
    assert 'E0011,2026-11' in export and get('/api/control')['audit']
    return f'Attendance failure and retry logged, valid feed updated, payroll written ({len(export.splitlines())-1} rows).'

def incident():
    role('employee')
    i=post('/api/incidents',{'summary':'Test incoming ticket','category':'Access','priority':'Critical'})['id']
    post('/api/incidents',{'id':i,'state':'Resolved'},403)
    role('hrit')
    post('/api/incidents',{'id':i,'state':'Resolved','owner':'HRIT'},422)
    post('/api/incidents',{'id':i,'state':'Resolved','owner':'HRIT','root':'Outdated mapping','resolution':'Reassigned access'})
    assert next(r for r in get('/api/incidents') if r['id']==i)['state']=='Resolved'
    return 'Employee raised ticket. HRIT closure required root cause and resolution; final state persisted.'

for args in [
  ('UAT-01','Access','Unauthenticated, employee, manager and HRIT permission boundaries',security),
  ('UAT-02','Analytics','Reconcile web totals, test filtering and export',analytics),
  ('UAT-03','Recruiting','Hire applicant to HRIS, onboarding and idempotency',hiring),
  ('UAT-04','Workflow','Leave approval and repeated decision',leave),
  ('UAT-05','HRIS','Effective-dated changes, redaction and separation',lifecycle),
  ('UAT-06','HRIT','Workflow threshold and invalid stage definition',configuration),
  ('UAT-07','Migration','CSV and Excel preview, error detection and commit',migration),
  ('UAT-08','Integration','Failure, retry, successful attendance and payroll',integration),
  ('UAT-09','Service desk','Ticket triage and mandatory evidence',incident)]:
    check(*args)
(ROOT/'tests'/'api-evidence.json').write_text(json.dumps(evidence,indent=2)+'\n', encoding='utf-8')
client.close()
session.cleanup()
raise SystemExit(any(row['status']=='FAIL' for row in evidence))
