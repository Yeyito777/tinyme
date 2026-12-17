from pathlib import Path
import sys,json
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parent
def verify(path):
    public = path.name == 'public.html'
    with sync_playwright() as p:
        browser=p.chromium.launch(headless=True,args=['--disable-dev-shm-usage'])
        errors=[]
        for width,height in [(1250,990),(390,844)]:
            page=browser.new_page(viewport={'width':width,'height':height})
            page.on('pageerror',lambda err:errors.append(str(err)))
            page.on('request',lambda r:errors.append(r.url) if not r.url.startswith('file:') else None)
            page.goto(path.as_uri(),wait_until='domcontentloaded')
            page.emulate_media(reduced_motion='reduce')
            page.wait_for_selector('#scores tr',timeout=3500)
            print(width,'page',page.evaluate('([document.documentElement.scrollWidth,document.documentElement.scrollHeight])'))
            page.screenshot(path=str(ROOT/f'check-{width}.png'))
            if width==1250:page.locator('#result .panel').screenshot(path=str(ROOT/'summary.png'))
            for metric in ['sample','greedy_hit','baseline','greedy']:
                page.locator('[data-scoring="'+metric+'"]').click()
                assert page.locator('#scores tr').count()==8
            suites=[('switch',160),('pending',216)]
            if not public:suites[:0]=[('actions',56),('casual',72),('haiku',8)]
            for key,n in suites:
                page.select_option('#suite',key)
                assert page.locator('#counter').inner_text()==f'/ {n}' and page.locator('#jump').input_value()=='1'
                page.click('#prev')
                assert page.locator('#jump').input_value()==str(n)
                page.click('#next')
                assert page.locator('#counter').inner_text()==f'/ {n}' and page.locator('#jump').input_value()=='1'
                page.fill('#jump','3')
                page.press('#jump','Enter')
                assert page.locator('#jump').input_value()=='3'
                page.fill('#jump','1')
                page.press('#jump','Enter')
                for step in ('greedy','sample'):
                    page.locator('[data-mode="'+step+'"]').click()
                    assert page.locator('#examples .response').count()==(4 if key in ('casual','haiku') else 8)
                assert page.evaluate('document.documentElement.scrollWidth')<=width,(width,key)
            page.locator('#examples-section').screenshot(path=str(ROOT/f'cases-{width}.png'))
            page.select_option('#suite','pending')
            for run in [5,3,1,4,2]:
                page.select_option('#run',str(run))
                page.fill('#jump','189')
                page.press('#jump','Enter')
                page.click('[data-mode="greedy"]')
                expected='bike' if run==2 else 'car'
                assert page.locator('#examples .response').nth(6).inner_text()==expected
                assert page.evaluate('document.documentElement.scrollWidth')<=width
            for button,group,n in [('door','switch',40),('animal','pending',14)]:
                page.locator(f'[data-suite="{group}"][data-number="{n}"]').click()
                assert page.locator('#suite').input_value()==group
                assert page.locator('#run').input_value()=='1'
                assert page.locator('#jump').input_value()==str(n)
            page.evaluate('document.querySelectorAll("details").forEach(d=>d.open=true)')
            if width<600:
                page.select_option('#toc','mechanism')
                assert page.locator('#toc').input_value()==''
            assert page.evaluate('document.documentElement.scrollWidth')<=width
            assert page.evaluate('Array.from(document.querySelectorAll("nav a")).every(el=>document.querySelector(el.getAttribute("href")))')
            if public or 'tinyme-v3.html' in str(path):
                assert page.evaluate('Array.from(document.querySelectorAll("#toc option")).filter(o=>o.value).every(o=>document.getElementById(o.value))')
                assert page.locator('text=Draft for layout testing').count()==0
            page.close()
        browser.close()
        assert not errors,errors
        print('PASS metrics, cases, all five runs, example jumps, navigation, decoding, page width, local assets')
if __name__=='__main__':verify((ROOT/(sys.argv[1] if len(sys.argv)>1 else 'public.html')).resolve())
