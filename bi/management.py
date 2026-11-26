"""Generate the management brief and deck from the clean synthetic snapshot."""
import json
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.util import Inches, Pt
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak

ROOT=Path(__file__).resolve().parents[1]
DATA=json.loads((ROOT/'outputs'/'release'/'workbook-input.json').read_text())
MODEL=json.loads((ROOT/'data'/'model-results.json').read_text())
MONTH=[r for r in DATA['monthly'] if r['month']=='2026-11']
CO=MONTH[0]
NAMES={r[0]:r[1] for r in DATA['departments'][1:]}
BIGGEST=max(MONTH[1:],key=lambda r:r['variance'])
TOP_EXIT=max(MONTH[1:],key=lambda r:r['turnover'])
HISTORY=[r for r in DATA['monthly'] if r['department_id']==0]
PREV=HISTORY[-2]
CAND=DATA['candidate'][1:]
HIRED=[r for r in CAND if r[7]]
SOURCES={}
for r in CAND:
    count,hires=SOURCES.get(r[4],(0,0))
    SOURCES[r[4]]=count+1,hires+bool(r[7])
SOURCE_TABLE=sorted(SOURCES.items(),key=lambda item:item[1][1]/item[1][0],reverse=True)
INK='#17392D'
ACCENT='#187654'
LIGHT='#E5F1E7'
WHITE='#FFFFFF'
MUTED='#51685A'
FONT_PATH=Path('/usr/share/fonts/truetype/dejavu')
if (FONT_PATH/'DejaVuSans.ttf').exists():
    pdfmetrics.registerFont(TTFont('Brief Sans',str(FONT_PATH/'DejaVuSans.ttf')))
    pdfmetrics.registerFont(TTFont('Brief Sans Bold',str(FONT_PATH/'DejaVuSans-Bold.ttf')))
    REGULAR='Brief Sans'
    BOLD='Brief Sans Bold'
else:
    REGULAR='Helvetica'
    BOLD='Helvetica-Bold'

def inr(v):
    return f'INR {v:,.0f}'

