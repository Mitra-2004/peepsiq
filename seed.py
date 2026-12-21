"""Reproducible fictional HR data for the Asterline Services demo."""
import csv
import json
import random
import sqlite3
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent
AS_OF = '2026-11-26'
DEPARTMENTS = ['Engineering','Client Success','Operations','Sales','People','Finance','Product','Quality','Data','Facilities']
WORKFLOWS = {
    'Leave': ['manager','hr'], 'Onboarding': ['hr','hrit'], 'Offboarding': ['manager','hr'],
    'Requisition': ['manager','hr'], 'Offer': ['manager','hr'],
    'Profile change': ['hr'], 'Transfer': ['manager','hr'], 'Document verification': ['hrit'],
}
FIRST = 'Aarav Anaya Ishaan Diya Reyansh Kavya Advik Ira Vihaan Neha Rohan Tara Arjun Mira Kunal Riya Pranav Siya'.split()
LAST = 'Rao Shah Desai Joshi Kulkarni Bhat Patil Menon Nair Sethi Iyer Singh Das Mehta'.split()

def seed(db):
    rng = random.Random(187)
    end = date.fromisoformat(AS_OF)
    months = [f'{year}-{month:02d}' for year, count in [(2025,12),(2026,11)] for month in range(1,count+1)]
    for i,name in enumerate(DEPARTMENTS,1):
        db.execute('INSERT INTO departments VALUES(?,?,?,?)',(i,name, 3600000+i*235000, f'CC-{100+i}'))
    for i in range(1,601):
        dep = (i-1)%10+1
        manager = None if i<=10 else f'E{dep:04d}'
        tenure = rng.randrange(55,1380)
        joined = end-timedelta(days=tenure)
        satisfaction = rng.choices([1,2,3,4,5],[5,12,26,36,21])[0]
        overtime = rng.randrange(25)
        probability = .035 + (5-satisfaction)*.037 + overtime*.005 + (dep==4)*.09
        exited = (end-timedelta(days=rng.randrange(min(tenure-20,480)))).isoformat() if i>20 and rng.random()<probability else None
        code=f'E{i:04d}'
        db.execute('INSERT INTO employee VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)',(
            code,f'{rng.choice(FIRST)} {rng.choice(LAST)}',dep,'Department Lead' if i<=10 else rng.choice(['Analyst','Associate','Specialist','Coordinator']),
            manager,joined.isoformat(),exited,rng.choice(['Voluntary','Involuntary']) if exited else None,
            rng.choice(['Pune','Mumbai','Bengaluru']),rng.choice(['Permanent','Permanent','Fixed term']),rng.randrange(42,187)*10000,satisfaction,overtime,
            rng.choice(['Reporting','Client delivery','Process design','Project coordination'])))
        db.execute('INSERT INTO balance VALUES(?,?)',(code, rng.randrange(8,25)))
        for month in months:
            if month >= joined.isoformat()[:7] and month <= (exited or AS_OF)[:7]:
                db.execute('INSERT INTO attendance VALUES(?,?,?,?,?)',(code,month,21,rng.choices([0,1,2,3],[72,20,7,1])[0],max(0,overtime+rng.randrange(-4,5))))
                if month.endswith(('-03','-06','-09','-12')):
                    db.execute('INSERT INTO review VALUES(?,?,?,?,?)',(code,month,rng.randrange(2,6),rng.randrange(45,101),rng.choice(['Assigned','Complete','Complete'])))
    for i in range(1,81):
        dep=(i-1)%10+1
        opened=end-timedelta(days=rng.randrange(29,610))
        db.execute('INSERT INTO requisition VALUES(?,?,?,?,?,?)',(i,dep,rng.choice(['Operations Associate','Business Analyst','Delivery Specialist','Systems Coordinator']),opened.isoformat(),'Open' if i%3 else 'Closed',rng.randrange(2,9)*10000))
    starts=dict(db.execute('SELECT id, opened FROM requisition'))
    for i in range(1,1501):
        req=(i-1)%80+1
        applied=date.fromisoformat(starts[req])+timedelta(days=rng.randrange(22))
        stage=rng.choices(['Applied','Screening','Shortlisted','Interview','Offer','Hired','Rejected','Withdrawn'],[17,14,10,12,6,12,23,6])[0]
        offer=(applied+timedelta(days=rng.randrange(9,38))) if stage in ('Offer','Hired') else None
        hired=(offer+timedelta(days=rng.randrange(2,15))) if stage=='Hired' else None
        if (hired or offer or applied)>end:
            stage='Interview' if not offer or offer>end else 'Offer'
        db.execute('INSERT INTO candidate VALUES(?,?,?,?,?,?,?,?,?,?,?)',(i,f'{rng.choice(FIRST)} {rng.choice(LAST)}',req,applied.isoformat(),rng.choice(['Referral','Campus','LinkedIn','Careers site']),stage,offer.isoformat() if offer and offer<=end else None,hired.isoformat() if hired and hired<=end else None,'',None,rng.randrange(12,91)*100))
    for kind,stages in WORKFLOWS.items():
        db.execute('INSERT INTO workflow VALUES(?,?,?,?)',(kind,json.dumps(stages),3,0))
    for kind,labels in [('Onboarding',['Verify joining documents','Complete IT induction','Read people policies']),('Offboarding',['Return equipment','Complete handover','Confirm final paperwork'])]:
        for label in labels:
            db.execute('INSERT INTO task(employee,kind,label,owner) VALUES(?,?,?,?)',('E0011',kind,label,'employee' if kind=='Onboarding' else 'hr'))
    for category,summary in [('Integration','Attendance feed contains an unknown employee ID'),('Access','Manager cannot open a newly assigned direct report'),('Data quality','Legacy import contains duplicate employee IDs')]:
        db.execute('INSERT INTO incident(employee,category,priority,summary,created,due) VALUES(?,?,?,?,?,?)',('E0011',category,'High',summary,AS_OF,'2026-11-28'))

def connect(path):
    db=sqlite3.connect(path,timeout=20)
    db.row_factory=sqlite3.Row
    db.execute('PRAGMA foreign_keys=ON')
    return db

def initialize(path):
    with connect(path) as db:
        if not db.execute("SELECT 1 FROM sqlite_master WHERE name='employee'").fetchone():
            db.executescript((ROOT/'schema.sql').read_text())
            seed(db)

def export(path):
    with connect(path) as db:
        for table in ['departments','employee','requisition','candidate','attendance','review']:
            rows=db.execute(f'SELECT * FROM {table}')
            with (ROOT/'data'/f'{table}.csv').open('w',encoding='utf-8',newline='') as output:
                writer=csv.writer(output)
                writer.writerow([column[0] for column in rows.description])
                writer.writerows(rows)
    (ROOT/'data'/'legacy-employees.csv').write_text('Staff Number,Full Name,Team,Role,Start Date,Annual CTC\nL0001,Nisha Bendre,Operations,Coordinator,26/11/2026,650000\nL0002,Om Sathe,Unknown,Analyst,26/11/2026,720000\nL0001,Ria Kale,People,Analyst,26/11/2026,580000\n', encoding='utf-8')

if __name__=='__main__':
    path=ROOT/'peepsiq.sqlite'
    initialize(path)
    export(path)
