from pathlib import Path
src=Path(__file__).with_name('ideas783.py').read_text()
exec(src[:src.index('\nwith sync_playwright() as pw:')],globals())
def observations(p,c):
 ready(p)
 ev(p,"""async()=>{
 const children=Array.from({length:5},(_,i)=>node('a'+i));
 await seed([node('p',children)]);window.findAll=s=>[...document.querySelectorAll(s)];
 }""")
 p.wait_for_timeout(600)
 for depth in (1,2):
  if depth==2: ev(p,"async()=>{await seed([node('p',[node('a',Array.from({length:8},(_,i)=>node('d'+i)))])])}")
  owner='p' if depth==1 else 'a'
  child='a0' if depth==1 else 'd0'
  rem=p.locator('[data-action=delete][data-id='+child+']')
  rem.click();rem.click()
  check(not p.locator('[data-addchild='+owner+']').count(),'deleted place must remain reserved')
  if p.locator('#undo-toast.show').count():p.locator('#undo-btn').click(timeout=1600)
  check(ev(p,'id=>findIdeaNode(id).node.children.length',owner)==(5 if depth==1 else 8))
  print('limit'+str(depth),ev(p,"""id=>({children:findIdeaNode(id).node.children.map(n=>n.text),label:findAll('.idea-child-limit').map(x=>x.innerText),onDisk:indexIdeas(JSON.parse(localStorage.getItem(SK)).ideaTree.roots).get(id).node.children.length})""",owner))
 ev(p,"""async()=>{await seed([node('left'),node('right')],{},{left:{tags:['Work','Project'],subtasks:[{id:'one',text:'Task 1',done:true}]},right:{tags:['Project']}});openIdeaDetail('left')}""")
 p.locator('[data-tag-edit=Project]').dblclick()
 p.locator('[data-detail-field=tagRename]').fill('work');p.locator('[data-detail-save=tagRename]').click()
 print('equivalent tags',ev(p,"[allIdeaTags(),getIdeaMeta('left').tags,getIdeaMeta('right').tags]"))
 p.locator('[data-step-delete]').click()
 print('delete step',ev(p,"[getIdeaMeta('left').subtasks.length,!!q('#err-dlg'),!!q('#undo-toast.show'),!!q('[data-tag-undo]')]"))
 ev(p,"""async()=>{closeIdeaDetail();await seed([{...node('u'),text:'ONE\\nTWO\\nhttps://example.com/'+('abcdef'.repeat(50))}]);renderToday();openIdeaDetail('u')}""")
 p.wait_for_timeout(400)
 for w in [320,375,390,430]:
  p.set_viewport_size({'width':w,'height':844});p.wait_for_timeout(160)
  print('text',w,ev(p,"""()=>{let e=q('#idea-detail-text-view'),s=q('#idea-detail-sheet');return {rendered:e.innerText.slice(0,12),original:rootIdeas()[0].text.slice(0,12),width:s.clientWidth,scroll:s.scrollWidth,innerWidth:e.clientWidth,textWidth:e.scrollWidth,wrap:getComputedStyle(e).overflowWrap,whitespace:getComputedStyle(e).whiteSpace,bank:q('.ibank-txt').innerText.slice(0,12),today:q('#idea-list .etxt').innerText.slice(0,12)}}"""))
  if w==390:p.screenshot(path=str(OUT/'long-url.png'))
 ev(p,"""async()=>{closeIdeaDetail();await seed([node('p',[node('s')])],{},{p:{tags:['Same']},s:{tags:['Same']}})}""")
 ev(p,"""()=>{deleteIdeaById('s');openIdeaDetail('p')}""")
 p.locator('[data-tag-edit=Same]').dblclick();p.locator('[data-detail-field=tagRename]').fill('Next');p.locator('[data-detail-save=tagRename]').click()
 p.locator('#idea-detail-close').click()
 if p.locator('#undo-toast.show').count():p.locator('#undo-btn').click(timeout=2000)
 print('branch undo after rename',ev(p,"[!!findIdeaNode('s'),allIdeaTags(),getIdeaMeta('p').tags,getIdeaMeta('s').tags]"))
 return 'Observations, not assertions'
def case_import(p,c):
 ready(p)
 r=ev(p,"""async()=>{
 const first='2025-02-01',middle='2025-02-02',last='2025-02-03';
 const roots=[node('a',[],first),node('p',[node('l',[],first),node('c',[],middle),node('r',[],last)],middle),node('z',[],last)];
 await seed(roots);
 const full=structuredClone(await buildFullExportObj()),part=structuredClone(await buildPeriodExportObj(middle,middle));
 const walk=arr=>[...indexIdeas(arr).keys()];
 const x=planIdeaImport(validateJournal(part),validateJournal(full));
 return {original:walk(roots),period:walk(part.ideaTree.roots),afterFull:walk(x.data.ideaTree.roots)};
 }""")
 print('ordering',r)
 return 'Observed order comparison'
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 for fn in [paths,observations,case_import]:run('ideas783_'+fn.__name__,['Additional'],fn)
 browser.close()
server.shutdown()

raise SystemExit(any(r['status']=='FAIL' or r.get('pageErrors') for r in results))
