"""A single self-contained study card for the owner's terminal."""
from build import *
from playwright.sync_api import sync_playwright
def draw(summary,out,preliminary=False):
    scores=summary['scores'];shake=summary['comparisons']['primary-ordinary']['greedy']
    graded=read(R/'judgement.json')
    r=graded['casual']
    fit=lambda who:r[who]['full']
    combined=shake['delta']
    names=MAIN
    def bars(header,explainer,data,scale,precision=1):
        text=''
        for idx,k in enumerate(names[:3]):
            value=data(k)
            text+=f'''<div class="band"><span>{['Live v2','Ordinary','JEPA'][idx]}</span>
                    <div class="track"><div class="fill k{idx}" style="width:{100*value/scale}%"></div></div>
                    <b>{pc(value,precision)}</b></div>'''
        return '<div class="tile"><h3>'+header+'</h3><p class="note">'+explainer+'</p>'+text+'</div>'
    ctl=bars('Both replies correct','376 pairs, using greedy decoding.',lambda k:scores[k]['greedy']['mean'],.20,2)
    human=bars('Fully appropriate replies','Main blind review of 72 everyday chats by AI.',fit,.20)
    desc='The forecast picked up which words belonged in the chat. It struggled to tell which one you meant.'
    a=read(R/'alternatives.json')['average']
    why=''.join(odds_bar(label,a[key],key=='close') for label,key in [('Right word vs unmentioned word','correct'),('Wrong word vs unmentioned word','rejected'),('Right word vs wrong word','close')])
    title='I’d leave JEPA out of tinyme v3.'
    if preliminary:title='Layout check · provisional numbers';desc='Draft for verification with the available training estimates.'
    n=len(shake['each'])
    style=(HERE/'styles.css').read_text()+'''
    body{width:1110px}main{padding:34px 46px 29px;max-width:none}.strap{display:flex;justify-content:space-between;border-bottom:1px solid var(--line);padding-bottom:18px}
    .strap .tag,.strap .meta{font-size:14px}h1{font-size:56px;margin:30px 0 12px;max-width:1010px}.lead{font-size:21px;max-width:935px;color:#38534e;line-height:1.38}
    .panel{margin:25px 0 16px;padding:26px 30px 19px}.tile{background:var(--sheet);border:1px solid var(--line);border-radius:16px;padding:22px 26px}
    .band{display:grid;grid-template-columns:85px 1fr 75px;align-items:center;gap:10px;margin:13px 0 0}.track,.fill{border-radius:5px;height:13px}
    .band b{text-align:right;font-size:19px;font-variant-numeric:tabular-nums}.track{background:#ebeeeb}.tile h3{font-size:21px}
    .tile .note{font-size:15px;margin:7px 0 16px;min-height:43px}.effect{font-size:31px;font-weight:650;color:var(--main);letter-spacing:-.03em}
    .spread .note{font-size:16px}.foot{font-size:14px;line-height:1.5;color:var(--sub);margin:18px 0 0;max-width:none}
    .explain{margin-top:16px;padding:21px 26px}.explain .plotrows{gap:10px;margin:17px 0 5px}
    .explain .plotrow{grid-template-columns:290px 1fr 74px;font-size:16px}.explain .plotrow strong{font-size:18px}
    .explain .plottrack{height:13px}.explain .note{font-size:14px;max-width:none}
    .conf{margin:12px 0 1px}.midkey{display:flex;align-items:center;gap:8px}.legend{font-size:14px}
    '''
    body=f'''<!doctype html><meta charset="utf-8"><title>tinyme v3</title><style>{style}</style><main>
      <div class="strap"><div class="tag"><i></i>tinyme &nbsp; / &nbsp; Experiment 03</div><div class="meta">9,999,168 weights &nbsp;·&nbsp; M4 Pro</div></div>
      <h1>{title}</h1><p class="lead">{desc}</p>
      <div class="panel"><div class="spread"><h3>JEPA’s gain over ordinary training</h3><span class="effect">{pts(combined)}</span></div>
      <div class="spread"><p class="note">95% interval from {bounds(shake)} · pp = percentage points</p><div class="legend"><span><i style="background:#809793"></i>Individual runs</span><span><i></i>Mean</span></div></div>
      {interval(shake)}
      </div>
      <div class="grid">{ctl}{human}</div>
      <div class="panel explain">
         <div class="spread"><h3>What JEPA’s internal prediction favored</h3><span class="note">Dashed line marks chance, 50%</span></div>
         <div class="plotrows">{why}</div>
         <p class="note">The chat mentions both the right and wrong answers. Each bar shows how often the first word won (0–100%).</p>
      </div>
      <p class="foot">Paired test results average {n} training shuffles across two equally weighted suites. Each pair requires a correct answer in both versions of a conversation. Chat ratings cover two shuffles for the new models and one sample stream for v2. The differences in chat ratings are uncertain. The two charts above the forecast use 0–20% scales.</p>
    </main>'''
    with sync_playwright() as p:
        b=p.chromium.launch(headless=True,args=['--disable-dev-shm-usage'])
        page=b.new_page(viewport={'width':1110,'height':500},device_scale_factor=1.45)
        page.set_content(body)
        assert page.evaluate('document.documentElement.scrollWidth')==1110
        assert page.evaluate('[...document.querySelectorAll(".track")].every(t=>t.firstElementChild.clientWidth<=t.clientWidth)')
        page.locator('main').screenshot(path=str(out))
        b.close()
def partial():
    plan=read(P/'notes/plan.json')
    runs={k:[read(R/('test-'+nm+'.json')) for nm in names[:2]] for k,names in plan['names'].items()}
    cls=[families(rows(P/'sealed'/(k+'.jsonl'))) for k in ('pending','switch')]
    data={'scores':{k:{'greedy':grouped(rs,'greedy',cls)} for k,rs in runs.items()},
          'comparisons':{'primary-ordinary':{'greedy':diff(runs['primary'],runs['ordinary'],cls)}}}
    draw(data,HERE/'poster-draft.png',True)
if __name__=='__main__':
    if '--preview' in sys.argv:partial()
    else:draw(read(R/'summary.json'),HERE/'tinyme-v3.png')
