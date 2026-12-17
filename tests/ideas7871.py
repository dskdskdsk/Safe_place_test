"""Period ZIP, subtree provenance and day-summary privacy. Local synthetic data only."""
import zipfile
from pathlib import Path
src=Path(__file__).with_name('roundtrip.py').read_text()
exec(src[:src.index('\nwith sync_playwright() as pw:')],globals())

def download_period(p):
 with p.expect_download(timeout=9000) as d:
  p.locator('#export-period-btn').click()
 data=Path(d.value.path()).read_bytes()
 with zipfile.ZipFile(io.BytesIO(data)) as z:
  obj=json.loads(z.read(next(n for n in z.namelist() if n.endswith('.json'))))
 return data,obj

def period(p,c):
 ready(p)
 key,ident=ev(p,"""()=>{
 const k=addDaysKey(TODAY,-5);
 addRootIdea('OUTSIDE',TODAY);
 const id=addRootIdea('ONLY',k).id;
 changeIdeaMeta(id,m=>{m.tags.push('Travel');m.subtasks.push({text:'Ticket',done:true})});
 if(S.days[k])throw Error('Unexpected day record');
 return [k,id];
 }""")
 p.locator('[data-page=settings]').click()
 p.locator('#export-grp .exp-ch').click()
 fields=[p.locator('#export-period-'+s) for s in ['from','to']]
 for field in fields:field.fill(key)
 original,obj=download_period(p)
 check(not obj['days'] and [n['id'] for n in obj['ideaTree']['roots']]==[ident])
 check('OUTSIDE' not in json.dumps(obj))
 check(ev(p,'id=>deleteIdeaById(id)',ident))
 removed,obj=download_period(p)
 check(not obj['days'] and not obj['ideaTree']['roots'] and list(obj['ideaDeletions'])==[ident])
 for field in fields:field.fill(ev(p,'addDaysKey(TODAY,-6)'))
 p.locator('#export-period-btn').click()
 p.wait_for_selector('#export-period-error:visible')
 t,q=clean()
 try:
  upload(q,original)
  check(ev(q,'id=>findIdeaNode(id)?.node.text==="ONLY"&&getIdeaMeta(id).tags[0]==="Travel"&&getIdeaMeta(id).subtasks[0].done',ident))
  for data in [removed,removed,original]:
   upload(q,data)
   check(ev(q,'id=>!findIdeaNode(id)&&!!S.ideaDeletions[id]',ident))
 finally:t.close()
 return 'Real UI downloads for idea only and deletion only, empty range rejected, deletion survives repeated ZIP and older ZIP'

def nested(p,c):
 ready(p)
 ev(p,"""async()=>{
 const k='2025-02-02',outside='2025-01-15';
 await seed([node('OMITTED',[node('child',[],k)],outside),
   node('public',[node('MIDDLE',[node('leaf',[],k)],outside)],k)],
   {child:'done'},{OMITTED:{tags:['HIDDEN_TAG']},child:{tags:['kept'],subtasks:[{text:'step',done:true}]}});
 }""")
 full,part=pack(p),pack(p,True)
 with zipfile.ZipFile(io.BytesIO(bytes(part))) as z:
  raw=z.read('journal.json').decode()
  check(all(s not in raw for s in ['OMITTED','MIDDLE','HIDDEN_TAG','2025-01-15']))
 check('detachedFromParent' not in json.dumps(normalized(p)),'export mutated source')
 def verify_prompt(q):
  ev(q,"""()=>{
   activeDay='2025-02-02';setAiEnabled(true);window.sent=[];
   callGemini=async prompt=>{sent.push(prompt);return 'OK'};
   renderToday();tap('#ai-day-btn');
  }""")
  q.wait_for_function("sent.length===1&&!q('#ai-day-btn').disabled")
  check(ev(q,"sent[0].includes('Idea public')&&!/Idea child|Idea leaf|kept|HIDDEN_TAG/.test(sent[0])"),'day prompt after ZIP')
 def verify_partial(q):
  verify_prompt(q)
  check(ev(q,"""()=>{
   const k='2025-02-02';
   return findIdeaNode('child').node.detachedFromParent===true&&findIdeaNode('leaf').node.detachedFromParent===true
    &&findIdeaNode('leaf').parentId==='public'&&ideaStatus('child')==='done'&&getIdeaMeta('child').subtasks[0].done
    &&dayIdeasForDisplay(k).includes('Idea child')&&hasRealContent(k)&&summaryIdeaTextsByDate(S).get(k).join()==='Idea public';
  }"""),'lost partial provenance, metadata or local visibility')
 def verify_full(q):
  verify_prompt(q)
  check(ev(q,"""()=>findIdeaNode('child').parentId==='OMITTED'&&findIdeaNode('leaf').parentId==='MIDDLE'
   &&indexIdeas(rootIdeas()).size===5&&[...indexIdeas(rootIdeas()).values()].every(x=>!x.node.detachedFromParent)
   &&summaryIdeaTextsByDate(S).get('2025-02-02').join()==='Idea public'"""),'full links not restored')
 t,q=clean()
 try:
  upload(q,part);verify_partial(q)
  copied,subperiod=pack(q),pack(q,True)
  upload(q,full);verify_full(q)
 finally:t.close()
 for first,second,partial in [(copied,subperiod,True),(subperiod,copied,True),(full,part,False)]:
  t,q=clean()
  try:
   for file in [first,second]:
    upload(q,file)
    (verify_partial if partial else verify_full)(q)
   upload(q,full);verify_full(q)
  finally:t.close()
 return 'Partial, full and repeated ZIPs in both orders, omitted direct parent and omitted middle, clean profiles and reloads'

