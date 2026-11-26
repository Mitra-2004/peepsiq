const $ = (q, root=document) => root.querySelector(q);
const main = $('#main');
const dialog = $('#dialog');
const roles = {hr:'HR Administrator',hrit:'HRIT Administrator',manager:'People Manager',employee:'Employee'};
const paths = {
  overview:'M2 10h6V2H2zm10 8h6v-8h-6zM2 18h6v-4H2zm10-12h6V2h-6z',
  people:'M7 9a3 3 0 1 0 0-6 3 3 0 0 0 0 6zm-5 8v-2a5 5 0 0 1 10 0v2m2-12a3 3 0 0 1 0 6m0 2a4 4 0 0 1 4 4',
  recruiting:'M3 5h14v12H3zM7 5V3h6v2M3 9h14m-9 2h4',
  requests:'M5 2h10v16H5zM8 7h4m-4 3h4m-4 3h2',
  workforce:'M2 17h16M4 15v-4m4 4V8m4 7V5m4 10V2',
  attendance:'M3 5h14v13H3zM6 2v5m8-5v5M3 9h14',
  payroll:'M3 5h14v10H3zm7 2a3 3 0 1 0 0 6 3 3 0 0 0 0-6z',
  performance:'M10 2l2.3 5 5.5.6-4 3.7 1 5.5-4.8-2.7-4.8 2.7 1-5.5-4-3.7L7.7 7z',
  control:'M3 3h14v10H3zm4 14h6m-3-4v4M6 8h1m3 0h1m3 0h1',
  support:'M3 4h14v10H8l-4 3v-3H3zm3 4h8m-8 3h5',
  copilot:'M10 2l2.4 5.6L18 10l-5.6 2.4L10 18l-2.4-5.6L2 10l5.6-2.4z',
  showcase:'M3 4h6a2 2 0 0 1 1 2 2 2 0 0 1 1-2h6v12h-6l-1 1-1-1H3zm7 2v10',
  search:'M8 3a5 5 0 1 0 0 10 5 5 0 0 0 0-10zm4 9 5 5',
  theme:'M15.5 12.5A6 6 0 0 1 7.5 4a6.5 6.5 0 1 0 8 8.5z',
  menu:'M3 5h14M3 10h14M3 15h14',
  arrow:'M3 10h13m-5-5 5 5-5 5',
  download:'M10 2v10m-4-4 4 4 4-4M3 13v4h14v-4',
  sun:'M10 1v2m0 14v2M1 10h2m14 0h2M4 4l1.4 1.4m9.2 9.2L16 16M4 16l1.4-1.4m9.2-9.2L16 4M14 10a4 4 0 1 1-8 0 4 4 0 0 1 8 0Z',
};
const labels = {overview:'Overview',people:'People directory',recruiting:'Recruiting',requests:'Requests & approvals',workforce:'Workforce intelligence',attendance:'Attendance & leave',payroll:'Compensation',performance:'Performance',control:'HRIT Control Centre',support:'Service desk',copilot:'PeepsAI',showcase:'HRIT capabilities'};
const allowed = {
  hr:['overview','people','recruiting','requests','workforce','attendance','payroll','performance','support','copilot','showcase'],
  hrit:['overview','people','requests','workforce','attendance','performance','control','support','copilot','showcase'],
  manager:['overview','people','requests','workforce','attendance','performance','support','showcase'],
  employee:['people','requests','support','showcase'],
};
const stages=['Applied','Screening','Shortlisted','Interview','Offer','Hired'];
const state={role:null,employee:null,departments:[],month:'2026-11',department:0,query:'',stage:'',migration:null};
let toastTimer;
let renderVersion=0;
let switchingRole=false;
const html = v => String(v ?? '—').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const icon = n => `<span class="icon"><svg viewBox="0 0 20 20" aria-hidden="true"><path d="${paths[n]||paths.overview}"/></svg></span>`;
const number = v => v==null?'—':new Intl.NumberFormat('en-IN').format(v);
const money = v => v==null?'—':'₹'+number(v);
const shortMoney = v => v==null?'—': '₹'+(v/100000).toFixed(1)+'L';
const percent = v => v==null?'—':v+'%';
const text = (q,value) => { $(q).textContent=value; };
const path = () => location.hash.slice(1) || (state.role==='employee'?'people':'overview');
const go = page => { if(path()===page) render(); else location.hash=page; };
const tag = v => `<span class="tag ${/error|reject|failed|critical|partial|withdraw/i.test(String(v))?'warn':''}">${html(v)}</span>`;
const field = (label,input,wide=false) => `<label class="field ${wide?'wide':''}">${html(label)}${input}</label>`;
const input = (name,value='',type='text',attrs='') => `<input name="${name}" value="${html(value)}" type="${type}" ${attrs}>`;
const area = (name,value='') => `<textarea name="${name}" rows="3">${html(value)}</textarea>`;
const select = (name,options,selected) => `<select name="${name}">${options.map(([v,l])=>`<option value="${html(v)}" ${String(v)===String(selected)?'selected':''}>${html(l)}</option>`).join('')}</select>`;
const options = list => list.map(x=>[x,x]);
const departments = () => state.departments.map(d=>[d.id,d.name]);
const btn = (label,attrs='',style='') => `<button type="button" class="btn ${style}" ${attrs}>${label}</button>`;
const head = (title,desc,actions='') => `<div class="page-head"><div><h1>${title}</h1><p>${desc}</p></div><div class="actions">${actions}</div></div>`;
const panel = (title,body,summary='') => `<section class="panel"><h2>${title}</h2>${summary?`<p class="muted">${summary}</p>`:''}${body}</section>`;
const linkButton = (label,url) => `<a class="btn" href="${url}">${label}</a>`;
const cell = data => html(data);
const table = (heads,items,make) => items.length?`<div class="table-wrap" tabindex="0" role="region" aria-label="${html(heads.join(', '))}"><table><thead><tr>${heads.map(h=>`<th scope="col">${html(h)}</th>`).join('')}</tr></thead><tbody>${items.map(item=>`<tr>${make(item).map(c=>`<td>${c}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`:'<div class="empty">No records match this view.</div>';
function notice(message){
  text('#toast',message); clearTimeout(toastTimer);
  toastTimer=setTimeout(()=>text('#toast',''),3600);
}
async function api(url,body){
  const init = body===undefined?{}:{method:'POST',body:body instanceof FormData?body:JSON.stringify(body),headers:body instanceof FormData?{}:{'Content-Type':'application/json'}};
  const r=await fetch('/api'+url,init);
  const d=await r.json();
  if(!r.ok) throw Error(typeof d.detail==='string'?d.detail:'Check the supplied values and try again.');
  return d;
}
function openDialog(title,body,fn,label='Save changes'){
  if(dialog.open) dialog.close();
  $('#dialog-content').innerHTML=`<div class="dialog-head"><h2 id="dialog-title">${title}</h2>${btn('Close','data-close','small')}</div>${fn?`<form id="dialog-form">${body}<p class="error" role="alert"></p><button class="btn primary" type="submit">${label}</button></form>`:body}`;
  $('[data-close]',dialog).onclick=()=>dialog.close();
  if(fn) $('#dialog-form').onsubmit=async e=>{
    e.preventDefault();
    const submit=e.submitter; submit.disabled=true;
    try{
      await fn(new FormData(e.target));
      dialog.close();
    }catch(error){$('.error',dialog).textContent=error.message;}
    finally{submit.disabled=false;}
  };
  dialog.showModal();
}
async function switchRole(role,destination){
  if(switchingRole) return;
  switchingRole=true;
  try{
    await api('/session',{role});
    Object.assign(state,await api('/bootstrap'),{query:'',department:0,stage:'',migration:null});
    if(destination) go(destination);
    else if(path()==='showcase' || !allowed[role].includes(path())) go(role==='employee'?'people':'overview');
    else render();
  } finally {
    switchingRole=false;
  }
}
const themeKey='peepsiq.appearance';
document.documentElement.dataset.theme=localStorage.getItem(themeKey)==='light'?'light':'dark';
const isDark=()=>document.documentElement.dataset.theme==='dark';
const brand = () => `<a class="brand" href="#showcase" aria-label="PeepsIQ home"><img src="/assets/brand.svg" alt="" width="32" height="32">PeepsIQ</a>`;
const themeButton = () => btn(icon(isDark()?'sun':'theme'),'id="theme" aria-label="Toggle color theme"','icon-button');
function connectTheme(){
  const toggle=$('#theme');
  toggle.onclick=()=>{
    const theme=isDark()?'light':'dark';
    document.documentElement.dataset.theme=theme;
    localStorage.setItem(themeKey,theme);
    toggle.innerHTML=icon(isDark()?'sun':'theme');
  };
}
function shell(page){
  const showcaseMode=page==='showcase';
  $('#shell').classList.toggle('site',showcaseMode);
  main.classList.toggle('site-content',showcaseMode);
  $('#sidebar').classList.remove('show');
  if(showcaseMode){
    $('#sidebar').innerHTML='';
    $('#top').innerHTML=`<div class="site-nav">${brand()}<nav class="site-nav-links" aria-label="Case study"><button data-jump="walkthrough">Walkthrough</button><button data-jump="capabilities">Architecture</button><button data-jump="evidence">Evidence</button></nav><div class="top-right">${themeButton()}${btn('Open workspace '+icon('arrow'),'id="open-workspace"','primary')}</div></div>`;
    $('#top').querySelectorAll('[data-jump]').forEach(button=>button.onclick=()=>jumpTo(button.dataset.jump));
    $('#open-workspace').onclick=e=>enterDemo(e.currentTarget,state.role||'hr');
  } else {
    const groups=[['Workspace',['overview','people','recruiting','requests']],['Insights',['workforce','attendance','payroll','performance','copilot']],['Administration',['control','support','showcase']]];
    $('#sidebar').innerHTML=`${brand()}<div class="tenant"><span class="tenant-initials" aria-hidden="true">AS</span><div><strong>Asterline Services</strong><span class="muted">Demo organization</span></div></div><nav>${groups.map(([group,ids])=>{const active=ids.filter(id=>allowed[state.role].includes(id));return active.length?`<h2>${group}</h2>${active.map(id=>`<a class="nav-item" href="#${id}" ${page===id?'aria-current="page"':''}>${icon(id)}${labels[id]}</a>`).join('')}`:'';}).join('')}</nav><div class="sidefoot"><span class="status-dot"></span>Synthetic demo</div>`;
    $('#top').innerHTML=`<div class="top-left">${btn(icon('menu'),'id="menu" aria-controls="sidebar" aria-expanded="false" aria-label="Toggle navigation"','mobile icon-button')}<span class="crumb">Workspace <span aria-hidden="true">/</span></span><strong>${labels[page]}</strong></div><div class="top-right">${btn(icon('search')+'<span class="search-label">Search</span> <kbd>Ctrl K</kbd>','id="search" aria-label="Open search"')}${themeButton()}<label class="role-select"><span class="sr-only">Demo role</span>${select('role',Object.entries(roles),state.role)}</label></div>`;
    $('#search').onclick=palette;
    $('#menu').onclick=e=>e.currentTarget.setAttribute('aria-expanded',String($('#sidebar').classList.toggle('show')));
    const chooser=$('[name=role]');
    chooser.onchange=async()=>{
      chooser.disabled=true;
      try{await switchRole(chooser.value);}
      catch(error){chooser.value=state.role;notice(error.message);}
      finally{chooser.disabled=false;}
    };
  }
  connectTheme();
  $('#footer').innerHTML=`<span>${showcaseMode?'PeepsIQ · A case study by Ved Khairnar':'PeepsIQ · Synthetic HR data'}</span><span>Reporting snapshot · 26 Nov 2026</span>`;
}
function jumpTo(id){
  const section=document.getElementById(id);
  if(!section) return;
  section.focus({preventScroll:true});
  section.scrollIntoView({behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth'});
}
async function enterDemo(button,role,page=role==='employee'?'people':'overview'){
  button.disabled=true;
  button.setAttribute('aria-busy','true');
  try{await switchRole(role,page);}
  catch(error){notice(error.message);}
  finally{button.disabled=false;button.removeAttribute('aria-busy');}
}
function palette(){
  openDialog('Search PeepsIQ',`<label class="field">Find a workspace page or employee<input id="command" type="search" autofocus></label><div id="results" class="stack" style="margin-top:12px"></div>`);
  let revision=0;
  const output=$('#results');
  const filter=async()=>{
    const current=++revision;
    const q=$('#command').value.trim().toLowerCase();
    let hits=(state.role?allowed[state.role]:['showcase']).filter(k=>labels[k].toLowerCase().includes(q)).map(k=>`<a class="btn" href="#${k}">${labels[k]}</a>`);
    if(q.length>1&&state.role){
      try{
        const result=await api('/employees?query='+encodeURIComponent(q));
        hits.push(...result.slice(0,6).map(r=>btn(html(r.name)+' · '+html(r.id),`data-hit="${html(r.id)}"`)));
      }catch(error){if(current===revision) hits.push(html(error.message));}
    }
    if(current!==revision) return;
    output.innerHTML=hits.join('')||'<div class="empty">No results.</div>';
    output.querySelectorAll('a').forEach(a=>a.onclick=()=>dialog.close());
    output.querySelectorAll('[data-hit]').forEach(b=>b.onclick=()=>profile(b.dataset.hit).catch(e=>notice(e.message)));
  };
  $('#command').oninput=filter;
  $('#command').onkeydown=event=>{
    if(event.key==='ArrowDown'){
      const first=output.querySelector('a,button');
      if(first){event.preventDefault();first.focus();}
    }
  };
  filter();
}
document.addEventListener('keydown',e=>{if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='k'){e.preventDefault();palette();}});
function chart(series,key,title){
  const values=series.map(p=>p[key] ?? 0);
  const low=Math.min(...values);
  const high=Math.max(...values);
  const min=low===high?Math.max(0,low-5):Math.max(0,low-(high-low)*.2);
  const max=low===high?high+5:high+(high-low)*.2;
  const coords=values.map((v,i)=>[38+78*i,145-(v-min)/(max-min)*119]);
  const line=coords.map(p=>p.join(',')).join(' ');
  return `<svg class="chart" viewBox="0 0 462 175" role="group" aria-label="${title}, ${series.map((p,i)=>p.month+' '+values[i]).join(', ')}">
      ${[26,66,105,145].map((y,i)=>`<line class="grid" x1="38" x2="442" y1="${y}" y2="${y}"/><text x="1" y="${y+3}">${Math.round(max-(max-min)*i/3)}</text>`).join('')}
      <polygon class="area" points="38,145 ${line} ${coords.at(-1)[0]},145"/><polyline class="series" points="${line}"/>
      ${coords.map(([x,y],i)=>`<g class="chart-point" tabindex="0" aria-label="${series[i].month} · ${values[i]} active employees"><circle class="chart-hit" cx="${x}" cy="${y}" r="12"/><circle cx="${x}" cy="${y}" r="3.5"/><g class="chart-tip" aria-hidden="true"><rect x="${x-22}" y="${Math.max(1,y-26)}" width="44" height="18" rx="4"/><text x="${x}" y="${Math.max(13,y-14)}" text-anchor="middle">${values[i]}</text></g></g><text x="${x}" y="168" text-anchor="middle">${new Date(series[i].month+'-02T00:00:00').toLocaleString('en',{month:'short'})}</text>`).join('')}
    </svg>`;
}
const metric = (label,value,note) => `<div class="metric"><span class="muted">${label}</span><strong class="metric-value">${value}</strong><span class="muted micro">${note}</span></div>`;
async function overview(){
  const d=await api(`/overview?month=${state.month}&department=${state.department}`);
  const x=d.latest;
  const peak=Math.max(1,...d.departments.map(r=>r.active));
  const top=d.departments[0];
  const hero=head('Workforce overview','Headcount, hiring and attendance for your reporting window.',linkButton('Explore workforce '+icon('arrow'),'#workforce'));
  const filters=`<form id="overview-filter" class="toolbar"><label>Period ${input('month',state.month,'month','min="2025-01" max="2026-11" required')}</label>${state.role==='manager'?'':`<label>Department ${select('department',[[0,'All departments'],...departments()],state.department)}</label>`}<button class="btn" type="submit">Apply filters</button></form>`;
  const highlights=`<div class="strip">${metric('Active headcount',number(x.active),`${number(x.hires)} hired · ${number(x.exits)} exited`)}${metric('Turnover',percent(x.turnover),`${percent(x.retention)} opening cohort retained`)}${metric('Time to hire',x.time_to_hire==null?'—':x.time_to_hire+' days',`${number(x.hired)} hires from this period's applicants`)}${metric(x.payroll===undefined?'Absence rate':'Monthly payroll',x.payroll===undefined?percent(x.absence):shortMoney(x.payroll),x.payroll===undefined?`${number(x.absent)} days absent`:`Budget ${shortMoney(x.budget)}`)}</div>`;
  const dept=d.departments.map(r=>{
    const id=state.departments.find(dept=>dept.name===r.name)?.id;
    const label=state.role==='manager'||!id?html(r.name):`<button type="button" class="link" data-department="${id}">${html(r.name)}</button>`;
    return `<div class="bar-row"><span>${label}</span><div class="track" aria-hidden="true"><span style="width:${r.active/peak*100}%"></span></div><strong>${r.active}</strong></div>`;
  }).join('');
  const facts=[['Headcount growth',percent(x.growth)],['Average tenure',x.tenure==null?'—':x.tenure+' years'],['Satisfaction',x.satisfaction==null?'—':x.satisfaction+' / 5'],['Absenteeism',percent(x.absence)],['Time to fill',x.time_to_fill==null?'—':x.time_to_fill+' days'],['Recruitment conversion',percent(x.conversion)],['Offer acceptance',percent(x.offer_acceptance)]];
  facts.push(['Cost per hire',money(x.cost_per_hire)]);
  if(x.variance!==undefined) facts.push(['Payroll budget variance',money(x.variance)]);
  return [hero+filters+highlights+`<div class="split">${panel('Headcount over time',chart(d.series,'active','Active headcount'),'Six month-end snapshots')}${panel('Headcount by department',dept,top?html(top.name)+' has the largest workforce in this view.':'')}</div>`+panel('HR operating metrics',table(['Metric','Value'],facts,r=>r.map(cell))),()=>{
    main.querySelectorAll('[data-department]').forEach(button=>button.onclick=()=>{state.department=button.dataset.department;render();});
    $('#overview-filter').onsubmit=e=>{e.preventDefault();const f=new FormData(e.target);state.month=f.get('month');state.department=f.get('department')||0;render();};
  }];
}
async function profile(id){
  const r=await api('/employees?employee='+encodeURIComponent(id));
  if(Array.isArray(r)) throw Error('Employee is outside this role’s scope.');
  const facts=[['Employee ID',r.id],['Department',r.department_name],['Reports to',r.manager_name],['Location',r.location],['Employment',r.contract],['Joined',r.joined],['Skill',r.skill],['Leave balance',r.balance+' days']];
  if(r.annual_ctc!==undefined) facts.push(['Annual CTC',money(r.annual_ctc)]);
  let supplement='<details><summary>Employment history</summary>'+table(['Effective','Field','Previous','New'],r.history,h=>[h.effective,h.field,h.old,h.new].map(cell))+'</details>';
  supplement+='<details><summary>Attendance and overtime</summary>'+table(['Month','Scheduled','Absent','Overtime'],r.attendance.slice(0,12),p=>[p.month,p.scheduled,p.absent,p.overtime].map(cell))+'</details>';
  supplement+='<details><summary>Performance and training</summary>'+table(['Quarter end','Rating','Goals completed (%)','Training'],r.review.slice(0,6),p=>[p.month,p.rating,p.goals,p.training].map(cell))+'</details>';
  supplement+='<details open><summary>Lifecycle tasks</summary>'+table(['Checklist','Task','Status'],r.task,t=>[cell(t.kind),cell(t.label),t.done?tag('Complete'):state.role==='hr'||state.role==='hrit'||(state.role==='employee'&&t.owner==='employee'&&t.label!=='Verify joining documents')?btn('Complete',`data-task="${t.id}"`,'small'):tag('Pending')])+'</details>';
  if(state.role==='employee'){
    const slip=await api('/payslip');
    supplement+=`<details><summary>Illustrative payslip</summary><p>${html(slip.month)} · Gross ${money(slip.gross)} · Deduction ${money(slip.deduction)} · Net ${money(slip.net)}</p></details>`;
  }
  openDialog(html(r.name),`<p class="muted">${html(r.title)} · ${r.exited?'Separated':'Active'}</p>`+table(['Field','Value'],facts,v=>v.map(cell))+supplement+(state.role==='hr'?btn('Edit record','id="edit-person"','primary'):''));
  const edit=$('#edit-person');
  if(edit) edit.onclick=()=>employeeForm(r);
  dialog.querySelectorAll('[data-task]').forEach(b=>b.onclick=async()=>{try{await api('/tasks/'+b.dataset.task,{});notice('Checklist task completed.');await profile(id);}catch(e){notice(e.message);}});
}
function employeeForm(r={}){
  openDialog(r.id?'Edit employee':'Add employee',`<div class="form-grid">
    ${field('Employee ID',input('id',r.id,'text',r.id?'readonly':'required'))}
    ${field('Full name',input('name',r.name,'text','required'))}
    ${field('Department',select('department',departments(),r.department))}
    ${field('Job title',input('title',r.title,'text','required'))}
    ${field('Start date',input('joined',r.joined||'2026-11-26','date',r.id?'readonly':'required'))}
    ${field('Effective date',input('effective','2026-11-26','date','required'))}
    ${field('Work location',input('location',r.location||'Pune','text','required'))}
    ${field('Contract',select('contract',options(['Permanent','Fixed term','Internship']),r.contract))}
    ${field('Annual CTC (₹)',input('annual_ctc',r.annual_ctc||0,'number','min="0" required'))}</div>`,async f=>{
    await api('/employees',{...Object.fromEntries(f),edit:Boolean(r.id)});notice('Employee record saved.');render();
  });
}
async function people(){
  const r=await api('/employees?query='+encodeURIComponent(state.query)+'&department='+state.department);
  const employee=state.role==='employee';
  const leads=r.filter(x=>!x.manager);
  const org=leads.length?`<details><summary>Organization chart</summary><div class="stack">${leads.map(l=>`<details><summary>${html(l.department_name)} · ${html(l.name)}</summary><p>${r.filter(e=>e.manager===l.id&&!e.exited).length} active direct reports in this view</p><div class="actions">${r.filter(e=>e.manager===l.id&&!e.exited).map(e=>btn(html(e.name),`data-profile="${html(e.id)}"`,'small')).join('')}</div></details>`).join('')}</div></details>`:'';
  return [head(employee?'Employee self-service':state.role==='manager'?'Manager self-service':'People directory',employee?'Open your profile, checklist, training or illustrative payslip.':'Employee master data, reporting lines and lifecycle records.',state.role==='hr'?btn('Add employee','id="new-person"','primary'):'')+
    (employee?'':`<form id="people-filter" class="toolbar">${input('query',state.query,'search','placeholder="Name, ID or title" aria-label="Find employee"')}${select('department',[[0,'All departments'],...departments()],state.department)}<button class="btn">Search</button></form>`)+org+
    table(['Employee','ID','Department','Role','Location','Status'],r,e=>[`<button class="link" data-profile="${html(e.id)}">${html(e.name)}</button>`,cell(e.id),cell(e.department_name),cell(e.title),cell(e.location),tag(e.exited?'Separated':'Active')]),()=>{
      if($('#new-person')) $('#new-person').onclick=()=>employeeForm();
      if($('#people-filter')) $('#people-filter').onsubmit=e=>{e.preventDefault();const f=new FormData(e.target);state.query=f.get('query');state.department=f.get('department');render();};
      main.querySelectorAll('[data-profile]').forEach(b=>b.onclick=()=>profile(b.dataset.profile).catch(e=>notice(e.message)));
    }];
}
async function candidateForm(d,record){
  const c=record||{};
  let next=[];
  if(c.stage&&c.stage!=='Hired') next=['Withdrawn','Rejected'].includes(c.stage)?['Applied']:[stages[stages.indexOf(c.stage)+1],'Rejected','Withdrawn'];
  const history=record?await api('/interviews/'+c.id):[];
  const body=record?`<p class="muted">${html(c.title)} · ${html(c.source)} · Applied ${html(c.applied)}</p><div class="form-grid">
      ${field('Pipeline stage',select('stage',options([c.stage,...next]),c.stage))}
      ${field('Annual CTC if hiring (₹)',input('annual_ctc',0,'number','min="0"'))}
      ${field('Candidate notes',area('notes',c.notes),true)}
      ${field('Interview date and time',input('scheduled','','datetime-local'))}${field('Interviewer',input('interviewer'))}
      ${field('Interview feedback',area('feedback'),true)}</div>
      ${table(['Scheduled','Interviewer','Feedback'],history,h=>[h.scheduled,h.interviewer,h.feedback].map(cell))}${c.employee?`<p>Employee record ${html(c.employee)} created.</p>`:''}`
    :`<div class="form-grid">${field('Candidate name',input('name','','text','required'))}${field('Requisition',select('req',d.requisitions.filter(r=>r.status==='Open').map(r=>[r.id,r.title+' · '+r.department_name+' · #'+r.id])))}${field('Source',select('source',options(['Referral','Campus','LinkedIn','Careers site'])))}</div>`;
  openDialog(record?html(c.name):'Add candidate',body,async f=>{
    await api('/candidates',{...Object.fromEntries(f),id:c.id});
    notice(record?'Candidate saved.':'Candidate added.');render();
  });
}
async function recruiting(){
  const d=await api(`/recruiting?query=${encodeURIComponent(state.query)}&stage=${encodeURIComponent(state.stage)}`);
  const pipeline=`<div class="pipeline">${stages.map(s=>`<button data-stage="${s}" aria-pressed="${state.stage===s}">${s}<strong>${number(d.stages.find(r=>r.stage===s)?.count||0)}</strong></button>`).join('')}</div>`;
  const listing=table(['Candidate','Requisition','Source','Applied','Stage'],d.items,r=>[`<button class="link" data-candidate="${r.id}">${html(r.name)}</button>`,cell(r.title),cell(r.source),cell(r.applied),tag(r.stage)]);
  const req=table(['ID','Requisition','Department','Opened','Status'],d.requisitions,r=>[cell(r.id),cell(r.title),cell(r.department_name),cell(r.opened),tag(r.status)]);
  const src=table(['Source','Applications','Hires','Conversion'],d.sources,r=>[cell(r.source),number(r.applications),number(r.hired),percent((r.hired*100/r.applications).toFixed(1))]);
  return [head('Recruiting','Move applicants through the pipeline and convert hires into HRIS records.',btn('Add candidate','id="new-candidate"','primary'))+pipeline+
    `<form id="recruit-filter" class="toolbar">${input('query',state.query,'search','placeholder="Candidate or role" aria-label="Search recruiting"')}${select('stage',[['','All stages'],...options([...stages,'Rejected','Withdrawn'])],state.stage)}<button class="btn">Filter</button></form>`+
    listing+`<details><summary>Requisitions</summary>${req}</details><details><summary>Recruitment sources</summary>${src}</details>`,()=>{
      $('#new-candidate').onclick=()=>candidateForm(d);
      $('#recruit-filter').onsubmit=e=>{e.preventDefault();const f=new FormData(e.target);state.query=f.get('query');state.stage=f.get('stage');render();};
      main.querySelectorAll('[data-stage]').forEach(b=>b.onclick=()=>{state.stage=state.stage===b.dataset.stage?'':b.dataset.stage;render();});
      main.querySelectorAll('[data-candidate]').forEach(b=>b.onclick=()=>candidateForm(d,d.items.find(r=>r.id===+b.dataset.candidate)).catch(e=>notice(e.message)));
    }];
}
const kinds={employee:['Leave','Profile change','Document verification'],manager:['Leave','Transfer','Requisition','Offboarding'],hr:['Leave','Transfer','Requisition','Offer','Onboarding','Offboarding','Profile change','Document verification'],hrit:['Document verification']};
const requestFields={
  Leave:['Reason for leave','Leave days'],
  Transfer:['Reason for transfer','Target department'],
  Requisition:['Proposed job title','Recruiting budget (₹)'],
  Offer:['Offer notes','Candidate ID'],
  Onboarding:['Onboarding notes',null],
  Offboarding:['Exit classification',null],
  'Profile change':['New work location',null],
  'Document verification':['Document or verification notes',null],
};
async function newRequest(){
  const employees=await api('/employees');
  openDialog('Submit a request',`<div class="form-grid">${field('Request type',select('kind',options(kinds[state.role])))}${field('Employee',select('employee',employees.filter(e=>!e.exited).map(e=>[e.id,e.name+' · '+e.id]),state.employee))}<div id="request-fields" class="field wide"></div></div>`,async f=>{
    await api('/requests',Object.fromEntries(f));notice('Request submitted.');render();
  },'Submit request');
  const kind=$('[name=kind]',dialog);
  const refresh=()=>{
    const [details,amount]=requestFields[kind.value];
    $('#request-fields').innerHTML=field(details,kind.value==='Offboarding'?select('detail',options(['Voluntary','Involuntary'])):input('detail','','text','required'))+
      (amount?field(amount,kind.value==='Transfer'?select('amount',departments()):input('amount','','number','required min="0"')):input('amount',0,'hidden'));
  };
  kind.onchange=refresh;refresh();
}
async function requests(){
  const r=await api('/requests');
  return [head('Requests & approvals','Track workflow stages, ownership, due dates and decisions.',btn('New request','id="new-request"','primary'))+
    (r.length?`<div class="stack">${r.map(x=>`<article class="record"><div class="flex"><h3>#${x.id} · ${html(x.kind)} · ${html(x.name)}</h3>${tag(x.state)}</div>
      <p>${html(x.detail)}${x.kind==='Leave'?' · '+x.amount+' days':''}</p><p class="muted micro">Submitted ${html(x.created)} · Due ${html(x.due)}</p>
      <div class="stages">${x.stages.map((s,i)=>tag(roles[s]+' · '+(i<x.step?'Complete':i===x.step&&x.state==='Rejected'?'Rejected':i===x.step?'Awaiting review':'Queued'))).join('')}</div>
      ${x.history.length?`<details><summary>Approval history</summary>${table(['Approver','Decision','Notes','Recorded'],x.history,h=>[roles[h.stage],h.decision,h.note,h.at].map(cell))}</details>`:''}
      ${x.state==='Pending'&&x.stages[x.step]===state.role?btn('Review',`data-review="${x.id}"`,'small'):''}</article>`).join('')}</div>`:'<div class="empty">No requests yet. Submit one to see its approval stages.</div>'),()=>{
      $('#new-request').onclick=()=>newRequest().catch(e=>notice(e.message));
      main.querySelectorAll('[data-review]').forEach(b=>b.onclick=()=>openDialog('Review request #'+b.dataset.review,`<div class="form-grid">${field('Decision',select('decision',options(['Approve','Reject'])))}${field('Review note',area('note'),true)}</div>`,async f=>{
        const result=await api('/requests/'+b.dataset.review+'/decision',Object.fromEntries(f));notice('Request status: '+result.state+'.');render();
      },'Record decision'));
    }];
}
const summaries={
  workforce:'Department retention, separations, engagement and working hours.',
  attendance:'Monthly scheduled days, absence days and overtime. Leave requests are handled through approvals.',
  payroll:'Illustrative INR payroll, budget and compensation components. For portfolio demonstration.',
  performance:'Quarterly reviews, goal completion and training by department.',
};
const dataCols={
  workforce:{department:'Department',active:'Active',headcount:'Total records',voluntary:'Voluntary exits',involuntary:'Involuntary exits',satisfaction:'Satisfaction / 5',overtime:'Avg overtime'},
  attendance:{month:'Month',department:'Department',scheduled:'Scheduled days',absent:'Absent days',overtime:'Overtime hours',absence:'Absence %'},
  payroll:{department:'Department',active:'Active',annual_ctc:'Annual CTC',gross:'Monthly gross',basic:'Basic',hra:'HRA',allowances:'Allowances',variable:'Variable',deduction:'Deduction',net:'Net',budget:'Budget',variance:'Variance'},
  performance:{month:'Quarter end',department:'Department',rating:'Avg rating / 5',goals:'Goals %',trained:'Training complete',reviewed:'Reviewed'}
};
async function analytics(kind){
  const r=await api('/analytics/'+kind);
  const cols=Object.entries(dataCols[kind]);
  const model=kind==='workforce'?await api('/model'):null;
  return [head(labels[kind],summaries[kind],linkButton('Export CSV','/api/export/'+kind)+(kind==='attendance'?linkButton('Leave requests','#requests'):'') )+
    (kind==='payroll'?'':`<div class="toolbar"><label>Department ${select('analytic-dept',[['','All available departments'],...options([...new Set(r.map(row=>row.department))])])}</label></div>`)+
    '<div id="analytics-table">'+table(cols.map(([,l])=>l),r,row=>cols.map(([key])=>kind==='payroll'&&!['department','active'].includes(key)?money(row[key]):cell(row[key])))+'</div>'+
    (kind==='attendance'?'<details><summary>Illustrative holidays</summary><p>26 January · Republic Day<br>15 August · Independence Day<br>2 October · Gandhi Jayanti</p></details>':'')+
    (model?panel('Attrition model evaluation',`<p>${html(model.selected)} · ${model.test_size} held-out synthetic records</p><div class="strip">${metric('ROC AUC',model.auc,'Held-out ranking')}${metric('Precision',model.precision,'Positive class')}${metric('Recall',model.recall,'Positive class')}${metric('F1 score',model.f1,'Positive class')}</div>
      <details><summary>Confusion matrix and model comparison</summary><p>TN / FP / FN / TP: ${model.confusion.flat().join(' / ')}</p><p>Mean cross-validation ROC AUC: ${Object.entries(model.cross_validation).map(([n,v])=>html(n)+': '+v).join(' · ')}</p></details>
      <details><summary>How a sample prediction was calculated</summary><p>Illustrative input: ${html(model.example.input)}. Model probability: ${model.example.probability}.</p>${table(['Feature','Contribution to log odds'],model.example.contributions,x=>[cell(x.feature),cell(x.effect)])}</details>
      <p class="muted">${html(model.limitations)}</p>`,'An offline model comparison using synthetic feature and outcome patterns.'):''),
    ()=>{
      const selector=$('[name=analytic-dept]');
      if(selector) selector.onchange=()=>$('#analytics-table').innerHTML=table(cols.map(([,l])=>l),r.filter(row=>!selector.value||row.department===selector.value),row=>cols.map(([k])=>cell(row[k])));
    }];
}
function workflowForm(w){
  openDialog(html(w.kind)+' workflow',`<p class="muted">Saved configurations apply to new requests.</p><div class="form-grid">
    ${field('Approver sequence (comma separated)',input('stages',JSON.parse(w.stages).join(', '),'text','required'),true)}
    ${field('Deadline (days)',input('days',w.days,'number','min="1" max="30" required'))}
    ${w.kind==='Leave'?field('Single-stage leave threshold (days)',input('threshold',w.threshold,'number','min="0" max="30"')):input('threshold',0,'hidden')}</div><p class="muted micro">Available roles: manager, hr, hrit.</p>`,async f=>{
    await api('/workflows',{kind:w.kind,days:f.get('days'),threshold:f.get('threshold'),stages:f.get('stages').split(',').map(s=>s.trim())});
    notice('Workflow configuration saved.');render();
  });
}
function migrationResults(r){
  return `<p>${r.valid} valid · ${r.failed} rejected</p>${table(['Row','Employee ID','Name','Result','Details'],r.rows,x=>[cell(x.line),cell(x.id),cell(x.name),tag(x.status),cell(x.detail)])}`;
}
function csvDownload(rows,name){
  const keys=Object.keys(rows[0]||{});
  if(!keys.length) return;
  const quote=v=>{
    let s=String(v??'');
    if(/^[=+@-]/.test(s)) s="'"+s;
    return '"'+s.replaceAll('"','""')+'"';
  };
  const value=[keys,...rows.map(r=>keys.map(k=>r[k]))].map(row=>row.map(quote).join(',')).join('\r\n');
  const url=URL.createObjectURL(new Blob([value],{type:'text/csv'}));
  const link=document.createElement('a');link.href=url;link.download=name;link.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
}
function migrate(){
  const fields=[['id','Staff Number'],['name','Full Name'],['department','Team'],['title','Role'],['joined','Start Date'],['annual_ctc','Annual CTC']];
  openDialog('Import legacy employee data',`<p>Preview your source-to-target mapping and correct rejected rows before importing.</p>
    <div class="actions">${linkButton('Sample CSV','/sample/legacy-employees.csv')}${linkButton('Sample Excel','/sample/legacy-employees.xlsx')}</div>
    <form id="import-form"><div class="form-grid">${field('Legacy file','<input required name="file" type="file" accept=".csv,.xlsx">',true)}
    ${fields.map(([k,l])=>field(k,input(k,l,'text','required'))).join('')}</div>
    <p class="error" role="alert"></p><div class="actions"><button class="btn primary" value="preview">Validate preview</button><button class="btn" value="commit" disabled>Import valid rows</button>${btn('Download errors','id="import-errors" disabled')}</div></form><div id="import-results" style="margin-top:14px"></div>`);
  const form=$('#import-form');
  const commit=$('[value=commit]',form);
  const errors=$('#import-errors');
  let rows=[];
  form.oninput=()=>{commit.disabled=true;errors.disabled=true;$('#import-results').innerHTML='';};
  errors.onclick=()=>csvDownload(rows.filter(r=>r.status==='Error'),'migration-errors.csv');
  form.onsubmit=async e=>{
    e.preventDefault();
    const action=e.submitter.value;
    const f=new FormData(form), payload=new FormData();
    payload.set('file',f.get('file'));
    payload.set('mapping',JSON.stringify(Object.fromEntries(fields.map(([k])=>[k,f.get(k)]))));
    $('.error',form).textContent='';
    e.submitter.disabled=true;
    try{
      const r=await api('/migration?commit='+(action==='commit'),payload);
      rows=r.rows;$('#import-results').innerHTML=migrationResults(r);
      errors.disabled=!r.failed;
      commit.disabled=action==='commit'||!r.valid;
      if(action==='commit'){notice(r.valid+' employee records imported.');render();}
    }catch(error){$('.error',form).textContent=error.message;}
    finally{if(action==='preview')e.submitter.disabled=false;}
  };
}
function syncForm(){
  openDialog('Run a simulated integration',`<div class="form-grid">${field('Data feed',select('kind',options(['Payroll','Attendance'])),true)}<div id="sync-fields" class="field wide"></div></div>`,async f=>{
    const result=await api('/integrations',Object.fromEntries(f));notice(result.status+' · '+result.detail);render();
  },'Run sync');
  const kind=$('[name=kind]',dialog);
  const refresh=()=>$('#sync-fields').innerHTML=kind.value==='Payroll'?'<p>Reconcile active HRIS employees into the separate monthly payroll export table.</p>':
    field('Employee ID',input('employee','E0011','text','required'))+field('Month',input('month','2026-11','month','required'))+
    field('Scheduled days',input('scheduled',21,'number','required'))+field('Absent days',input('absent',1,'number','required'))+field('Overtime hours',input('overtime',4,'number','required'));
  kind.onchange=refresh;refresh();
}
async function control(){
  const d=await api('/control');
  return [head('HRIT Control Centre','Configure approvals, reconcile data feeds and investigate system activity.',btn('Import legacy data','id="migrate"','primary')+btn('Run integration','id="sync"'))+
    `<div class="strip">${metric('Employee records',d.counts.employee,'HRIS master')}${metric('Workflow requests',d.counts.request,'All states')}${metric('Service tickets',d.counts.incident,'All states')}${metric('Missing manager',d.quality.missing_manager,'Non-lead employee records')}</div>`+
    panel('Workflow configuration',table(['Workflow','Approval roles','Deadline','Action'],d.workflows,w=>[cell(w.kind),JSON.parse(w.stages).map(role=>roles[role]).join(' → '),cell(w.days+' days'),btn('Configure',`data-workflow="${html(w.kind)}"`,'small')]),'Approval order is recorded when each request is submitted.')+
    panel('Integration runs',table(['Run','Feed','Status','Records','Detail','Timestamp','Action'],d.integrations,r=>[cell(r.id),cell(r.kind),tag(r.status),cell(r.records),cell(r.detail),cell(r.at),r.status==='Failed'&&r.kind!=='Legacy migration'?btn('Retry',`data-retry="${r.id}"`,'small'):'—'])+linkButton('Download payroll feed','/api/export/payroll-feed'),'Attendance uses structured JSON. Payroll synchronization writes a reconciled downstream table.')+
    panel('Data quality',`<p>${d.quality.foreign_keys} foreign key violations · ${d.quality.duplicate_ids} duplicate IDs · ${d.quality.missing_manager} missing managers</p>`)+
    panel('Audit trail',table(['Role','Action','Target','Timestamp'],d.audit,a=>[roles[a.actor],a.action,a.target,a.at].map(cell)))+
    panel('Demo access matrix',table(['Role','Scope'],Object.entries(roles),([r,label])=>[cell(label),cell(allowed[r].map(k=>labels[k]).join(', '))]),'Permissions are enforced by the API. Demo role access is selectable in the toolbar.'),()=>{
      $('#sync').onclick=syncForm;$('#migrate').onclick=migrate;
      main.querySelectorAll('[data-workflow]').forEach(b=>b.onclick=()=>workflowForm(d.workflows.find(w=>w.kind===b.dataset.workflow)));
      main.querySelectorAll('[data-retry]').forEach(b=>b.onclick=async()=>{try{const r=await api('/integrations',{retry:b.dataset.retry});notice(r.status+' · '+r.detail);render();}catch(e){notice(e.message);}});
    }];
}
function incidentForm(record){
  const body=record?`<p>${html(record.summary)}</p><div class="form-grid">${field('Assigned owner',input('owner',record.owner,'text','required'))}
     ${field('Status',select('state',options(['Open','Investigating','Resolved']),record.state))}
     ${field('Root cause',area('root',record.root),true)}${field('Resolution notes',area('resolution',record.resolution),true)}</div>`:
    `<div class="form-grid">${field('Category',select('category',options(['Integration','Access','Data quality','Leave','Payroll','Workflow','Recruitment'])))}
     ${field('Priority',select('priority',options(['Low','Normal','High','Critical']),'Normal'))}${field('Summary',area('summary'),true)}</div>`;
  openDialog(record?'Triage incident #'+record.id:'Raise a support ticket',body,async f=>{
    await api('/incidents',{...Object.fromEntries(f),id:record?.id});notice('Support ticket saved.');render();
  });
}
async function support(){
  const d=await api('/incidents');
  const admin=['hr','hrit'].includes(state.role);
  return [head('Service desk','Track HR systems requests, triage incidents and record verified resolutions.',btn('Raise ticket','id="new-ticket"','primary'))+
    `<div class="strip">${['Open','Investigating','Resolved'].map(s=>metric(s,d.filter(t=>t.state===s).length,'Visible tickets')).join('')}${metric('High or critical',d.filter(t=>['High','Critical'].includes(t.priority)&&t.state!=='Resolved').length,'Outstanding')}</div>`+
    table(['Ticket','Category','Priority','Owner','Due','State'],d,r=>[
      admin?`<button class="link" data-ticket="${r.id}">#${r.id} · ${html(r.summary)}</button>`:cell('#'+r.id+' · '+r.summary),
      cell(r.category),tag(r.priority),cell(r.owner),cell(r.due),tag(r.state)])+
    panel('Knowledge base','<details><summary>Failed attendance synchronization</summary><p>Compare the employee ID with the HRIS employee master, validate month and absence days, and resubmit. Failed runs remain in the Control Centre for audit.</p></details><details><summary>Leave balance disagreement</summary><p>Check whether all stages were approved. A balance deduction occurs only on final approval. Escalate to HR if the approved amount and balance differ.</p></details>'),()=>{
      $('#new-ticket').onclick=()=>incidentForm();
      main.querySelectorAll('[data-ticket]').forEach(b=>b.onclick=()=>incidentForm(d.find(r=>r.id===+b.dataset.ticket)));
    }];
}
async function copilot(){
  const prompts=[['summary','Summarize November HR performance'],['headcount','How has headcount changed in six months?'],['turnover','Which department has the highest turnover?'],['hiring','What is the average time to hire?'],['source','Which recruitment source converts best?']];
  if(state.role==='hr') prompts.push(['budget','Where is payroll over budget?']);
  return [head('PeepsAI','Read-only, rules-based answers with calculation references.')+
    panel('Ask a supported question',`<form id="ask" class="toolbar">${select('topic',prompts)}<button class="btn primary">Get answer</button></form><p id="answer" role="status"></p><p id="evidence" class="muted"></p>`),()=>{
      $('#ask').onsubmit=async e=>{
        e.preventDefault();const button=e.submitter;button.disabled=true;text('#evidence','');
        try{const d=await api('/copilot?topic='+new FormData(e.target).get('topic'));text('#answer',d.answer);text('#evidence',d.evidence);}
        catch(error){text('#answer',error.message);}
        finally{button.disabled=false;}
      };
    }];
}
const demoScenarios=[
  {title:'Turn an offer into a hire',description:'Advance an offer-stage candidate. The hire creates an employee record, an onboarding request and a checklist.',role:'hr',page:'recruiting',time:'45 sec',icon:'recruiting',action:'Open recruiting'},
  {title:'Follow a leave approval',description:'Submit a request as an employee, then switch to People Manager and HR Administrator to approve it.',role:'employee',page:'requests',time:'50 sec',icon:'requests',action:'Open requests'},
  {title:'Reconcile a legacy import',description:'Validate a sample workbook, import the accepted rows and trace a payroll sync in the audit log.',role:'hrit',page:'control',time:'85 sec',icon:'control',action:'Open Control Centre'},
];
const evidenceFiles=[
  ['Implementation playbook','BRD, functional design, fit-gap and cutover','implementation.md','MD'],
  ['UAT workbook','Test scenarios, outcomes and defect tracker','PeepsIQ-UAT.xlsx','XLSX'],
  ['HR MIS workbook','Department trends, reconciliation and KPI formulas','PeepsIQ-HR-MIS.xlsx','XLSX'],
  ['Executive brief','Findings and recommendations for leadership','executive-brief.pdf','PDF'],
  ['Management review','Presentation for the project sponsor','management-review.pptx','PPTX'],
  ['Walkthrough script','Steps for a three-minute demo','three-minute-demo.md','MD'],
];
const previewTabs=[['overview','Workforce'],['recruiting','Recruiting'],['control','HRIT']];
const previewMonth = date => new Date(date+'-02T00:00:00').toLocaleString('en',{month:'short',year:'numeric'});
function previewPane(id,d){
  if(id==='overview'){
    return `<div class="preview-panel-head"><div><h2>Workforce overview</h2><span>As of ${html(previewMonth(d.as_of.slice(0,7)))}</span></div>${icon('workforce')}</div>
    <div class="preview-metrics"><div><span>Active headcount</span><strong>${number(d.latest.active)}</strong></div><div><span>Turnover</span><strong>${percent(d.latest.turnover)}</strong></div><div><span>Absenteeism</span><strong>${percent(d.latest.absence)}</strong></div></div>
    <div class="preview-chart"><span>Headcount · six reporting periods</span>${chart(d.series,'active','Active headcount')}</div>`;
  }
  if(id==='recruiting'){
    const counts=Object.fromEntries(d.pipeline.map(r=>[r.stage,r.count]));
    const max=Math.max(1,...stages.map(stage=>counts[stage]||0));
    return `<div class="preview-panel-head"><div><h2>Recruiting pipeline</h2><span>${number(d.counts.candidate)} synthetic applications</span></div>${icon('recruiting')}</div>
      <div class="preview-pipeline">${stages.map(stage=>`<div class="bar-row"><span>${stage}</span><div class="track" aria-hidden="true"><span style="width:${(counts[stage]||0)*100/max}%"></span></div><strong>${number(counts[stage]||0)}</strong></div>`).join('')}</div>
      <p class="preview-note">Counts show the current stage of each application.</p>`;
  }
  const systems=[['Workflow configuration',number(d.counts.workflow)+' request types','requests'],['Legacy migration','Excel and CSV validation','people'],['Feed reconciliation','Payroll and attendance','attendance'],['Audit trail','Changes, approvals and sync runs','support']];
  return `<div class="preview-panel-head"><div><h2>HRIT Control Centre</h2><span>System operations for Asterline Services</span></div>${icon('control')}</div><div class="preview-system">${systems.map(([name,description,asset])=>`<div>${icon(asset)}<strong>${name}</strong><span>${description}</span></div>`).join('')}</div>`;
}
function bindPreview(d){
  const tabList=$('.preview-tabs');
  const pane=$('#preview-pane');
  const buttons=[...tabList.querySelectorAll('[role=tab]')];
  function selectPreview(button,focus=false){
    for(const tab of buttons){
      tab.setAttribute('aria-selected',String(tab===button));
      tab.tabIndex=tab===button?0:-1;
    }
    pane.setAttribute('aria-labelledby',button.id);
    pane.innerHTML=previewPane(button.dataset.preview,d);
    if(focus) button.focus();
  }
  for(const button of buttons){
    button.onclick=()=>selectPreview(button);
    button.onkeydown=event=>{
      const index=buttons.indexOf(button);
      const next={ArrowRight:(index+1)%buttons.length,ArrowLeft:(index+buttons.length-1)%buttons.length,Home:0,End:buttons.length-1}[event.key];
      if(next===undefined) return;
      event.preventDefault();
      selectPreview(buttons[next],true);
    };
  }
}
async function showcase(){
  const d=await api('/demo-preview').catch(()=>null);
  const capabilities=[
    ['people','Employee master data','Department, manager, cost centre, employment history and lifecycle tasks.'],
    ['requests','Workflow and access control','Role-scoped approvals, configurable routing and an auditable request history.'],
    ['control','Integrations and migration','Source-to-target mapping, rejected-row review, attendance sync and payroll reconciliation.'],
    ['workforce','Analytics and assurance','Reconciled KPI definitions, Excel reporting, UAT and an explainable synthetic attrition model.'],
  ];
  const content=`
    <section class="showcase-hero">
      <div class="intro">
        <p class="eyebrow"><span class="status-dot"></span> HR technology case study</p>
        <h1>People operations.<br><em>Connected.</em></h1>
        <p class="intro-copy">From accepted offers to payroll reconciliation, explore how Asterline Services runs hiring, employee records and HR workflows in one system.</p>
        <div class="actions hero-actions">${btn('Enter recruiter demo '+icon('arrow'),'data-enter="hr" data-page="overview"','primary')}${btn('See the walkthrough','data-jump="walkthrough"','quiet')}</div>
        <p class="demo-note">No sign-in required. The demo uses fictional records.</p>
      </div>
      <section class="console-preview" aria-label="Workspace preview">
        <div class="console-title"><img src="/assets/brand.svg" alt="" width="22" height="22"><strong>Asterline Services</strong><span>Workspace preview</span></div>
        ${d?`<div class="preview-tabs" role="tablist" aria-label="Preview module">${previewTabs.map(([id,label],i)=>`<button id="preview-tab-${id}" type="button" data-preview="${id}" role="tab" aria-controls="preview-pane" aria-selected="${i===0}" tabindex="${i===0?0:-1}">${icon(id)}${label}</button>`).join('')}</div><div id="preview-pane" class="preview-pane" role="tabpanel" tabindex="0" aria-labelledby="preview-tab-overview">${previewPane('overview',d)}</div>`:'<p class="empty">The preview is unavailable. You can still open the demo workspace.</p>'}
      </section>
    </section>
    ${d?`<dl class="project-scale"><div><dt>Employee records</dt><dd>${number(d.counts.employee)}</dd></div><div><dt>Applications</dt><dd>${number(d.counts.candidate)}</dd></div><div><dt>Departments</dt><dd>${number(d.counts.department)}</dd></div><div><dt>Demo roles</dt><dd>${Object.keys(roles).length}</dd></div></dl>`:''}
    <section id="walkthrough" tabindex="-1" class="editorial-section">
      <div class="section-heading"><span class="eyebrow">Three-minute walkthrough</span><h2>Try the handoffs that matter</h2><p>Open a scenario to start in the right role and module.</p></div>
      <div class="scenarios">${demoScenarios.map(s=>`<article class="scenario"><div class="scenario-icon">${icon(s.icon)}</div><div><span class="scenario-meta">${roles[s.role]} · ${s.time}</span><h3>${s.title}</h3><p>${s.description}</p></div>${btn(s.action+' '+icon('arrow'),`data-enter="${s.role}" data-page="${s.page}"`,'quiet')}</article>`).join('')}</div>
    </section>
    <section id="capabilities" tabindex="-1" class="editorial-section architecture">
      <div class="section-heading"><span class="eyebrow">Technology &amp; HRIT capabilities</span><h2>One employee record, several connected workflows</h2><p>See where people data starts, who can change it, and how it reaches payroll and reporting.</p></div>
      <ol class="system-flow"><li>${icon('recruiting')}<span>Recruiting<small>Offer and hire</small></span></li><li>${icon('people')}<span>Core HRIS<small>Employee record</small></span></li><li>${icon('requests')}<span>Workflows<small>Tasks and approvals</small></span></li><li>${icon('payroll')}<span>Downstream feeds<small>Payroll and reporting</small></span></li></ol>
      <div class="capability-list">${capabilities.map(([asset,title,description])=>`<div>${icon(asset)}<div><h3>${title}</h3><p>${description}</p></div></div>`).join('')}</div>
    </section>
    <section id="evidence" tabindex="-1" class="editorial-section evidence">
      <div class="section-heading"><span class="eyebrow">Project evidence</span><h2>From requirements to UAT</h2><p>Review the decisions, test results and business outputs behind the demo.</p></div>
      <div class="evidence-list">${evidenceFiles.map(([name,description,file,type])=>`<a href="/download/${file}">${icon('download')}<span><strong>${name}</strong><small>${description}</small></span><span class="file-type">${type}</span></a>`).join('')}</div>
    </section>`;
  return [content,()=>{
    if(d) bindPreview(d);
    main.querySelectorAll('[data-enter]').forEach(b=>b.onclick=()=>enterDemo(b,b.dataset.enter,b.dataset.page));
    main.querySelectorAll('[data-jump]').forEach(b=>b.onclick=()=>jumpTo(b.dataset.jump));
  }];
}
const pages={overview,people,recruiting,requests,workforce:()=>analytics('workforce'),attendance:()=>analytics('attendance'),payroll:()=>analytics('payroll'),performance:()=>analytics('performance'),control,support,copilot,showcase};
async function render(resetFocus=false){
  const version=++renderVersion;
  let page=path();
  if(!state.role) page='showcase';
  else if(!allowed[state.role].includes(page)) page=allowed[state.role][0];
  shell(page);
  main.setAttribute('aria-busy','true');
  const pending=setTimeout(()=>{
    if(version===renderVersion) main.innerHTML='<div class="loading-view" role="status"><span class="sr-only">Loading view</span><div></div><div></div><div></div></div>';
  },180);
  try{
    const [content,onReady]=await pages[page]();
    if(version!==renderVersion) return;
    main.innerHTML=content;onReady();
    main.classList.remove('view-enter');
    requestAnimationFrame(()=>{if(version===renderVersion) main.classList.add('view-enter');});
    if(resetFocus){window.scrollTo(0,0);main.focus({preventScroll:true});}
  }catch(error){
    if(version!==renderVersion) return;
    main.innerHTML=head('Unable to open this view',html(error.message),btn('Try again','id="reload"'));
    $('#reload').onclick=()=>render();
  }finally{clearTimeout(pending);if(version===renderVersion) main.removeAttribute('aria-busy');}
}
window.addEventListener('hashchange',()=>{
  if(location.hash==='#main') return;
  state.query='';state.department=0;state.stage='';render(true);
});
try{Object.assign(state,await api('/bootstrap'));}catch{}
render();