def table(rows,widths):
    t=Table(rows,colWidths=widths,repeatRows=1)
    t.setStyle(TableStyle([
       ('BACKGROUND',(0,0),(-1,0),colors.HexColor(INK)),('TEXTCOLOR',(0,0),(-1,0),colors.white),
       ('FONTNAME',(0,0),(-1,0),BOLD),('FONTNAME',(0,1),(-1,-1),REGULAR),
       ('FONTSIZE',(0,0),(-1,-1),9),('VALIGN',(0,0),(-1,-1),'TOP'),
       ('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.HexColor(LIGHT),colors.HexColor('#F6F8F5')]),
       ('TOPPADDING',(0,0),(-1,-1),9),('BOTTOMPADDING',(0,0),(-1,-1),9)]))
    return t

def pdf():
    styles=getSampleStyleSheet()
    title=ParagraphStyle('TitleCustom',fontName=BOLD,fontSize=31,leading=34,textColor=colors.HexColor(INK),spaceAfter=15)
    label=ParagraphStyle('SectionLabel',fontName=BOLD,fontSize=10,leading=13,textColor=colors.HexColor(ACCENT),spaceAfter=10)
    body=ParagraphStyle('BodyCustom',parent=styles['BodyText'],fontName=REGULAR,fontSize=11,leading=16,textColor=colors.HexColor(INK),spaceAfter=12)
    doc=SimpleDocTemplate(str(ROOT/'docs'/'executive-brief.pdf'),pagesize=A4,rightMargin=44,leftMargin=44,topMargin=44,bottomMargin=43)
    p=lambda text:Paragraph(text,body)
    sec=lambda text:Paragraph(text,label)
    h=lambda text:Paragraph(text,title)
    story=[
      sec('PEEPSIQ / EXECUTIVE HR BRIEF'),
      h('November people operations'),
      p('Asterline Services is a fictional Indian services company. PeepsIQ connects its hiring, employee master data, approvals and reporting so process changes can be traced through the system. This brief reflects the clean synthetic seed through 26 November 2026.'),
      table([['Metric','November','Interpretation'],
             ['Active headcount',CO['active'],f"{PREV['active']} in October"],
             ['Exits and turnover',f"{CO['exits']} / {CO['turnover']}%",'Exits divided by average headcount'],
             ['Opening cohort retained',f"{CO['retention']}%",'Opening employees still active at cutoff'],
             ['Absence rate',f"{CO['absence']}%",f"{CO['absent']} absent / {CO['scheduled']:,} scheduled days"],
             ['Payroll variance',inr(CO['variance']),'Illustrative monthly CTC proxy less budget']], [170,110,225]),
      Spacer(1,20),
      sec('HEADCOUNT AND RETENTION'),
      p(f"{NAMES[TOP_EXIT['department_id']]} had the highest November turnover at {TOP_EXIT['turnover']}% ({TOP_EXIT['exits']} exits). Review the small denominator and exit reasons before choosing a team intervention."),
      sec('RECRUITMENT'),
      p(f'The history contains {len(CAND):,} applications and {len(HIRED)} recorded hires. November had {CO["applications"]} applications and zero hires from that cohort by the cutoff, so that period has no time-to-hire value. Follow the cohort into later reporting periods before inferring a bottleneck.'),
      table([['Source','Applications','Hires','Conversion']]+[[n,a,h,f'{h*100/a:.1f}%'] for n,(a,h) in SOURCE_TABLE],[170,110,110,115]),
      PageBreak(),
      sec('PEEPSIQ / MANAGEMENT ACTIONS'),
      h('What HR should review next'),
      sec('PAYROLL RECONCILIATION'),
      p(f"{NAMES[BIGGEST['department_id']]} had the largest November departmental variance at {inr(BIGGEST['variance'])}. Finance should reconcile active contracts, pay components and budget ownership before attributing the variance to spending behavior."),
      sec('HR OPERATING PLAN'),
      table([['Owner','Action','Review evidence'],
             ['Talent Acquisition','Review cohort by source','Stage aging and qualified hires'],
             ['People Operations','Validate exit classifications','Exit dates, reasons and opening cohort'],
             ['Finance','Reconcile payroll export','Feed counts and approved budgets'],
             ['HRIT','Pilot migration and approval routing','Rejected rows, audit and UAT evidence']], [103,201,201]),
      Spacer(1,20),
      sec('MODEL LIMITS'),
      p(f'The offline attrition example scored {MODEL["auc"]:.3f} held-out ROC AUC and {MODEL["f1"]:.3f} F1 on 150 synthetic records. The features partly inform generated exit labels and the split is not temporal. It offers a model evaluation example and is unsuitable for individual decisions.'),
      sec('SCOPE AND ASSUMPTIONS'),
      p('Rates use documented period cohorts and return blank for zero denominators. Department assignments reflect the current master, and payroll is an illustrative CTC proxy. Benefits such as less manual reconciliation are hypotheses for a pilot. No operational savings were measured.')
    ]
    def footer(canvas,doc):
        canvas.setStrokeColor(colors.HexColor('#D7E4D9'))
        canvas.line(44,34,550,34)
        canvas.setFont(REGULAR,8)
        canvas.setFillColor(colors.HexColor(MUTED))
        canvas.drawString(44,22,'PeepsIQ / Asterline Services / Synthetic data')
        canvas.drawRightString(550,22,str(doc.page))
    doc.build(story,onFirstPage=footer,onLaterPages=footer)

def pptx():
    prs=Presentation()
    prs.slide_width=Inches(13.333)
    prs.slide_height=Inches(7.5)
    def rgb(code): return RGBColor.from_string(code[1:])
    def shape(slide,x,y,w,h,fill):
        s=slide.shapes.add_shape(MSO_SHAPE.RECTANGLE,Inches(x),Inches(y),Inches(w),Inches(h))
        s.fill.solid();s.fill.fore_color.rgb=rgb(fill)
        s.line.fill.background()
    def text(slide,content,x,y,w,h,pt,color=INK,bold=False):
        box=slide.shapes.add_textbox(Inches(x),Inches(y),Inches(w),Inches(h))
        f=box.text_frame
        f.word_wrap=True
        f.margin_left=0;f.margin_right=0;f.margin_top=0;f.margin_bottom=0
        for i,line in enumerate(content.split('\n')):
            para=f.paragraphs[0] if i==0 else f.add_paragraph()
            para.text=line;para.font.name='Aptos';para.font.size=Pt(pt);para.font.bold=bold;para.font.color.rgb=rgb(color)
            para.space_after=Pt(8)
    def page(number,section,title,description):
        slide=prs.slides.add_slide(prs.slide_layouts[6])
        shape(slide,0,0,13.333,7.5,'#F5F8F3')
        shape(slide,0,0,13.333,.15,ACCENT)
        text(slide,section,0.65,0.55,12,.25,12,ACCENT,True)
        text(slide,title,0.65,0.98,12,.7,36,INK,True)
        text(slide,description,.65,1.87,11.8,.72,17,MUTED)
        text(slide,f'PeepsIQ · Asterline Services · Synthetic data                                         {number:02d}',.65,7,12,.22,10,MUTED)
        return slide
    def rows(slide,items):
        for i,(label,value) in enumerate(items):
            y=2.75+i*.93
            shape(slide,.65,y,12,.012,'#C9DBCE')
            text(slide,label,.69,y+.15,3.2,.48,18,INK,True)
            text(slide,value,4.05,y+.15,8.35,.65,17,INK)
    slide=prs.slides.add_slide(prs.slide_layouts[6])
    shape(slide,0,0,13.333,7.5,INK)
    shape(slide,9.25,0,4.083,7.5,'#245442')
    text(slide,'PEEPSIQ',.8,.72,7,.35,15,'#D5EFAA',True)
    text(slide,'From HR spreadsheets\nto an HRIS workflow',.8,1.52,8,2.2,48,WHITE,True)
    text(slide,'Asterline Services\nManagement review · November 2026',.83,4.71,7.8,1.1,22,'#DDEFE3')
    text(slide,'VED KHAIRNAR',.83,6.55,7,.28,12,'#D5EFAA',True)
    n=page(2,'OPERATING MODEL','Where manual handoffs create risk','The case study follows employee records, approvals and financial extracts.')
    rows(n,[('Recruiting','Hire creates the employee record and onboarding checklist together.'),('Approvals','Requests retain their route and decision trail.'),('Data quality','Legacy mapping catches unknown departments and duplicate IDs.'),('Integration','HRIT can reconcile payroll feeds and review failed attendance runs.')])
    n=page(3,'WORKFORCE','Headcount closed at 519','November figures reflect the clean dataset through 26 November.')
    rows(n,[('Headcount',f"{PREV['active']} in October; {CO['active']} through the November cutoff."),('Turnover',f"{CO['exits']} exits; {CO['turnover']}% turnover; {CO['retention']}% opening cohort retained."),('Attendance',f"{CO['absent']} absent days out of {CO['scheduled']:,} scheduled days ({CO['absence']}%)."),('Review',f"Validate exit reasons in {NAMES[TOP_EXIT['department_id']]} before choosing a targeted action.")])
    n=page(4,'RECRUITING','Follow November applicants into December','The reporting cutoff occurs before any November applicants had converted into hires.')
    rows(n,[('Historical volume',f"{len(CAND):,} applications and {len(HIRED)} recorded hires."),('Best source',f"{SOURCE_TABLE[0][0]} led historical conversion at {SOURCE_TABLE[0][1][1]*100/SOURCE_TABLE[0][1][0]:.1f}%."),('November time to hire','Unavailable for the November cohort as of the reporting cutoff.'),('Review','Track stage aging and follow cohort progress before diagnosing a delay.')])
    n=page(5,'FINANCE AND ANALYTICS','Reconcile the payroll variance','Payroll applies an illustrative monthly CTC proxy in INR.')
    rows(n,[('Company variance',f"{inr(CO['variance'])} above the illustrative budget."),('Largest department gap',f"{NAMES[BIGGEST['department_id']]} was {inr(BIGGEST['variance'])} above budget."),('Model evaluation',f"Offline attrition model scored {MODEL['auc']:.3f} AUC on 150 held-out synthetic records."),('Review','Validate expense assumptions and exclude individual attrition predictions from decisions.')])
    n=page(6,'CUTOVER','Pilot with a clear sign-off','Expected process benefits require a measured pilot baseline.')
    rows(n,[('1. Validate','Review employee mapping, approval routing and role scope.'),('2. Rehearse','Preview legacy data and reconcile a payroll dual-run.'),('3. Pilot','Train managers, compare exception counts and record test evidence.'),('4. Stabilize','Review incident trends and compare approval and reporting time against baseline.')])
    prs.save(ROOT/'docs'/'management-review.pptx')

if __name__=='__main__':
    pdf()
    pptx()
