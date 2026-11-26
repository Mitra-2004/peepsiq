"""Exercise the recruiter experience via Chromium and capture product screens."""
import json
import os
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]
BASE=os.getenv('PEEPSIQ_TEST_URL','http://127.0.0.1:8765')
OUT=ROOT/'docs'/'screenshots'
OUT.mkdir(exist_ok=True)
evidence=[]
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH','/usr/bin/chromium'),args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1440,'height':1000})
    errors=[]
    page.on('pageerror',lambda error: errors.append(str(error)))
    page.goto(BASE)
    page.get_by_role('heading',name='People operations. Connected.').wait_for()
    assert page.locator('html').get_attribute('data-theme')=='dark'
    page.screenshot(path=OUT/'recruiter-demo.png')
    page.get_by_role('tab',name='Workforce').press('ArrowRight')
    page.get_by_role('heading',name='Recruiting pipeline').wait_for()
    page.get_by_role('tab',name='HRIT').click()
    page.get_by_role('heading',name='HRIT Control Centre').wait_for()
    page.get_by_role('button',name='Enter recruiter demo').click()
    page.get_by_role('heading',name='Workforce overview').wait_for()
    page.screenshot(path=OUT/'workforce-overview.png')
    page.keyboard.press('Control+k')
    page.get_by_role('searchbox').fill('E0011')
    page.get_by_role('button',name='E0011').click()
    page.get_by_text('Leave balance',exact=True).wait_for()
    page.get_by_role('button',name='Close').click()
    page.get_by_role('link',name='Recruiting',exact=True).click()
    page.get_by_role('heading',name='Recruiting',exact=True).wait_for()
    page.screenshot(path=OUT/'recruiting.png')
    page.get_by_role('button',name='Add candidate').click()
    page.get_by_label('Candidate name').fill('Browser QA Candidate')
    page.get_by_role('button',name='Save changes').click()
    page.get_by_role('button',name='Browser QA Candidate').wait_for()
    page.locator('select[name=role]').select_option('hrit')
    page.get_by_role('link',name='HRIT Control Centre').click()
    page.get_by_role('heading',name='HRIT Control Centre').wait_for()
    page.screenshot(path=OUT/'hrit-control-centre.png')
    page.get_by_role('button',name='Import legacy data').click()
    page.get_by_label('Legacy file').set_input_files(ROOT/'data'/'legacy-employees.csv')
    page.get_by_role('button',name='Validate preview').click()
    page.get_by_text('1 valid · 2 rejected').wait_for()
    page.get_by_role('button',name='Close').click()
    page.get_by_role('button',name='Toggle color theme').click()
    assert page.locator('html').get_attribute('data-theme')=='light'
    page.reload()
    page.get_by_role('heading',name='HRIT Control Centre').wait_for()
    assert page.locator('html').get_attribute('data-theme')=='light'
    page.set_viewport_size({'width':390,'height':844})
    page.get_by_role('button',name='Toggle navigation').click()
    page.get_by_role('link',name='Service desk').click()
    page.get_by_role('heading',name='Service desk').wait_for()
    assert page.evaluate('document.documentElement.scrollWidth===window.innerWidth')
    assert not errors,errors
    evidence.append({'id':'UAT-10','module':'Chromium','scenario':'Recruiter entry, keyboard search, candidate creation, migration preview, theme persistence and mobile navigation',
                     'actual':'All six browser interactions completed. 1440px desktop and 390px mobile. No uncaught page errors.','status':'PASS'})
(ROOT/'tests'/'browser-evidence.json').write_text(json.dumps(evidence,indent=2)+'\n')
print(evidence[0]['actual'])
