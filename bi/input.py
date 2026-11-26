"""Write semantic-model inputs from a clean, read-only seed snapshot."""
import csv
import json
from calendar import monthrange
from pathlib import Path

from app import metrics
from seed import AS_OF, ROOT, connect

def run():
    with connect(ROOT/'peepsiq.sqlite') as db:
        dataset={}
        for name in ['employee','candidate','departments','requisition','attendance','review','balance']:
            cols=db.execute(f'SELECT * FROM {name}')
            header=[d[0] for d in cols.description]
            dataset[name]=[header,*[list(r) for r in cols]]
        dataset['legacy']=list(csv.reader((ROOT/'data'/'legacy-employees.csv').open()))
        dataset['monthly']=[]
        depts=[0]+[r[0] for r in db.execute('SELECT id FROM departments')]
        for year,end_month in [(2025,12),(2026,11)]:
            for month in range(1,end_month+1):
                last=min(f'{year}-{month:02d}-{monthrange(year,month)[1]}',AS_OF)
                for dept in depts:
                    dataset['monthly'].append({'month':last[:7],'department_id':dept,**metrics(db,last,dept)})
        dataset['quality']={}
        dataset['quality']['foreign_key_errors']=len(db.execute('PRAGMA foreign_key_check').fetchall())
        dataset['quality']['employee_count']=len(dataset['employee'])-1
        dataset['quality']['candidate_count']=len(dataset['candidate'])-1
        dataset['quality']['departments']=len(depts)-1
        dataset['quality']['attendance_rows']=len(dataset['attendance'])-1
        dataset['quality']['review_rows']=len(dataset['review'])-1
        dataset['quality']['end_date']=AS_OF
    (ROOT/'data'/'quality.json').write_text(json.dumps(dataset['quality'],indent=2)+'\n')
    with (ROOT/'bi'/'monthly-kpis.csv').open('w',newline='') as handle:
        writer=csv.DictWriter(handle,fieldnames=list(dataset['monthly'][0]))
        writer.writeheader();writer.writerows(dataset['monthly'])
    (ROOT/'outputs'/'release'/'workbook-input.json').write_text(json.dumps(dataset))

if __name__=='__main__':
    run()