def merge(p,c):
 ready(p)
 return ev(p,"""async()=>{
 const plain=node('child'),marked={...plain,detachedFromParent:true};
 for(const pair of [[plain,marked],[marked,plain]]){
  await seed([structuredClone(pair[0])]);
  await safeImportJournal({days:{},ideaTree:{roots:[structuredClone(pair[1])]}});
  if(!rootIdeas()[0].detachedFromParent||summaryIdeaTextsByDate(S).size)throw Error('revision tie');
 }
 for(const bad of ['true',0,null,{}]){
  let rejected=false;
  try{validateJournal({days:{},ideaTree:{roots:[{...plain,detachedFromParent:bad}]}})}catch{rejected=true}
  if(!rejected)throw Error('accepted invalid marker');
 }
 await seed([node('parent',[node('child')])]);
 await safeImportJournal({days:{},ideaDeletions:{parent:{date:TODAY,deletedAt:Date.now()+5000}}});
 if(!findIdeaNode('child').node.detachedFromParent||rootIdeas()[0].id!=='child'||summaryIdeaTextsByDate(S).size)throw Error('orphan');
 if(!editIdeaText('child','changed')||summaryIdeaTextsByDate(S).size)throw Error('edited orphan');
 return 'Equal revisions in either order, invalid markers refused, surviving child after parent deletion and edit';
 }""")

def privacy(p,c):
 ready(p)
 ev(p,"""async()=>{
 await seed([node('PRIVATE_CHILD'),node('PUBLIC_ROOT')],{},{PRIVATE_CHILD:{tags:['SECRET_TAG']}});
 window.calls=[];window.release=null;callGemini=prompt=>{calls.push(prompt);return new Promise(r=>release=r)};
 renderToday();tap('#ai-day-btn');
 if(isAiEnabled()||calls.length)throw Error('AI disabled');
 setAiEnabled(true);addSummaryEntry('PUBLIC_ENTRY');tap('#ai-day-btn');
 }""")
 p.wait_for_function("typeof release==='function'")
 ev(p,"""async()=>{
 if(!calls[0].includes('PRIVATE_CHILD'))throw Error('fixture must begin as legacy root');
 const child={...structuredClone(findIdeaNode('PRIVATE_CHILD').node),detachedFromParent:true};
 await safeImportJournal({days:{},ideaTree:{roots:[child]}});
 release('LATE_RESPONSE');
 }""")
 p.wait_for_function("!q('#ai-day-btn').disabled")
 check(ev(p,"!q('#ai-result-body').textContent.includes('LATE_RESPONSE')&&q('#ai-day-result').style.display==='none'"))
 ev(p,"()=>{callGemini=async prompt=>{calls.push(prompt);return 'OK'};tap('#ai-day-btn')}")
 p.wait_for_function("!q('#ai-day-btn').disabled&&calls.length===2")
 check(ev(p,"""()=>calls[1].includes('PUBLIC_ROOT')&&!/PRIVATE_CHILD|SECRET_TAG/.test(calls[1])
  &&dayIdeasForDisplay(TODAY).includes('Idea PRIVATE_CHILD')&&q('#ai-result-body').textContent.includes('OK')"""))
 return 'AI off, local stub, stale reply blocked after provenance-only change, ordinary root included, detached child visible locally'

with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 errors=[]
 for fn in [period,nested,merge,privacy]:run('ideas7871_'+fn.__name__,['78.7.1'],fn)
 browser.close()
server.shutdown()
if errors:print('Other profile errors',errors)
raise SystemExit(any(r['status']=='FAIL' or r.get('pageErrors') for r in results) or bool(errors))
