(() => {
  const lab = JSON.parse(document.getElementById('labdata').textContent)
  const $ = id => document.getElementById(id)
  const labels = ['Live v2', 'Ordinary training', 'JEPA', 'Action + topic labels']
  function node(tag, cls='', value='') {
    const el = document.createElement(tag)
    if(cls) el.className=cls
    if(value) el.textContent=value
    return el
  }
  function mark(el, chosen) {
    el.setAttribute('aria-pressed',chosen?'true':'false')
  }
  function renderTable(key) {
    for(const button of document.querySelectorAll('[data-scoring]'))mark(button,button.dataset.scoring===key)
    const tbody=$('scores')
    tbody.replaceChildren()
    for (const item of lab.scores) {
      const tr=node('tr',item.key==='primary'?'sel':'')
      tr.append(node('td','',item.name))
      for(const v of item[key])tr.append(node('td','',v))
      tbody.append(tr)
    }
    $('scorenote').textContent=lab.scorenotes[key]
  }
  for(const button of document.querySelectorAll('[data-scoring]'))button.addEventListener('click',()=>renderTable(button.dataset.scoring))
  renderTable('greedy')
  let group=$('suite').value
  let run=0
  let list=lab.examples[group], i=0, mode='greedy'
  const setMode=value=>{
    mode=value
    for(const btn of document.querySelectorAll('[data-mode]'))mark(btn,btn.dataset.mode===mode)
  }
  function draw() {
    const area=$('examples')
    const entry=list[i]
    area.replaceChildren()
    $('counter').textContent='/ '+list.length
    $('jump').value=i+1
    $('jump').max=list.length
    $('family').textContent=entry.type.replaceAll('_',' ')
    for(const [side,reading] of entry.views.entries()){
      const twin=entry.views[1-side]
      const card=node('article','card'+(twin?'':' solo'))
      const head=node('div','label')
      head.append(node('span','',twin?'Conversation '+(side?'B':'A'):'Conversation'))
      card.append(head)
      const chat=node('div','review')
      for (const [j,t] of reading.context.entries()) {
        const line=node('div')
        line.append(node('span','speaker',j%2?'Tiny':'User'))
        const wrap=node('div')
        const changed=twin && t!==twin.context[j]
        if(changed && twin.context[j]){
          const chunks=t.split(/(\s+)/), alt=twin.context[j].split(/(\s+)/)
          let l=0, r=0
          while(l<Math.min(chunks.length,alt.length)&&chunks[l]===alt[l])l++
          while(r<Math.min(chunks.length,alt.length)-l && chunks.at(-r-1)===alt.at(-r-1))r++
          if(l+r===chunks.length){l=0;r=0}
          wrap.append(document.createTextNode(chunks.slice(0,l).join('')),
              node('span','changing',chunks.slice(l,chunks.length-r).join('')),
              document.createTextNode(chunks.slice(chunks.length-r).join('')))
        } else wrap.append(node('span',changed?'changing':'',t))
        line.append(wrap)
        chat.append(line)
      }
      card.append(chat)
      if (reading.goal)card.append(node('div','goal',reading.goal))
      const answers=node('div','outcomes')
      const replies = run===0 ? reading[mode] : reading.additional[run-1][mode==='greedy' ? 0 : 1]
      for (let k=0;k<labels.length;k++){
        const r=node('div','reply')
        const label=node('strong')
        label.append(node('i','key k'+k),document.createTextNode(labels[k]))
        r.append(label,node('span','response',replies[k]||'∅  No reply passed'))
        answers.append(r)
      }
      card.append(answers)
      if(reading.rubric)card.append(node('p','rubric',reading.rubric))
      area.append(card)
    }
  }
  $('suite').addEventListener('change',()=>{
    group=$('suite').value;list=lab.examples[group];i=0
    setMode(['actions','casual','haiku'].includes(group)?'sample':'greedy')
    draw()
  })
  for(const btn of document.querySelectorAll('[data-mode]'))btn.addEventListener('click',()=>{setMode(btn.dataset.mode);draw()})
  $('jump').addEventListener('change',()=>{
    i=Math.min(list.length,Math.max(1,Math.floor(Number($('jump').value)||1)))-1
    draw()
  })
  $('jump').addEventListener('keydown',e=>{if(e.key==='Enter') $('jump').blur()})
  $('prev').addEventListener('click',()=>{i=(i+list.length-1)%list.length;draw()})
  $('next').addEventListener('click',()=>{i=(i+1)%list.length;draw()})
  $('run').addEventListener('change',()=>{run=Number($('run').value)-1;draw()})
  $('toc').addEventListener('change',e=>{
    const dest=$(e.target.value)
    if(dest) dest.scrollIntoView({block:'start'})
    e.target.value=''
  })
  function openCase(btn) {
    run=0
    $('run').value='1'
    group=btn.dataset.suite
    $('suite').value=group
    list=lab.examples[group]
    i=Number(btn.dataset.number)-1
    setMode(btn.dataset.decoding||'greedy')
    draw()
    $('examples-section').scrollIntoView({block:'start'})
    $('suite').focus({preventScroll:true})
  }
  for(const btn of document.querySelectorAll('[data-suite]'))btn.addEventListener('click',()=>openCase(btn))
  setMode('greedy')
  draw()
})()
