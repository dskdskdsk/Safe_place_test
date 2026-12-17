"""Audit acceptance checks for 78.6.1. Run beside tests/ideas783.py.
These checks intentionally go red on 78.6.1. No personal data or Gemini calls.
"""
from pathlib import Path
src=Path(__file__).with_name('ideas783.py').read_text()
exec(src[:src.index('\nwith sync_playwright() as pw:')],globals())

def period_export(p,c):
 ready(p)
 ev(p,"""()=>{
 const k=addDaysKey(TODAY,-5);window.testKey=k;
 addRootIdea('TreeOnly',k);
 if(S.days[k]||!hasRealContent(k))throw Error('fixture missing tree-only day');
 window.sent=[];
 shareOrDownloadZip=async(blob,name)=>{sent.push({blob,name});return true};
 }""")
 p.locator('[data-page=settings]').click();p.locator('#export-grp .exp-ch').click()
 for sel in ['#export-period-from','#export-period-to']:p.locator(sel).fill(ev(p,'testKey'))
 p.locator('#export-period-btn').click();p.wait_for_function("!q('#export-period-btn').disabled")
 check(ev(p,'sent.length===1'),p.locator('#export-period-error').inner_text())
 check(ev(p,"""async()=>{
 const zip=await JSZip.loadAsync(sent[0].blob),json=Object.keys(zip.files).find(x=>x.endsWith('.json'));
 const obj=JSON.parse(await zip.file(json).async('string'));
 return obj.ideaTree.roots[0].text==='TreeOnly'&&!S.days[testKey];
 }"""),'Expected dated idea without a synthetic empty day')

def wrap(p,c):
 ready(p)
 ev(p,"""async()=>{await seed([{...node('u'),text:'ONE\\nTWO\\nhttps://example.com/'+('abcdef'.repeat(50))}]);openIdeaDetail('u')}""")
 p.wait_for_timeout(450)
 sizes=[]
 for width in [320,375,390,430]:
  p.set_viewport_size({'width':width,'height':844})
  sizes.append(ev(p,"""()=>{let e=q('#idea-detail-text-view'),s=q('#idea-detail-sheet');return [s.clientWidth,s.scrollWidth,e.innerText.startsWith('ONE\\nTWO'),q('.ibank-txt').innerText.startsWith('ONE\\nTWO')]}"""))
 check(all(w+1>=sw and a and b for w,sw,a,b in sizes),sizes)

def anchor(p,c):
 ready(p);ev(p,"()=>seed(Array.from({length:6},(_,i)=>node('p'+i)))")
 p.wait_for_timeout(550)
 p.locator('[data-addchild=p2]').click()
 p.locator('#idea-addchild-input-p2').fill('NEW ON 4th')
 p.locator('[data-addchild-save=p2]').click()
 check(ev(p,"findIdeaNode('p2').node.children.length===1"))
 check(ev(p,"bankIds().includes('p2')&&bankIds().includes(findIdeaNode('p2').node.children[0].id)"),ev(p,'bankIds()'))

def normalized_tags(p,c):
 ready(p);ev(p,"""async()=>{await seed([node('a'),node('b')],{},{a:{tags:['Work','Project']},b:{tags:['Project']}});openIdeaDetail('a')}""")
 p.locator('[data-tag-edit=Project]').dblclick()
 p.locator('[data-detail-field=tagRename]').fill('work');p.locator('[data-detail-save=tagRename]').click()
 check(ev(p,"allIdeaTags().length===1&&getIdeaMeta('a').tags.length===1&&getIdeaMeta('a').tags[0]===getIdeaMeta('b').tags[0]"),ev(p,"allIdeaTags()"))

def capacities(p,c):
 ready(p)
 sizes=ev(p,"""async()=>{
 const roots=[node('p',Array.from({length:5},(_,i)=>node('c'+i)))];
 roots[0].children[1].children=Array.from({length:8},(_,i)=>node('leaf'+i));
 await seed(roots);
 const result=[];
 for(const [owner,id] of [['p','c0'],['c1','leaf0']]){
  deleteIdeaById(id);
  const added=addChildIdea(owner,'New');
  if(q('#undo-toast.show'))tap('#undo-btn');
  const kids=indexIdeas(JSON.parse(localStorage.getItem(SK)).ideaTree.roots).get(owner).node.children;
  if(added&&!kids.find(n=>n.id===added.id))throw Error('lost new child');
  if(!added&&!kids.find(n=>n.id===id))throw Error('lost original child');
  result.push(kids.length);
 }
 return result;
 }""")
 check(sizes==[5,8],sizes)

def undo_labels(p,c):
 ready(p)
 ev(p,"""async()=>{await seed([node('p',[node('s')])],{},{p:{tags:['Same']},s:{tags:['Same']}});
 deleteIdeaById('s');renameIdeaTag('Same','Next');tap('#undo-btn')}""")
 check(ev(p,"getIdeaMeta('s').tags[0]==='Next'&&allIdeaTags().length===1"),ev(p,'allIdeaTags()'))

def recorded_as_child(p,c):
 ready(p)
 archive=ev(p,"""async()=>{
 const k=addDaysKey(TODAY,-1);
 await seed([node('r',[node('NESTED_ONLY',[],TODAY)],k)]);
 return await buildPeriodExportObj(TODAY,TODAY);
 }""")
 other=browser.new_context()
 try:
  other.route('**/*',lambda r:r.continue_() if r.request.url.startswith(URL) else r.abort())
  q=other.new_page();q.goto(URL);ready(q)
  ev(q,"""async obj=>{
   await safeImportJournal(obj);
   if(!findIdeaNode('NESTED_ONLY'))throw Error('lost on import');
   window.calls=[];callGemini=async prompt=>{calls.push(prompt);return 'OK'};
   setAiEnabled(true);addSummaryEntry('PUBLIC');renderToday();tap('#ai-day-btn')
  }""",archive)
  q.wait_for_function("calls.length===1",timeout=5000)
  check(ev(q,"!calls[0].includes('NESTED_ONLY')"),'Former sub-idea included in local AI prompt')
 finally:other.close()

with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 for fn in [period_export,wrap,anchor,normalized_tags,capacities,undo_labels,recorded_as_child]:
  run('gap_'+fn.__name__,['proposed acceptance'],fn)
 browser.close()
server.shutdown()
raise SystemExit(any(r['status']=='FAIL' or r.get('pageErrors') for r in results))
