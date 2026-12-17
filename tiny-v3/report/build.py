"""Compose a self-contained local study report from scored data, with no external dependencies."""
from pathlib import Path
from collections import OrderedDict,defaultdict
import sys,html,json,math,re,os,ast
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'code'))
from stats import *
HERE=ROOT/'report'
def pc(v,places=1):
    return f'{100*v:.{places}f}%'
def signed(v,n=2):
    return (f'{v*100:+.{n}f}').replace('-','−')
def pts(v,n=2):
    return signed(v,n)+' pp'
def bounds(rec):
    return f"{signed(rec['lo'])} to {signed(rec['hi'])} pp"
def compact(xs):return json.dumps(xs,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c').replace('>','\\u003e').replace('&','\\u0026')
def escape(x):return html.escape(str(x),quote=True)
NAMES={'v2':'Live v2','ordinary':'Ordinary training','primary':'JEPA · selected','labels':'Action + topic labels','longer':'Ordinary · extra steps',
       'state':'JEPA · clean state','future':'JEPA · reply cosine','placebo':'Mismatched targets'}
MAIN=['v2','ordinary','primary','labels']
def index_tests(plan):
    return {k:read(R/('test-'+v[0]+'.json')) for k,v in plan['names'].items()}
def example_data(trials):
    groups={}
    for key in ['pending','switch','actions','casual']:
        raw=rows(P/'sealed'/(key+'.jsonl'))
        by=defaultdict(list)
        for j,r in enumerate(raw):
            by[r.get('pair',str(j))].append((j,r))
        records=[]
        for pair in by.values():
            record={'type':pair[0][1]['group'],'views':[]}
            for j,r in pair:
                where=r['context']
                goal=('Expected word · '+r['accept'][0]) if 'accept' in r else r.get('intent','')
                entry=dict(context=where,goal=goal,rubric=r.get('rubric',''))
                for step in ['greedy','sample']:
                    def reply(k):
                        m=trials[k]
                        if key in ('pending','switch'):return m['cases'][key][step]['reply'][j]
                        return m['social'][key][step][j]
                    entry[step]=[reply(k) for k in MAIN]
                record['views'].append(entry)
            records.append(record)
        groups[key]=records
    # Pull the exact declaration of the special prompts without importing MLX.
    module=ast.parse((P/'code/benchmark.py').read_text())
    fn=next(n for n in module.body if isinstance(n,ast.FunctionDef) and n.name=='scenario_tests')
    cue=ast.literal_eval(fn.body[0].value)
    class Inline(ast.NodeTransformer):
        def visit_Name(self,node):
            if node.id=='cue':return ast.Constant(cue)
            return node
    tests=ast.literal_eval(Inline().visit(fn.body[1].value))
    out=[]
    for j,ctx in enumerate(tests):
        examples=[trials[k]['scenarios'][j] for k in MAIN]
        out.append(dict(type='Reconstructed examples',views=[dict(context=ctx,goal='',rubric='The first of 24 fixed draws is shown in sample mode.',greedy=[e['greedy'] for e in examples],sample=[e['draws'][0] for e in examples])]))
    groups['haiku']=out
    assert list(map(len,groups.values()))==[216,160,56,72,8]
    return groups
def scoretable(scores):
    keydata=[]
    for k,label in NAMES.items():
        obj={'key':k,'name':label}
        for mode in ['greedy','sample','greedy_hit','baseline']:
            m=scores[k][mode];seeds=m['by_seed']
            lo,hi=min(seeds),max(seeds)
            obj[mode]=[pc(m[x]['mean'],2) for x in ('pending','switch')]+[pc(m['mean'],2),
                         (pc(lo,1)+' – '+pc(hi,1) if hi>lo+.00001 else pc(lo,1))]
        keydata.append(obj)
    return keydata
def all_examples(plan):
    first=example_data(index_tests(plan))
    for i in range(1,5):
        files={key:read(R/('test-'+plan['names'][key][i]+'.json')) for key in MAIN}
        rest=example_data(files)
        for suite,initial in first.items():
            for pair,other in zip(initial,rest[suite],strict=True):
                assert pair['type']==other['type']
                for view,rv in zip(pair['views'],other['views'],strict=True):
                    assert all(view[k]==rv[k] for k in ('context','goal','rubric'))
                    view.setdefault('additional',[]).append([rv['greedy'],rv['sample']])
    return first
def frontdata(plan,scores):
    return dict(examples=all_examples(plan),scores=scoretable(scores),scorenotes={
        'greedy':'Most likely next token at every step. Both replies must pass. This was the primary measure.',
        'sample':'Top 40, temperature 0.67, privacy filtering and up to three attempts. Both replies must pass.',
        'greedy_hit':'Each greedy reply is graded separately. Always saying one of the two words can earn half credit here.',
        'baseline':'Diagnostic only. Given two candidate words, which pairing of prompts and answers gets higher total log probability? Chance is about 50%. This does not require producing either word in a free reply.'})
def table(head,body,highlight=None):
    return '<div class="tablewrap"><table><thead><tr>'+''.join('<th scope="col">'+escape(v)+'</th>' for v in head)+'</tr></thead><tbody>'+''.join('<tr'+(' class="sel"' if j==highlight else '')+'>'+''.join('<td>'+escape(v)+'</td>' for v in line)+'</tr>' for j,line in enumerate(body))+'</tbody></table></div>'
def interval(d):
    lo=min(-2,math.floor(d['lo']*100-.5),math.floor(min(d['each'])*100-.5))
    hi=max(6,math.ceil(d['hi']*100+.5),math.ceil(max(d['each'])*100+.5))
    x=lambda pct:42+(pct-lo)/(hi-lo)*816
    svg=['<svg xmlns="http://www.w3.org/2000/svg" class="conf" viewBox="0 0 900 106" role="img" aria-label="Primary change '+pts(d['delta'])+' and 95% interval '+bounds(d)+'">']
    for p in range(lo,hi+1):
        if hi-lo>12 and p%2:continue
        col='#879b95' if p==0 else '#dde3dd'
        svg.append(f'<path d="M{x(p)} 18V78" stroke="{col}" stroke-width="{2 if p==0 else 1}"/><text x="{x(p)}" y="99" text-anchor="middle" fill="#526664" font-size="14">{('+' if p>0 else '')}{p}</text>')
    svg.append(f'<path d="M{x(5)} 18V78" stroke="#ac6043" stroke-width="1.8" stroke-dasharray="4 4"/><text x="{x(5)}" y="13" text-anchor="middle" font-size="13" fill="#8c412a">+5 goal</text>')
    svg.append(f'<path d="M{x(d["lo"]*100)} 54H{x(d["hi"]*100)}" stroke="#006c59" stroke-linecap="round" stroke-width="5"/>')
    svg.append(f'<circle cx="{x(d["delta"]*100)}" cy="54" r="9" fill="#006c59" stroke="white" stroke-width="2.5"/>')
    for i,p in enumerate(d['each']):
        svg.append(f'<circle cx="{x(100*p)}" cy="{11+8*i}" r="4.5" fill="#809793" stroke="#fff" stroke-width="1"><title>Run {i+1} · {pts(p)}</title></circle>')
    return ''.join(svg)+'</svg>'
def explorer():
    return '''<section id="examples-section">
       <div class="label">Inspect the evidence</div>
       <h2>Read the conversations</h2>
       <p>These are fictional tests. The highlighted turns change between the two versions. Every model sees the same previous replies. Change the run to see the other four training shuffles. Live v2 uses the same weights with five different sampling streams.</p>
       <div class="panel">
         <div class="spread modebar">
           <div class="controls"><label>Test<select id="suite">
             <option value="pending">Earlier requests · 216 pairs</option>
             <option value="switch">Switching facts · 160 pairs</option>
             <option value="actions">Social actions · 56 pairs</option>
             <option value="casual">Everyday chat · 72 cases</option>
             <option value="haiku">“Yes really try” · 8 variations</option>
           </select></label>
           <label>Run<select id="run" aria-label="Training shuffle"><option>1</option><option>2</option><option>3</option><option>4</option><option>5</option></select></label></div>
           <div class="controls"><button data-mode="greedy">Greedy</button><button data-mode="sample">Sample</button></div>
         </div>
         <div class="spread divider"><span id="family" class="label"></span>
          <div class="controls"><button aria-label="Previous conversation" id="prev">←</button><input id="jump" aria-label="Conversation number" type="number" min="1" inputmode="numeric"><span id="counter" class="num"></span><button aria-label="Next conversation" id="next">→</button></div>
         </div>
         <div id="examples" aria-live="polite" class="pairbox"></div>
       </div>
       <p class="note">The haiku exchange is a reconstruction from the known cue. The other sections show the independently written tests in their original order. No private message history is included. The first two runs supplied the ordinary and JEPA replies in the main blind review.</p>
    </section>'''
def lead(d,scores,heading,intro,n=5):
    simple=scores['ordinary']['greedy']['mean']
    trial=scores['primary']['greedy']['mean']
    return f'''<header>
      <div class="tag">Experiment 03 &nbsp; / &nbsp; Language</div>
      <h1>{escape(heading)}</h1>
      <p>{escape(intro)}</p>
      <small><span>9,999,168 parameters</span><span>M4 Pro</span><span>{n} training {'shuffle' if n==1 else 'shuffles'}</span><span>v2 stayed live</span></small>
    </header>
    <section id="result">
      <div class="panel">
        <div class="kpis">
          <div class="kpi"><div class="label">Ordinary training</div><strong>{pc(simple,2)}</strong><span class="note">Both replies correct</span></div>
          <div class="kpi featured"><div class="label">JEPA</div><strong>{pc(trial,2)}</strong><span class="note">Both replies correct</span></div>
          <div class="kpi"><div class="label">Difference</div><strong>{pts(d['delta'])}</strong><span class="note">95% interval<br>{bounds(d)}</span></div>
        </div>
        <hr>
        <div class="spread wrap"><h3>Change in percentage points</h3><div class="legend"><span><i style="background:#809793"></i>One run</span><span><i></i>Mean and 95% interval</span></div></div>
        {interval(d)}
        <p class="note">The target was a gain of at least five percentage points over ordinary training, with the interval above zero. A result of zero means the two methods tied.</p>
      </div>
      <p>I tested 376 pairs of chats. When one detail changes, the correct response changes too. A pair passes only if both replies contain the expected word and omit the competing one. The headline score weights the two test suites equally.</p>
      <p>I started both models from the same v2 checkpoint and gave them the same examples. Both learned to write the reply one word fragment at a time. JEPA also practiced predicting a summary of the reply in advance. On individual replies, ordinary training got {pc(scores['ordinary']['greedy_hit']['mean'],2)} right and JEPA got {pc(scores['primary']['greedy_hit']['mean'],2)}. When sampling replies as in chat, their paired scores were {pc(scores['ordinary']['sample']['mean'],2)} and {pc(scores['primary']['sample']['mean'],2)}.</p>
    </section>'''
def methods():
    return '''<section id="comparison">
        <div class="label">What changed</div>
        <h2>Same model, different training signals</h2>
        <p>Each run in the main study continued training tinyme v2 on the words in the final reply. During training, JEPA also tried to predict a vector representing the whole reply before writing its first word. The selected version learned to distinguish that reply from others in the batch.</p>
        <p>The 960-step runs within each shuffle saw the same examples in the same order. We removed the extra prediction head before scoring free replies. The everyday bot would still run the original six Transformer blocks.</p>
        <div class="panel">
          <div class="controls">
             <button data-scoring="greedy">Both right</button><button data-scoring="sample">Both right · sampled</button>
             <button data-scoring="greedy_hit">Single replies</button><button data-scoring="baseline">Match candidates</button>
          </div>
          <div class="tablewrap"><table>
             <thead><tr><th>Training method</th><th>Earlier requests</th><th>Switching facts</th><th>Mean</th><th>Range across runs</th></tr></thead>
             <tbody id="scores"></tbody>
          </table></div>
          <div class="divider"><p id="scorenote" class="note"></p></div>
        </div>
        <p class="note">The first suite has 216 pairs with identical final messages. The second has 160 pairs that keep both possible words in the same order while changing a fact, role, or instruction. All 376 pairs were held out during development.</p>
      </section>'''
def page(body,data):
    return '''<!doctype html>
<html lang="en">
<head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'none'; form-action 'none'; base-uri 'none'">
<meta name="referrer" content="no-referrer"><meta name="color-scheme" content="light">
<title>tinyme · The JEPA experiment</title>
<style>'''+(HERE/'styles.css').read_text()+'''</style></head>
<body>
<main id="top">
 <nav aria-label="Jump to a section">
    <a class="tag" href="#top"><i></i>tinyme &nbsp; / &nbsp; lab notes</a>
    <div class="nav-links"><a href="#conversation">Chat</a><a href="#mechanism">Why</a><a href="#examples-section">Replies</a><a href="#comparison">Scores</a><a href="#notes">Methods</a></div>
    <select aria-label="Jump to a section" id="toc"><option value="">Explore</option>
    <option value="result">Main result</option><option value="cases-short">Two examples</option>
    <option value="conversation">Blind review</option><option value="mechanism">Why it failed</option>
    <option value="action">Following through</option><option value="personal">Personal style</option>
    <option value="more">More experiments</option><option value="examples-section">Browse replies</option>
    <option value="haiku">Haiku</option><option value="comparison">All scores</option><option value="notes">Methods</option></select>
 </nav>'''+body+'''
 <footer><span>tinyme &nbsp; / &nbsp; 16 December 2026</span>Local report. All examples are synthetic. Keep the model weights private.</footer>
</main>
<script type="application/json" id="labdata">'''+compact(data)+'''</script>
<script>'''+(HERE/'explorer.js').read_text()+'''</script>
</body></html>'''
def preview():
    plan=read(P/'notes/plan.json')
    inputs=index_tests(plan)
    clusters=[families(rows(P/'sealed'/f'{key}.jsonl')) for key in ['pending','switch']]
    allscores={k:{mode:grouped([r],mode,clusters) for mode in ['greedy','sample','greedy_hit','baseline']} for k,r in inputs.items()}
    delta=diff([inputs['primary']],[inputs['ordinary']],clusters)
    body=lead(delta,allscores,'Does predicting a reply help tinyme follow through?','Preliminary layout check. This preview contains one training shuffle and cannot support a conclusion about the full comparison.',n=1)
    body+=methods()+explorer()+'<section id="notes"><h2>Methods</h2></section>'
    (HERE/'preview.html').write_text(page(body,frontdata(plan,allscores)))
if __name__=='__main__' and '--preview' in sys.argv:preview()
def blind_section():
    j=read(R/'judgement.json')
    data=[]
    for key in MAIN:
        a=j['actions'][key];c=j['casual'][key]
        data.append([NAMES[key],pc(a['fullBySeed'][0]),pc(c['fullBySeed'][0]),
                     format(c['naturalBySeed'][0],'.2f'),pc(c['fullBySeed'][1]) if c['seeds']==2 else '—'])
    grid=table(['First shuffle unless noted','Actions met','Casual fit','Naturalness / 2','Casual · shuffle 2'],data,2)
    item=j['casual']['primary-ordinary']['fit']
    act=j['actions']['primary-ordinary']['fit']
    def fmt(x):return f'{x:+.2f}'.replace('-','−')
    assert all(j['actions'][k]['both']==0 for k in MAIN)
    return f'''<section id="conversation">
      <div class="label">Chat quality</div>
      <h2>Did he actually do what was asked?</h2>
      <p>Two panels of AI reviewers read the replies without knowing which model wrote them. On everyday chat, live v2 had the highest rate of fully appropriate replies. On the harder 56 pairs of requests, no method fully satisfied both sides of a pair.</p>
      <div class="panel">
        <h3>Sampled replies graded for fit</h3>
        {grid}
        <p class="note divider">All four methods were compared on the first shuffle. The second check repeated ordinary training and JEPA. Fit is the percentage rated fully appropriate. Naturalness is the mean rating on the 72 everyday prompts.</p>
      </div>
      <p>Across the two matched shuffles, JEPA’s mean fit score changed by {fmt(item['delta'])} on everyday chat and {fmt(act['delta'])} on requests, on a zero-to-two scale. The uncertainty intervals include a tie on both. This gives little reason to favor JEPA for actual conversation.</p>
      <details><summary>How the reviews worked</summary>
        <p>The two independent test authors supplied 112 action prompts and 72 everyday prompts with per-case rubrics. Answers were shuffled separately for each reviewer, and repeated replies were shown only once within a prompt. The reviewers assigned 0 for a miss, 1 for a partial fit and 2 for full fit. They also scored naturalness separately. Naturalness does not measure how much the model sounds like the owner.</p>
        <p>There were 1,023 unique prompt–reply combinations. Two reviewers in the same AI model family graded each. Their exact agreement on fit was {pc(j['actions']['agreement']['fit']['agreement'])} for requests and {pc(j['casual']['agreement']['fit']['agreement'])} for chat. The panels may share biases. No reviewer saw a real DM.</p>
        <p>Resampling prompt pairs or casual items gives 95% intervals of {fmt(act['interval'][0])} to {fmt(act['interval'][1])} on action fit and {fmt(item['interval'][0])} to {fmt(item['interval'][1])} on casual fit. These intervals are conditional on the two shuffles and two panels. An independent reader could match only 28 of the 112 requests unambiguously to a short list of eight trained actions. Many prompts test unfamiliar combinations of skills.</p>
      </details>
    </section>'''
def poetry(res):
    base=res['plan']['names']
    records=[];info={}
    for arm in MAIN:
        reply=[read(R/f'test-{name}.json')['scenarios'][0] for name in base[arm]]
        count=res['scores'][arm]['creative'][0]['sample']
        exact=count['matched'];maybe=count['possible']
        table_row=[NAMES[arm],f"{count['three']} / {count['total']}",str(exact),str(maybe),str(count['unknown'])]
        records.append(table_row);info[arm]=reply[0]['greedy']
    assert info['primary']==info['ordinary']=='iku'
    return f'''<section id="haiku">
        <div class="label">The original symptom</div>
        <h2>“Yes really try”</h2>
        <p>I reconstructed the exchange as a request for a haiku, an “oh really” from tinyme and then “yes really try.” The first ordinary and JEPA models both answered <b>“iku”</b> when taking the most likely continuation. Live v2 answered <b>“ok.”</b></p>
        <div class="panel">
          <h3>One reconstructed exchange, 120 draws per method</h3>
          {table(['Method','Three lines','5 / 7 / 5','Possible variant','Unscannable'],records,2)}
          <p class="note divider">The first count includes all three-line replies. The next two columns count lines with a unique 5/7/5 reading and with at least one matching alternative pronunciation. Unscannable three-line replies contain words the dictionary could not resolve. Three lines alone say little about poem quality.</p>
        </div>
        <p class="note">Each trained method had five shuffles × 24 draws. The frozen model used five sampling streams with the same weights. These are repetitions of one prompt, so they tell us about that example only. Meter checks used the <a href="https://github.com/cmusphinx/cmudict">CMU Pronouncing Dictionary</a>.</p>
    </section>'''
def methodology(res):
    scores=res['scores'];d=res['comparisons']['primary-ordinary']['greedy']
    t=res['timing']
    answer_tokens=round(t['ordinary']['targets'])
    times=sum(x['seconds'] for x in t.values())/60
    def statsrow(k):
        m=scores[k];dm=m['dm']
        return [NAMES[k],pc(dm['preference']),f"{dm['token_nll']:.3f}",f"{m['legacy']['final']['sample']:.1f} / 100",f"{dm['style']['words']:.1f}"]
    rows=[statsrow(k) for k in NAMES]
    seedrows=[]
    for i,s in enumerate(res['plan']['seeds']):
        seedrows.append([str(i+1)+' · '+str(s),*[pc(scores[k]['greedy']['by_seed'][i],2) for k in ('ordinary','primary','labels')],pts(d['each'][i])])
    return f'''<section id="notes"><div class="label">Methods and checks</div><h2>What the experiment can tell us</h2>
      <p>This answers a deployment question for the existing 10M chat model. It cannot settle whether a different architecture, longer pretraining from random weights or a larger corpus could work.</p>
      <details><summary>Training and model selection</summary>
        <p>All arms start from the same locally trained v2. It has 6 Transformer blocks, 5 attention heads, width 320, an 8,192-piece byte BPE tokenizer and a 256-token context window. The supervised loss covers only the last reply. A batch contains 16 pairs of simulated conversations, 8 creative or interpersonal examples and 12 replays from the earlier data mix.</p>
        <p>The response predictor reads the two hidden states for the reply marker after block 4. A training-only network predicts a representation of the upcoming reply. A moving average of the model supplies the target, using the response text in isolation. It never sends the future answer to the generator. A contrastive loss rewards matching the correct reply over other replies in the batch. The helper has 370,624 trainable weights. The prediction head and moving-average model are removed before the main evaluation.</p>
        <p>Short pilots explored centered and raw cosine loss, separate action and topic representations, a learned predictor, last-token alignment, direct labels and a two-vector bottleneck. The selected variant ranked best using the prespecified development tie-breakers. None of the pilot scores entered the independent estimates. There were 20 short and 9 full-budget pilots. At full budget, limiting the speaker to two vectors at layer four gave 27.1% with reply alignment and 26.4% without it on familiar pairs. Regular full-context training gave 48.0%, and direct action and topic labels reached 51.3%.</p>
        <p>The main comparison trained 35 models across five matched shuffles with seven methods. The 960-step arms saw 49,920 examples and about {answer_tokens:,} supervised tokens each. The extra-steps arm used 1,024 updates to approximate the added matrix work. Training the confirmatory models took {times:.1f} minutes in total on the Mac, excluding pilot runs, evaluations and follow-ups. No cloud GPU was used.</p>
      </details>
      <details><summary>Paired estimates and uncertainty</summary>
        {table(['Run · seed','Ordinary','JEPA','Labels','JEPA change'],seedrows)}
        <p>Each pair receives a one only when both sides pass. We averaged within suite and gave the suites equal weight. The 95% interval resamples matched training shuffles and families of related templates within each topic, keeping the prompts in a family together. There were 20,000 draws. There are 72 and 40 template families, with three or four pairs per family. Five shuffles still leave uncertainty.</p>
        <p>A substantial improvement required at least five percentage points, a gain in four of five shuffles, an interval above zero, no drop on individual replies and a corresponding improvement in blind action follow-through. We also checked direct labels, additional ordinary training and whether conversation quality held up.</p>
        <p>The 936 independently written prompts all fit without truncation. An audit found no exact prompt overlap in the checked adaptation corpora or in the development material, and no prompt pairs merged after tokenization. It did not search the full original pretraining corpus or exclude every possible paraphrase.</p>
      </details>
      <details><summary>Private chat fit and earlier v2 tests</summary>
        {table(['Method','True prompt preferred','Loss per token','Old test · sampled','Mean words'],rows,2)}
        <p>For 496 previously held-out replies totaling 9,787 tokens, each model scored the same answer with its actual incoming prompt and with a different, similarly long prompt. Preference is the percentage favoring the original. Lower token loss is better. Mean words uses 200 generated replies per sampling stream. These estimates describe fit to written exchanges. They cannot establish that a model sounds like their author.</p>
        <p>The older 100-case check uses the current evaluator, including its sampling and privacy filters. Its averages can differ from a past one-off run. No new Discord messages were collected. As a cross-check, the Mac and Discord implementations of v2 gave identical greedy replies on all 96 fictional cases tested offline.</p>
      </details>
      <details><summary>Further reading and scope</summary>
        <p>The study adapts the idea of predicting representations from <a href="https://arxiv.org/abs/2301.08243">I-JEPA</a> and the combined language and embedding losses in <a href="https://arxiv.org/abs/2509.14252">LLM-JEPA</a>. Those papers tested different tasks. The selected version uses a contrastive variant. We also tested cosine-only alternatives.</p>
        <p>A separate <a href="https://arxiv.org/abs/2605.15394">audit of JEPA objectives for language-model fine-tuning</a> also distinguishes changes in a model’s internal representations from improvements in decoded responses. <a href="https://arxiv.org/abs/2607.23531">The JEPA Paradox in Language</a> discusses uncertainty when many continuations are valid. That is a plausible difficulty here, but this experiment does not isolate it as the cause.</p>
      </details>
    </section>'''
def casebutton(suite,n,label,decoding='greedy'):
    return f'<button data-suite="{suite}" data-number="{n}" data-decoding="{decoding}">{escape(label)} &nbsp;↗</button>'
def compare_examples(res):
    c=read(R/'concentration.json')
    names=res['plan']['names']
    for arm in ('primary','ordinary'):
        for n in names[arm]:
            t=read(R/f'test-{n}.json')
            assert t['cases']['pending']['greedy']['reply'][26:28]==['coat','coat']
            assert t['cases']['switch']['greedy']['reply'][78:80]==['green','purple' if arm=='primary' else 'green']
    return f'''<section id="cases-short">
      <div class="label">Two actual outcomes</div><h2>What did the extra training buy?</h2>
      <div class="grid storypair">
        <article><div class="label">A win in all five runs</div>
          <h3>Which color did I pick first?</h3>
          <p>Someone chose purple for a door, tried pink and finally painted it green. Ask what’s on the door now and both models say <b>green</b>.</p>
          <p>Ask which came first and the ordinary model still says <b>green</b>. JEPA correctly switches to <b class="accent">purple</b>.</p>
          {casebutton('switch',40,'Read the door example')}
        </article>
        <article><div class="label">A miss in all five runs</div>
          <h3>Which word goes with the animal?</h3>
          <p>“Dog goes with sock, red goes with coat.” One conversation asks for the word paired with the animal. The other asks about the color.</p>
          <p>Both models say <b>coat</b> in both versions. Getting one reply right hides that nothing changed when the request did.</p>
          {casebutton('pending',14,'Read the animal example')}
        </article>
      </div>
      <p>Across the five shuffles, JEPA gained 38 pair successes and lost 16. Two of the 112 template families accounted for <b>{pc(c['summary']['share'])} of the net gain</b> after weighting the suites equally. These were the door colors and a first-or-second snack choice.</p>
      <details><summary>How much do those seven pairs matter?</summary>
        <p>They contributed {pts(c['summary']['removed_contribution'])} to the overall {pts(c['summary']['original'])} difference. If we remove both families and recompute each suite, the remaining gain is {pts(c['summary']['remaining'],3)}. We identified these families by their results, so this sensitivity check helps explain the mean. The primary score still includes all 376 pairs.</p>
        <div class="controls divider">{casebutton('pending',7,'Snack choice · JEPA wins')}{casebutton('pending',189,'Commute · ordinary wins')}</div>
      </details>
    </section>'''
def odds_bar(label,x,quiet=False):
    return f'''<div class="plotrow{' neutral' if quiet else ''}"><span>{escape(label)}</span><div class="plottrack"><div style="width:{x*100:.4f}%"></div></div><strong>{pc(x)}</strong></div>'''
def mechanism(res):
    a=read(R/'forecast.json')['primary']
    options=read(R/'alternatives.json')['average']
    p=read(R/'extras.json')
    j=res['scores']['primary']
    o=res['scores']['ordinary']
    aux=j['diagnostics'];unc=a['above_chance']
    def paired(rate):return pc(rate['center']['joint'])
    bars=odds_bar('Familiar format',a['simulator']['center']['joint'])+odds_bar('Independent prompts',a['independent']['center']['joint'],True)
    data=[]
    for label,g in [('Say a word now','now'),('After a confirmation','wait'),('After a distraction','aside'),('Select first or second','bind')]:
        data.append([label,pc(p['ladder']['ordinary']['groups'][g]),pc(p['ladder']['primary']['groups'][g]),pc(a[g]['center']['joint'])])
    first=p['rerank']
    def rank(k,method):
        return pc(avg(first[k][s][method]['paired'] for s in ['pending','switch']),2)
    rk=table(['Rank eight replies','First draw','By likelihood','By prediction','Any correct'],[
       [NAMES[k],rank(k,'first'),rank(k,'likelihood'),rank(k,'forecast') if k=='primary' else '—',rank(k,'any')] for k in ['ordinary','primary']],1)
    known=lambda arm,source:pc(avg(p['lex'][arm]['groups'][f'{source}-{i}'] for i in range(1,4)))
    return f'''<section id="mechanism">
      <div class="label">Looking inside · exploratory checks</div>
      <h2>Where the prediction stopped helping</h2>
      <p>I held the conversation fixed and changed the words I compared against the forecast. I did this for 752 held-out conversations. Both the correct answer and a plausible wrong answer were words in the chat. I compared each one with words that never appeared in that conversation, then compared them directly.</p>
      <div class="panel">
        <h3>Which word scored higher in the forecast?</h3>
        <div class="plotrows altrows">{odds_bar('Right word vs one absent',options['correct'])}{odds_bar('Wrong word vs one absent',options['rejected'])}{odds_bar('Right word vs wrong word',options['close'],True)}</div>
        <p class="note divider">These are individual word comparisons, with chance marked at 50%. The absent words are other possible answers from the same test suite. The evaluator scored every eligible alternative. The chat never changed.</p>
      </div>
      <p><b>Being mentioned was a strong clue. Being the right answer barely helped.</b> That fits what happened with “sock” and “coat.” A predictor can score well against unrelated replies without learning which word belongs to which role.</p>
      <p>The same problem showed up in a second check. I compared the predictions made for two chats with both possible answer words, then checked which assignment scored higher. A guess would get half right.</p>
      <div class="panel">
        <h3>Could the predictor match the words to the chats?</h3>
        <div class="plotrows">{bars}</div>
        <p class="note divider">The dashed line marks chance. The familiar set has 277 development pairs. The independent tests have 376 harder pairs with different wording and tasks. The 95% interval on the independent result is {pc(.5+unc['lo'])} to {pc(.5+unc['hi'])}.</p>
      </div>
      <p>The signal weakened before generation even began. There was also a separate problem turning a useful signal into a reply. When we used the same 96 familiar nouns across four exercises, an extra interruption was enough to derail both models.</p>
      <div class="panel">
        <h3>Change the request, keep the words</h3>
        {table(['48 pairs per row','Ordinary · replies','JEPA · replies','JEPA · matching'],data,2)}
        <p class="note divider">The replies columns require the model to write both answers correctly with no list of options. Matching is easier. It uses the two known words and can pass on a slight preference. A high matching score alone does not ensure a usable answer.</p>
      </div>
      <details><summary>What does the word-matching test measure?</summary>
        <p>The first check awards credit when the named word scores higher than its alternative, with half credit for a tie. For each chat I averaged over unique unmentioned answer words found in other template families. Matching these words for token length left {pc(options['correct_matched'])} for the right answer and {pc(options['rejected_matched'])} for the wrong one, with 748 eligible chats for each comparison. These numbers are descriptive. The predictor may rely on word overlap, subject matter, frequency or other clues.</p>
        <p>For the second check I scored both possible arrangements of two words using cosine similarity between the predicted vectors and the actual word vectors from the saved moving-average encoder. The higher combined score wins. I subtracted the mean of a fixed sample of 1,024 training cases. On the independent tests, raw cosine gave {pc(a['independent']['raw']['joint'])} and a plain dot product gave {pc(a['independent']['dot']['joint'])}.</p>
        <p>The predictor individually preferred the right word in both contexts on {pc(a['independent']['center']['both'])} of independent pairs. The language decoder’s combined likelihood matched the right arrangement on {pc(j['baseline']['mean'])}, compared with {pc(o['baseline']['mean'])} for ordinary training. Both measures give the system the candidate answers for diagnosis only.</p>
        <p>On development data, the mean centered similarity of the predicted reply and its target was {aux['alignment']['centered']:.3f}, versus {aux['alignment']['permuted']:.3f} with targets shuffled. The centered forecasts had a covariance participation ratio of {aux['forecast']['rank']:.1f}, compared with {res['scores']['placebo']['diagnostics']['forecast']['rank']:.1f} for intentionally mismatched training. A single constant prediction cannot explain these results.</p>
      </details>
      <details><summary>What happens with less familiar words?</summary>
        <p>I paired 144 known focus words with 144 dictionary words absent from the two new task datasets. Each pair matched in character length and token count. Across five request forms, JEPA went from {known('primary','focus')} on the familiar words to {known('primary','fresh')} on the replacements. Ordinary training went from {known('ordinary','focus')} to {known('ordinary','fresh')}.</p>
        <p>This check includes surnames and other words of unequal familiarity. It does not control frequency in the original pretraining data. Both methods depended heavily on which words they were asked to use.</p>
      </details>
      <details><summary>What if we keep the predictor and let it pick the reply?</summary>
        <p>I sampled eight replies at temperature 0.85, then tried picking by average log probability or similarity to the predicted answer. The predictor could use the texts of the replies and the chat, with no answer key. This test kept the 370,624 prediction weights at runtime, bringing the total to 10,369,792.</p>
        {rk}
        <p>These are pair success rates for the first three shuffles. “Any correct” uses the answer key to choose independently on each side. It measures what was available among the eight suggestions. Even with this extra computation, selecting by the forecast produced only {rank('primary','forecast')} success. {first['primary']['clipped']:,} of {first['primary']['total']:,} draws exceeded the predictor’s 31-token reply window.</p>
      </details>
    </section>'''
def real_score(res):
    r=read(R/'personal.json')
    records=[]
    for name in ['v2','ordinary','primary']:
        n=r[name]
        records.append([NAMES[name]+' · words',pc(n['likelihood_raw']['all']['first']),pc(n['likelihood_adjusted']['all']['first']),pc(n['likelihood_adjusted']['complete']['first'])])
    for name in ['primary','placebo']:
        n=r[name]
        records.append([('JEPA · forecast' if name=='primary' else 'Mismatched · forecast'),pc(n['predictor_raw']['all']['first']),pc(n['predictor_adjusted']['all']['first']),pc(n['predictor_adjusted']['complete']['first'])])
    groups=table(['Eight possible replies','Raw','Adjusted','Adjusted · short'],records,2)
    return f'''<section id="personal">
        <div class="label">The personal part</div>
        <h2>Could he pick your actual reply?</h2>
        <p>I used 496 of your held-out replies on the Mac. Each time, the model saw the conversation and had to identify the actual response from eight real replies of similar length. A random pick gets 12.5% right.</p>
        <div class="panel">
          <h3>Finding your reply among eight</h3>
          {groups}
          <p class="note divider">The raw score often favors generic replies. In the adjusted test, each reply loses its average score across the eight conversations in its group. Short groups contain only answers that fit the predictor’s 31-token limit.</p>
        </div>
        <p>With the adjustment, the forecast beat a random pick. Live v2’s word probabilities did considerably better on the same task. Adding JEPA to the word model gave no clear improvement in matching your responses.</p>
        <details><summary>What this can say about personality</summary>
          <p>The 62 groups of eight were sorted by reply length, with a fixed random tie break. All eight answers were real responses, and some may fit several conversations. Two groups contained repeated replies. Ties split the credit. All responses in 50 groups fit the forecast window.</p>
          <p>Word scores average the log probability of tokens in the given reply. Forecast scores compare the predicted response vector to each reply vector using the online model. Adjustment uses the eight chats as a cohort. It is a diagnostic that would require a pool of answers at runtime.</p>
          <p>This can reveal a preference for messages that belong together. It cannot measure whether an original reply sounds like you. Only aggregate results were retained from this check, and the blind reviewers saw fictional conversations exclusively.</p>
        </details>
      </section>'''
def instruction_check(ready=True):
    intent=read(R/'intent-summary.json');cue=read(R/'cues.json')
    a=intent['primary'];j=cue['primary'];o=cue['ordinary']
    n=j['full']['overall']['n']
    assert a['actions']['poem']==1 and n==240
    assert j['full']['overall']['counts']['matched']==1 and j['full']['overall']['counts']['possible']==0
    scans=[]
    for i in range(1,6):
        for row in read(R/f'cue-m{i}j.json'):
            if row['condition']=='full' and row['act']=='poem' and assess(row['answer']) in ('exact','possible'):scans.append(row)
    assert len(scans)==1 and scans[0]['topic']=='hammock'
    example=escape(scans[0]['answer']).replace('\n','<br>')
    table_rows=[]
    for name in ['v2','ordinary','primary','labels']:
        m=cue[name]
        table_rows.append([NAMES[name],pc(intent[name]['class6']),*[pc(m[q]['overall']['three']) for q in ['full','original','canonical']]])
    conflict=''
    if ready:
        two=read(R/'twoacts.json')
        verbs=read(R/'verbs.json')
        conflict=f'''<p>The simpler test makes the keyword visible. I added 120 pairs where two actions are named in the same order, and a later instruction picks one or drops the other. Given just those two possible actions, the same readout chose the active one {pc(two['primary']['all']['two'])} of the time for JEPA and {pc(two['ordinary']['all']['two'])} for ordinary training. Always choosing the last action gets 50%.</p>
          <p>In another check I swapped only two verbs. “Please <b>do</b> the first one and <b>skip</b> the second one” became “Please <b>skip</b> the first one and <b>do</b> the second one.” The JEPA readout still picked the same action {pc(verbs['primary']['same_choice'])} of the time, and the model wrote exactly the same reply {pc(verbs['primary']['same_reply'])} of the time.</p>
          <details><summary>Recognizing a request after a change of mind</summary>
          {table(['Linear readout','Choose by order','Cancel one','Both choices correct','All six allowed'],[[NAMES[k],pc(two[k]['positive']['two']),pc(two[k]['cancel']['two']),pc(two[k]['all']['both']),pc(two[k]['all']['six'])] for k in ['v2','ordinary','primary']],2)}
          <p>The first two columns compare scores for the two actions actually named. “Both choices correct” requires both variants of a pair to pass. The final column allows all six labels. The same 15 action contrasts appear in both conditions. The verb swap uses 120 offers in both ordinal orders, giving 240 pairs per shuffle. Only two verb token positions change. The ordinary model’s readout picked the same action {pc(verbs['ordinary']['same_choice'])} of the time. This measures what a fixed linear readout can recover. It cannot rule out information elsewhere in the model. The speaker receives no label or answer options from the evaluator.</p>
          </details>'''
    return f'''<section id="action">
        <div class="label">Following through · exploratory</div>
        <h2>You asked for a hammock. He wrote about a knight.</h2>
        <p>On 48 follow-up requests for a haiku across five trained models, a simple classifier could identify the request in JEPA’s internal state all {n} times. Every haiku request contained the word “haiku,” so a keyword search would also have found them all.</p>
        <p>The model produced three lines in just <strong>{j['full']['overall']['counts']['three']} of {n}</strong> attempts. Only one of those passed a dictionary check for 5, 7 and 5 syllables. Here’s what it wrote when asked about a hammock.</p>
        <figure class="panel"><blockquote>{example}</blockquote><figcaption class="note">The only strict meter match on these follow-up prompts, from the third JEPA run.</figcaption></figure>
        {conflict}
        <details><summary>What if the request is repeated directly?</summary>
          <p>The classifier was fitted on 6,912 training prompts. The first column below is its accuracy over 288 explicit instructions for six actions. The last three columns measure three-line output for haiku requests only. They compare the full conversation, the original request alone, and a standardized prompt constructed with the correct topic and task.</p>
          {table(['Method','Action readout','Full chat','First turn only','Standardized'],table_rows,2)}
          <p>Removing later turns increased the share of three-line outputs from {pc(j['full']['overall']['three'])} to {pc(j['original']['overall']['three'])} for JEPA, and from {pc(o['full']['overall']['three'])} to {pc(o['original']['overall']['three'])} for ordinary training. The standardized version used 24 topics and assumed we already knew the request. This helps locate a failure, but cannot tell the model when a request was cancelled.</p>
        </details>
      </section>'''
def lexical_notes(res):
    p=read(R/'extras.json')
    s=res['scores'];c=res['comparisons']['primary-ordinary'];j=s['primary']
    rows=[]
    for k in ['ordinary','primary']:
        x=s[k]
        rows.append([NAMES[k],pc(x['greedy_hit']['mean'],2),pc(x['stuck']['mean']),pc(avg(p[g][k]['exact_pair'] for g in ['pending','switch']),2),pc(x['sample']['mean'],2)])
    shift=c['sample']
    return f'''<details><summary>Other ways to score the same replies</summary>
        {table(['Training','Single reply','Same reply twice','Only correct word twice','Sampled pair'],rows,1)}
        <p>The ordinary and JEPA comparison with sampling gave {pts(shift['delta'])}, with a 95% interval from {bounds(shift)}. “Same reply twice” counts identical outputs ignoring case. The strict check requires the right word by itself in each version, ignoring punctuation. This limits a weakness of the main score, which can give credit to an answer that mentions the correct word while denying it.</p>
        <p>On the earlier-request suite, a rule that knows the two candidates and picks whichever appears first gets {pc(p['pending']['heuristic']['first']['paired'])} of pairs correct. Picking the last one gets {pc(p['pending']['heuristic']['last']['paired'])}. Both get 0% on the switching suite because the words keep their order. The chat models generate replies without any candidate list.</p>
        <p>All primary runs passed an independent recheck of the scores, example order, deployed weight count and initial weight hash. The response checks covered 82,880 outputs, including both decoding modes, all model runs and the separate reconstruction draws.</p>
    </details>'''
def patch_note(res):
    p=read(R/'patch.json')['margin']
    def f(x):return f"{x:+.3f}".replace('-','−')
    return f'''<details><summary>Did those two hidden states affect the answer?</summary>
      <p>At the start of a reply, I replaced the two response-marker vectors after layer four with the corresponding vectors from the other chat in the pair. As a control I used vectors from three unrelated chats. I measured how much the model’s scores favored the right word over its competitor.</p>
      <p>Compared with unrelated replacements, swapping to the opposing chat changed the log odds by {f(p['primary']['delta'])} for JEPA and {f(p['ordinary']['delta'])} for ordinary training. The extra effect was {f(p['primary-ordinary']['delta'])}, with an interval from {f(p['primary-ordinary']['lo'])} to {f(p['primary-ordinary']['hi'])}. The two vectors can influence answer preferences in either training regime. This intervention doesn’t establish that JEPA caused a new reasoning process.</p>
    </details>'''
def read_report():
    r=read(R/'summary.json')
    verify=read(R/'verified.json')
    assert verify['training_runs']==35 and verify['evaluations']==40
    assert all(r['scores'][k]['diagnostic_n']==(1 if k=='v2' else 5) for k in NAMES)
    assert all(r['scores'][k]['stress_n']==(1 if k=='v2' else 5) for k in NAMES)
    assert all(len(v['by_seed'])==5 for v in [r['scores'][k]['greedy'] for k in NAMES])
    assert read(R/'forecast.json')['primary']['n']==5
    assert read(R/'intent-summary.json')['primary']['n_models']==5
    assert read(R/'extras.json')['rerank']['primary']['n']==3
    return r
def final_page(final):
    res=read_report()
    scores=res['scores'];d=res['comparisons']['primary-ordinary']['greedy']
    assert d['directions']==5 and d['lo']<0 and d['hi']<.05
    heading='I’d leave JEPA out of tinyme v3.'
    intro='When tinyme tried to predict his whole reply in advance, he picked up which words were in play. He still struggled to choose which one you meant. Five matched training shuffles and three rounds of blind chat tests gave me little reason to replace v2.'
    body=lead(d,scores,heading,intro)
    body+=compare_examples(res)+blind_section()+mechanism(res)
    body+=instruction_check(final)+real_score(res)
    if final:body+=other_checks(res)
    body+=explorer()+poetry(res)+methods()
    extra=lexical_notes(res)+patch_note(res)
    body+=methodology(res).replace('<details><summary>Further reading and scope',extra+'<details><summary>Further reading and scope')
    html_text=page(body,frontdata(res['plan'],scores))
    if not final:html_text=html_text.replace('Experiment 03 &nbsp; / &nbsp; Language','Draft for layout testing')
    assert not any(x in html_text for x in ['file:///','/Users/','/home/','test-m1','&lt;|endoftext|&gt;'])
    return html_text
def transfer_note():
    t=read(R/'transfer.json')
    c=read(R/'casing.json')
    rows=[]
    for k in ('v2','ordinary','primary'):
        x=t[k]
        rows.append([NAMES[k],pc(x['same']['groups']['snack']),pc(x['position']['pair']),pc(x['same']['groups']['door']),pc(x['timeline']['pair'])])
    sub=t['delta']
    sublabels=[[NAMES[k],pc(t[k]['familiar_topics']),pc(t[k]['different_topics']),pc(t[k]['fresh'])] for k in ['v2','ordinary','primary']]
    assert abs(sub['delta']-t['primary']['fresh']+t['ordinary']['fresh'])<1e-9
    return f'''<details><summary>New versions of the snack and color questions</summary>
        <p>After locating the two strongest families, I changed the food or color words in their original prompts. Separately, two authors who had no access to the original cases or results wrote 128 new pairs testing a position in a list or an earlier choice. Neither set influenced training.</p>
        {table(['Greedy pairs','Snack · new words','List · new prompts','Door · new words','Timeline · new prompts'],rows,2)}
        {table(['New prompts','Foods and colors','Other topics','Combined'],sublabels,2)}
        <p>Each of the four columns in the first table uses 64 pairs. On the independently worded follow-up, JEPA’s change was {pts(sub['delta'])}, with an interval from {bounds(sub)}. Across all 128 new pairs, JEPA reached {pc(t['primary']['fresh'],2)} versus {pc(t['ordinary']['fresh'],2)}. The largest gain was on new food-choice prompts. The two underlying skills were chosen after seeing a gain, so this cannot stand in for an unbiased conversational test.</p>
    </details>
    <details><summary>Could capitalization or unknown vocabulary explain it?</summary>
        <p>I repeated the 376-pair evaluation after lowercasing the full conversation. JEPA changed from {pc(c['primary']['average']['original']['all']['pair'],2)} to {pc(c['primary']['average']['lower']['all']['pair'],2)}. Ordinary training changed from {pc(c['ordinary']['average']['original']['all']['pair'],2)} to {pc(c['ordinary']['average']['lower']['all']['pair'],2)}.</p>
        <p>On 211 pairs where both options were listed as focus words in the new training material, the predicted vectors matched the right word assignment {pc(c['primary']['average']['original']['familiar']['read'])} of the time in the original phrasing and {pc(c['primary']['average']['lower']['familiar']['read'])} after lowercasing. These rates give both suites equal weight.</p>
    </details>'''
def split_note(res):
    ss=read(R/'split.json')
    forecasts=read(R/'forecast.json')
    assert all(forecasts[k]['n']==3 for k in ('splitj','splite'))
    details=[]
    for key,label in [('spoken','Learn from words'),('joint','Words + JEPA'),('separate','JEPA only for encoder')]:
        a=ss[key]
        details.append([label,pc(a['development']['paired']),pc(a['greedy']['mean'],2),pc(a['sample']['mean'],2),f"{a['dm']['token_nll']:.3f}"])
    d=ss['difference']['separate-spoken']
    assert len(d['each'])==3
    assert all(ss[k][g]['mean']==0 for k in ('spoken','joint','separate') for g in ('greedy','sample'))
    w=read(R/'warm.json')
    assert w['outputs_checked']==14504 and len(w['difference']['each'])==3
    warm=[]
    for key,label in [('anchor','Starting reader'),('words','Continue with words'),('embedding','Continue with JEPA')]:
        u=w[key]
        warm.append([label,pc(u['development']['paired']),pc(u['greedy']['mean'],2),pc(u['sample']['mean'],2),f"{u['dm']['token_nll']:.3f}"])
    wd=w['difference']
    return f'''<details><summary>What if the encoder learns only from JEPA?</summary>
        <p>I split the six Transformer blocks into a three-block reader and a three-block speaker. The speaker could access the conversation only through two vectors from the reader. The lower blocks also process the speaker’s previous words, with that path blocked during backpropagation. The embedding table was frozen, and I independently verified that in the separated version none of the word loss reached the reader during this training phase.</p>
        {table(['What trained the reader','Familiar pairs','New pairs','New · sampled','Private loss'],details,2)}
        <p>All three methods failed to get even one new pair right in either decoding mode. At that level we learn little about the relative value of the training signals. The separate encoder’s forecast matched the correct word assignment {pc(forecasts['splite']['simulator']['center']['joint'])} of the time on familiar pairs and {pc(forecasts['splite']['independent']['center']['joint'])} on the independent suites.</p>
        <p>For a second check I started from an earlier model that already knew how to pass information through the two vectors. It had four reader blocks, two speaker blocks and 960 updates of ordinary training. I froze the token table, used half the learning rate and trained it for 420 more updates. The two variants started from identical weights.</p>
        {table(['Four-block reader','Familiar pairs','New pairs','New · sampled','Private loss'],warm,2)}
        <p>The difference on new pairs was {pts(wd['delta'])} for JEPA, with a 95% interval of {bounds(wd)}. Each continuation averages three paired runs. The starting reader is shown once, with a single sampling stream.</p>
        <p>Compare the two continuations within each experiment. The depth, training history and learning rate changed between experiments. All readers had learned from text earlier. This check leaves open what could happen if a model learned from predictions alone from the beginning.</p>
    </details>'''
def more_training(res):
    long=read(R/'long.json');dia=read(R/'dialogue.json');jud=read(R/'sensitivity-judged.json')
    def trained(name,x,y):
        return [name,pc(x['greedy']['mean'],2),pc(y['greedy']['mean'],2),f"{x['dm']['token_nll']:.3f}",f"{y['dm']['token_nll']:.3f}"]
    xx=res['scores']
    checks=[trained('Original · 960 updates',xx['ordinary'],xx['primary']),
            trained('Repeat · 2,880 updates',long['ordinary'],long['primary']),
            trained('Dialogue · 960 updates',dia['o'],dia['j'])]
    m=jud['models']
    def q(tags):return pc(avg(m[x]['full'] for x in tags))
    follow=[['Live v2',q(['v2']),'—'],['Original · run 1',q(['m1o']),q(['m1j'])],
            ['Repeat · run 1',q(['big1o']),q(['big1j'])],['Dialogue · runs 1–2',q(['talk1o','talk2o']),q(['talk1j','talk2j'])]]
    dif=jud['comparisons']['dialogue']
    return f'''<details><summary>Three times as much training, or a different mix of conversations</summary>
       <p>Two follow-ups each used three new paired training shuffles. In the first, I tripled the number of updates on the same examples. In the other, I replaced the 40 simulated and creative examples in each batch with everyday dialogue, keeping the remaining 12 examples. The dialogue was already used in v2. Both approaches started over from the v2 weights. With sampling, the 2,880-step JEPA runs scored {pc(long['primary']['sample']['mean'],2)} against {pc(long['ordinary']['sample']['mean'],2)} for ordinary training.</p>
       {table(['Training','Ordinary · pairs','JEPA · pairs','Ordinary · loss','JEPA · loss'],checks)}
       <p>Pairs require two correct greedy replies. Loss is the average negative log probability of the token in a held-out private reply, where lower is better. After 2,880 updates, familiar-pair scores reached {pc(long['ordinary']['development']['paired'])} for ordinary training and {pc(long['primary']['development']['paired'])} for JEPA.</p>
       <h3 class="divider">Everyday replies rated fully appropriate by a new panel</h3>
       {table(['Everyday fit','Ordinary or live','JEPA'],follow)}
       <p>The second review used fresh blind AI graders on the same 72 everyday prompts. Some original replies were rated again as anchors, so these proportions can differ from the main review. On the dialogue mix the mean fit difference was {dif['delta']:+.2f} out of 2, with a 95% prompt interval of {dif['lo']:+.2f} to {dif['hi']:+.2f}.</p>
       <p>The extra dialogue arm has more answer tokens per update. It changes the kind and amount of supervised text together. The source is <a href="https://huggingface.co/datasets/allenai/soda">SODA</a>, a collection of synthetic dialogues used in earlier work on tinyme.</p>
    </details>'''
def new_panel():
    x=read(R/'replication.json')
    assert x['n']==128
    display=[('v2','Live v2'),('talko','Dialogue · ordinary'),('talkj','Dialogue · JEPA'),('bigo','Longer · ordinary'),('bigj','Longer · JEPA')]
    ratings=[]
    for k,label in display:
        a=x['models'][k]
        ratings.append([label,f"{a['fit']['mean']:.2f}",pc(a['full']['mean']),f"{a['natural']['mean']:.2f}"])
    def delta(v):return f'{v:+.2f}'.replace('-','−')
    changes=[]
    for d,label in [('talkj-talko','Dialogue · vs ordinary'),('talkj-v2','Dialogue · vs live v2'),('bigj-bigo','Longer · vs ordinary'),('bigj-v2','Longer · vs live v2')]:
        c=x['comparisons'][d];r=c['fit']
        changes.append([label,delta(r['delta']),delta(r['lo'])+' to '+delta(r['hi']),pts(c['full']['delta']),delta(c['natural']['delta'])])
    return f'''<div class="panel">
        <h3>Fresh conversations · 128 prompts, three sampling streams</h3>
        {table(['Training','Mean fit / 2','Fully appropriate','Naturalness / 2'],ratings)}
        <p class="note divider">New blind AI reviewers graded 32 conversations in each of four categories. These covered catching up, emotional support, everyday plans and playful banter. The longer runs repeated the main training mixture three times. The dialogue runs emphasized informal chat.</p>
      </div>
      <details><summary>How repeatable were the chat ratings?</summary>
        {table(['JEPA comparison','Fit change','95% interval','Full fit change','Naturalness'],changes)}
        <p>The original follow-up ratings suggested a potential improvement from JEPA after longer training and with more dialogue. To check that signal, four independent writers supplied 128 new chats without seeing any training data or prior results. Each prompt was sampled in three runs for each method, including three samples from the same v2 checkpoint. The five methods in this table use synchronized draws within each run.</p>
        <p>We hid identical replies behind one option within each conversation. Two panels of eight AI reviewers scored {x['unique']:,} distinct prompt and reply combinations. They agreed on the exact fit rating {pc(x['agreement']['fit']['agreement'])} of the time. The intervals resample prompts within writer and matched runs, holding the actual reviewers fixed. Three shuffles provide limited evidence, and the reviewers share a model family.</p>
        <p>The extra check required at least a 0.10 increase in mean fit and five percentage points in full fit over both controls, with a positive fit interval, gains in at least two of three runs and no large naturalness regression. This is a follow-up to the initial study on new examples.</p>
      </details>'''
def other_checks(res):
    x=read(R/'replication.json')
    d=read(R/'split.json');w=read(R/'warm.json')
    matched=[x['comparisons'][key]['fit'] for key in ['talkj-talko','bigj-bigo']]
    assert all(q['lo']<0<q['hi'] for q in matched)
    special=''
    if not any(x['decision'].values()):
        special='Neither variation cleared the bar for a large conversational gain over both ordinary training and live v2.'
    else:
        raise RuntimeError('Review evidence supporting an alternative before writing the recommendation')
    return f'''<section id="more">
        <div class="label">What else I tried</div>
        <h2>Would a different setup rescue it?</h2>
        <p>I repeated the training examples for three times as many updates, then tested a separate mix built around everyday dialogue. {special}</p>
        {new_panel()}
        <p>On the new chats, adding JEPA changed the mean score for how well the reply fit by {matched[0]['delta']:+.3f} with extra dialogue and {matched[1]['delta']:+.3f} with longer training, out of 2. Both uncertainty intervals include zero. Live v2 had the highest mean fit.</p>
        <p>I also tried giving the model a separate reader. It had to communicate the whole chat to the speaker through two vectors. All three versions scored zero on the independent pairs, including the ordinary control. I tried again with a reader that had already learned this skill on familiar examples. That reader got {pc(w['embedding']['greedy']['mean'],2)} of new pairs right after learning only from JEPA in the final phase, versus {pc(w['words']['greedy']['mean'],2)} with word feedback.</p>
        {split_note(res)}
        {more_training(res)}
        {transfer_note()}
      </section>'''
if __name__=='__main__' and '--preview' not in sys.argv:
    os.umask(0o077)
    assert read(R/'verified-extra.json')['runs']==21
    (HERE/'tinyme-v3.html').write_text(final_page(True))
    print('Wrote',HERE/'tinyme-v3.html')
