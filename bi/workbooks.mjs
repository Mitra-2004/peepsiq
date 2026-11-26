import fs from 'node:fs/promises';
import path from 'node:path';
import {Workbook,SpreadsheetFile} from '@oai/artifact-tool';
const base=path.resolve(process.argv[2]);
const mode=process.argv[3];
const d=JSON.parse(await fs.readFile(path.join(base,'outputs/release/workbook-input.json'),'utf8'));
const color={ink:'#15392C',accent:'#187654',soft:'#DDEFE3',muted:'#466856',white:'#FFFFFF'};
const prepare=(w,name)=>{const s=w.worksheets.add(name);s.showGridLines=false;return s;};
const save=async(w,dir,name)=>{const out=await SpreadsheetFile.exportXlsx(w);await out.save(path.join(base,dir,name));};
const width=(s,col,n)=>{s.getRange(col).format.columnWidthPx=n;};
const write=(s,row,col,data)=>s.getRangeByIndexes(row,col,data.length,data[0].length).values=data;
function formatHeader(s,range){
  const r=s.getRange(range);
  r.format.fill=color.ink;r.format.font.color=color.white;r.format.font.bold=true;
  r.format.rowHeight=24;r.format.verticalAlignment='center';
}
function title(s,value,subtitle){
  s.getRange('A1:G1').merge();s.getRange('A1').values=[[value]];
  formatHeader(s,'A1:G1');s.getRange('A1:G1').format.rowHeight=37;s.getRange('A1').format.font.size=19;
  s.getRange('A2:G2').merge();s.getRange('A2').values=[[subtitle]];
  s.getRange('A2:G2').format.fill=color.soft;s.getRange('A2:G2').format.font.color=color.ink;
  s.getRange('A2:G2').format.rowHeight=24;
}
function tab(s,name,data,maxWidth=145){
  const size=data[0].length;
  write(s,0,0,data);
  const range=s.getRangeByIndexes(0,0,data.length,size);
  const t=s.tables.add(range.address.split('!').at(-1),true,name);
  t.style='TableStyleMedium4';
  s.getRangeByIndexes(0,0,1,size).format.rowHeight=24;
  s.freezePanes.freezeRows(1);
  for(let i=0;i<size;i++) s.getRangeByIndexes(0,i,1,1).format.columnWidthPx=maxWidth;
}
if(mode==='sample'){
  const w=Workbook.create();
  const s=prepare(w,'Legacy employees');
  tab(s,'LegacyEmployeeInput',d.legacy,135);
  await save(w,'data','legacy-employees.xlsx');
}
if(mode==='mis'){
  const w=Workbook.create();
  const dash=prepare(w,'Executive MIS');
  const monthly=prepare(w,'Monthly KPIs');
  const dep=prepare(w,'Department MIS');
  const ee=prepare(w,'Employee master');
  const candidates=prepare(w,'Recruitment tracker');
  const att=prepare(w,'Attendance');
  const bal=prepare(w,'Leave balances');
  const payroll=prepare(w,'Payroll analysis');
  const attrition=prepare(w,'Attrition analysis');
  const reviews=prepare(w,'Performance');
  const kpi=prepare(w,'KPI definitions');
  const keys=['month','department_id','active','opening','hires','exits','turnover','retention','payroll','budget','variance','absence','time_to_hire','time_to_fill','cost_per_hire','conversion','offer_acceptance','satisfaction','tenure'];
  const history=d.monthly.filter(r=>r.department_id===0);
  const dept=d.monthly.filter(r=>r.department_id>0&&r.month==='2026-11');
  tab(monthly,'MonthlyMetrics',[keys,...history.map(r=>keys.map(k=>r[k]))],115);
  tab(dep,'DepartmentMetrics',[keys,...dept.map(r=>keys.map(k=>r[k]))],115);
  tab(ee,'EmployeeMaster',d.employee,133);
  tab(candidates,'Applications',d.candidate,125);
  tab(att,'MonthlyAttendance',d.attendance,113);
  tab(bal,'CurrentLeave',d.balance,125);
  tab(reviews,'PerformanceReviews',d.review,125);
  const depNames=Object.fromEntries(d.departments.slice(1).map(r=>[r[0],r[1]]));
  tab(payroll,'PayrollSnapshot',[['Department','Annual CTC proxy','Monthly gross','Budget','Variance'],...dept.map(r=>[depNames[r.department_id],null,r.payroll,r.budget,null])],142);
  payroll.getRange('B2:B11').formulas=dept.map((_,i)=>[`=C${i+2}*12`]);
  payroll.getRange('E2:E11').formulas=dept.map((_,i)=>[`=C${i+2}-D${i+2}`]);
  payroll.getRange('B2:E11').setNumberFormat('#,##0;[Red](#,##0)');
  tab(attrition,'AttritionSnapshot',[['Department','Opening','Closing','Exits','Turnover %','Retention %'],...dept.map(r=>[depNames[r.department_id],r.opening,r.active,r.exits,null,r.retention])],130);
  attrition.getRange('E2:E11').formulas=dept.map((_,i)=>[`=IFERROR(ROUND(200*D${i+2}/(B${i+2}+C${i+2}),1),"")`]);
  const definitions=[
    ['Active headcount','Joined by closing date and no exit on or before closing date.'],
    ['Turnover','Exits / average of opening and closing population × 100.'],
    ['Retention','Opening cohort active at close / opening cohort × 100.'],
    ['Time to hire','Mean hire date less application date among selected applicants hired by cutoff.'],
    ['Time to fill','Mean hire date less requisition opening date, evaluated per qualifying hire.'],
    ['Cost per hire','Applications attributed spend / qualified hires.'],
    ['Offer acceptance','Hired / offered among month’s applicants through cutoff.'],
    ['Recruitment conversion','Hired / applications in the selected application month.'],
    ['Absence rate','Recorded absent / recorded scheduled days × 100.'],
    ['Payroll variance','Active annual CTC divided by 12, truncated to INR, less monthly budget.'],
    ['Source refresh','Monthly snapshots are generated from SQL using the same calculation function as the application.'],
  ];
  tab(kpi,'KPIDictionary',[['Metric','Definition'],...definitions],150);
  width(kpi,'B:B',675);
  title(dash,'PeepsIQ | Human Resources MIS','Asterline Services · Synthetic HR reporting through 26 November 2026');
  width(dash,'A:A',186);width(dash,'B:B',100);width(dash,'C:C',270);width(dash,'D:G',96);
  dash.getRange('A4:C5').values=[['Reporting month','2026-11','Choose a month from the list'],['Scope','Company','All 10 departments']];
  dash.getRange('B4').dataValidation={rule:{type:'list',values:history.map(r=>r.month)}};
  formatHeader(dash,'A7:C7');
  write(dash,6,0,[['Metric','Result','Interpretation']]);
  const labelRows=[
    ['Active headcount','C','Employees active at reporting close'],
    ['Employee hires','E','Joined within reporting window'],
    ['Employee exits','F','Separated within reporting window'],
    ['Turnover (%)','G','Exits ÷ average headcount'],
    ['Retention (%)','H','Share of opening cohort retained'],
    ['Absence rate (%)','L','Absent ÷ scheduled days'],
    ['Time to hire (days)','M','Mean application-to-hire days'],
    ['Payroll (₹)','I','Illustrative monthly annualized CTC'],
    ['Budget variance (₹)','K','Payroll less monthly budget'],
  ];
  write(dash,7,0,labelRows.map(([label,,note])=>[label,null,note]));
  dash.getRange('B8:B16').formulas=labelRows.map(([,c])=>[`=IFERROR(IF(COUNT(INDEX('Monthly KPIs'!${c}$2:${c}$24,MATCH(B$4,'Monthly KPIs'!A$2:A$24,0)))=0,"",INDEX('Monthly KPIs'!${c}$2:${c}$24,MATCH(B$4,'Monthly KPIs'!A$2:A$24,0))),"")`]);
  dash.getRange('B8:B16').format.fill=color.soft;
  dash.getRange('B15:B16').setNumberFormat('#,##0;[Red](#,##0)');
  write(dash,18,0,[['Month','Active headcount'],...history.slice(-6).map(r=>[r.month,r.active])]);
  formatHeader(dash,'A19:B19');
  const chart=dash.charts.add('line',dash.getRange('A19:B25'));chart.title='Active headcount · six months';chart.setPosition('D7','H24');
  w.recalculate();
  const verified=dash.getRange('B8:B16').values.flat();
  const expected=[history.at(-1).active,history.at(-1).hires,history.at(-1).exits,history.at(-1).turnover,history.at(-1).retention,history.at(-1).absence,history.at(-1).time_to_hire??'',history.at(-1).payroll,history.at(-1).variance];
  if(JSON.stringify(verified)!==JSON.stringify(expected)) throw Error(JSON.stringify({verified,expected}));
  await save(w,'docs','PeepsIQ-HR-MIS.xlsx');
  await fs.writeFile(path.join(base,'tests','workbook-evidence.json'),JSON.stringify({verified,expected}));
}
if(mode==='uat'){
  const w=Workbook.create();
  const cases=prepare(w,'Acceptance cases');
  const defects=prepare(w,'Defect tracker');
  const source=[];
  for(const e of ['api-evidence.json','browser-evidence.json']){
    source.push(...JSON.parse(await fs.readFile(path.join(base,'tests',e),'utf8')));
  }
  const expected=[
    'Permit only scoped records and role operations.','Results reconcile to independent SQL checks.','Create one linked employee and onboarding requests only after successful hire.',
    'Deduct balance once, following final approval.','Record effective history, protect salary and persist separation.',
    'Apply saved threshold and deadline to new requests.','Support both formats, reject invalid rows, and import only valid IDs.',
    'Log failure and retry, reconcile valid results.','Require root cause and resolution before closure.','Render key views and execute core browser interactions.',
    'Overview dashboard equals current seed data.','Interactive report runs and drill-through filters correctly.','Hosted URL responds and hosted write tests pass.',
  ];
  const pre=[
    'Fresh database; no session.','Fresh seed; sign in as HR.','Sign in as HR; open requisition available.','Sign in as employee; positive balance.','HR and Engineering manager roles.',
    'Sign in as HRIT.','CSV and XLSX sample files available.','Sign in as HRIT; run two attendance payloads.','Employee and HRIT roles.','Chromium; private demo process.',
    'Generated HR MIS workbook.','Supported Power BI authoring environment.','Public deployment approved and provisioned.',
  ];
  const steps=[
    'Request employee records before signing in; switch to employee, manager and HRIT; attempt restricted views.',
    'Read overview and SQL tables; compare count and absence; apply department filter; export attendance.',
    'Add candidate; attempt stage jump; advance each stage; inspect linked employee and onboarding checklist; resubmit hire.',
    'Submit over balance and valid requests; attempt wrong approver; approve as manager and HR; read balance; repeat decision.',
    'Create and promote employee; inspect dated history; view as manager; submit and approve offboarding.',
    'Submit repeated approvers; save new deadline and short leave setting; file one-day leave.',
    'Preview both files; commit Excel; open imported employee; repeat import.',
    'Run invalid attendance and retry; run valid attendance; sync payroll; inspect feed and audit.',
    'Create employee incident; test employee closure; test admin closure without evidence; add root cause and close.',
    'Enter demo; search for E0011; add candidate; sync payroll; raise incident; reload dark mode; validate uploaded Excel sample.',
    'Recalculate workbook and compare nine November formulas to seed calculations.',
    'Open Power BI report, filter and drill through.', 'Visit public demo and rerun hire, approvals, migration and permissions.',
  ];
  source.push({id:'UAT-11',module:'Excel',scenario:'Nine November dashboard formula values',actual:'Formula cache reconciled to SQL-derived input: '+(await fs.readFile(path.join(base,'tests','workbook-evidence.json'),'utf8')),status:'PASS'});
  source.push({id:'UAT-12',module:'Power BI',scenario:'Report rendering and drill-through',actual:'Power BI dataset and DAX supplied. Desktop report and interactions were unavailable for verification.',status:'NOT VERIFIED'});
  source.push({id:'UAT-13',module:'Deployment',scenario:'Live public smoke test',actual:'Verified on the public Vercel deployment. Hire and onboarding, leave approvals, browser isolation, migration, payroll export, and downloads passed.',status:'PASS'});
  const req=['R-01','R-02','R-03','R-04','R-05','R-04','R-06','R-07','R-08','R-09','R-10','R-11','R-12'];
  tab(cases,'AcceptanceCases', [['Test ID','Requirement','Module','Scenario','Preconditions','Test steps','Expected','Actual','Status','Defect ID','Severity','Resolution notes','Retest status'],...source.map((r,i)=>[r.id,req[i],r.module,r.scenario,pre[i],steps[i],expected[i],r.actual,r.status,i===4?'D-01':null,i===4?'High':null,i===4?'Redacted CTC history by role':null,r.status==='PASS'?'PASS':null])],120);
  cases.getRange('D2:H14').format.wrapText=true;
  cases.getRange('A2:M14').format.rowHeight=58;
  width(cases,'D:H',235);width(cases,'L:L',195);
  cases.getRange('I2:I14').dataValidation={rule:{type:'list',values:['PASS','FAIL','NOT VERIFIED']}};
  tab(defects,'Defects',[['Defect ID','Requirement','Severity','Issue','Resolution','Retest'],['D-01','R-01','High','Potential CTC exposure through employee history.','Compensation history redacted in non-HR profile responses.','PASS · UAT-05']],135);
  width(defects,'D:E',330);
  await save(w,'docs','PeepsIQ-UAT.xlsx');
}
