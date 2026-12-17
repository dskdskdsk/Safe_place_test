"""Idea bank stage D. Synthetic journals only, with pre-limit archive fixtures."""
from pathlib import Path
src=Path(__file__).with_name('regression.py').read_text()
exec(src[:src.index('with sync_playwright() as pw:')],globals())

def ready(p):
 p.wait_for_function('_writeReady')
 ev(p,"""()=>{
 window.q=s=>document.querySelector(s);
 window.tap=s=>q(s).click();
 window.node=(id,children=[],date=TODAY)=>({id,text:'Idea '+id,date,children,collapsed:false});
 window.seed=async(roots,status={},meta={})=>{
  clearIdeaBankDrafts();S.ideaTree={roots,_migrated:true};S.ideaStatus=status;S.ideaMeta=meta;S.ideaDeletions={};
  S.dashCollapsed={...S.dashCollapsed,ibank:false};ibankTab='active';ibankPeriod='all';ibankPeriodOffset=0;ibankPage=0;ideaTagFilter=[];
  markNow();document.querySelector('[data-page=dash]').click();await renderDash();
 };
 window.bankIds=()=>[...document.querySelectorAll('#ibank-inner .ibank-item')].map(e=>e.dataset.id);
 }""")

def limits(p,c):
 ready(p);ev(p,"()=>seed([node('p')])")
 for i in range(5):
  p.locator('[data-addchild=p]').click();p.locator('#idea-addchild-input-p').fill('Child '+str(i));p.locator('[data-addchild-save=p]').click()
 check(not p.locator('[data-addchild=p]').count())
 check(p.locator('.idea-child-limit').inner_text()=='Додано всі 5 під-ідей')
 check(ev(p,"""()=>{
  const before=JSON.stringify(S),disk=localStorage.getItem(SK),child=rootIdeas()[0].children[0];
  return !addChildIdea('p','six')&&JSON.stringify(S)===before&&localStorage.getItem(SK)===disk;
 }"""))
 ev(p,"()=>deleteIdeaById(rootIdeas()[0].children[0].id)")
 check(p.locator('[data-addchild=p]').count()==0)
 p.locator('#undo-btn').click();check(not p.locator('[data-addchild=p]').count())
 return 'Five direct sub-ideas, own parent limit, denied writes immutable, delete reserves capacity and undo restores limit'

def periods(p,c):
 ready(p)
 check(ev(p,"""()=>{
 const Native=Date;
 try{
  ibankPeriod='week';ibankPeriodOffset=0;
  for(const time of ['2026-12-14T15:00:00+02:00','2026-12-20T10:00:00+02:00']){
   const at=new Native(time).getTime();window.Date=class extends Native{constructor(...a){super(...(a.length?a:[at]))}static now(){return at}};
   if(getIbankPeriodLabel()!=='14.12 – 20.12'||filterByTime(Array.from({length:7},(_,i)=>({date:'2026-12-'+(14+i)}))).length!==7)return false;
  }
 }finally{window.Date=Native}
 const cases=[['week',0,'2027-01-03','2026-12-28','2027-01-03'],['week',-1,'2027-01-04','2026-12-28','2027-01-03'],
 ['month',-1,'2027-01-02','2026-12-01','2026-12-31'],['month',0,'2024-02-28','2024-02-01','2024-02-29'],
 ['year',-1,'2027-01-02','2026-01-01','2026-12-31'],['week',0,'2026-03-29','2026-03-23','2026-03-29'],['week',0,'2026-10-25','2026-10-19','2026-10-25']];
 return cases.every(([kind,offset,anchor,from,to])=>JSON.stringify(getIbankPeriodBounds(kind,offset,anchor))===JSON.stringify({from,to}));
 }"""))
 for zone in ['Europe/Kyiv','America/New_York']:
  ctx=browser.new_context(timezone_id=zone);ctx.route('**/*',lambda r:r.continue_() if r.request.url.startswith(URL) else r.abort());page=ctx.new_page();page.goto(URL);page.wait_for_function('_writeReady')
  check(ev(page,"getIbankPeriodBounds('week',0,'2026-03-29').from==='2026-03-23'&&getIbankPeriodBounds('week',0,'2026-11-01').to==='2026-11-01'"));ctx.close()
 return 'Monday afternoon and Sunday morning include 14–20 Dec, year/month/leap-year boundaries and DST in Kyiv/New York'

def filtering(p,c):
 ready(p)
 check(ev(p,"""async()=>{
 const roots=[node('p',[node('c',[],'2026-12-14'),node('d',[],'2026-12-20'),node('x',[],'2026-12-21')],'2026-11-01'),node('other',[],'2026-12-17'),node('undated',[],undefined)];
 delete roots[2].date;
 await seed(roots,{p:'active',c:'done',d:'done',x:'done',other:'done'},{c:{tags:['a']},d:{tags:['b']},x:{tags:['a']},other:{tags:['z']}});
 const before=JSON.stringify(S),disk=localStorage.getItem(SK);
 const view=queryIdeaBank(S,{tab:'active',period:'week',anchor:'2026-12-14',tags:['a','b']});
 if(view.matches.size!==2||view.groups.length!==1||view.groups[0].id!=='p'||view.visible.size!==3||!view.forcedOpen.has('p'))return false;
 if(view.visible.has('x')||view.matches.has('p'))return false;
 if(queryIdeaBank(S,{tab:'active',period:'week',anchor:'2026-12-14'}).matches.has('undated'))return false;
 if(!queryIdeaBank(S,{tab:'active',period:'all'}).matches.has('undated'))return false;
 return before===JSON.stringify(S)&&disk===localStorage.getItem(SK);
 }"""))
 ev(p,"()=>{ibankTab='active';ideaTagFilter=['a','b'];renderIdeaBank(q('#ibank-inner'))}")
 check(ev(p,"bankIds().join()==='p,c,d,x'"))
 check(p.locator('[data-id=p].ibank-context').count()==1)
 return 'Status/date/tag AND, tag OR, descendant matches grouped once with ancestors, undated only all-time, pure query'

def paths(p,c):
 ready(p);ev(p,"async()=>{const p=node('p',[node('c')]);p.collapsed=true;await seed([p],{c:'done'},{c:{tags:['match']}});tap('#ibank-filter-toggle');tap('.idea-filter-chip')}")
 check(ev(p,"bankIds().join()==='p,c'&&rootIdeas()[0].collapsed"))
 before=ev(p,'[JSON.stringify(S),localStorage.getItem(SK)]')
 p.locator('[data-toggle-collapse=p]').click();check(ev(p,"bankIds().join()==='p'"))
 p.locator('[data-toggle-collapse=p]').click();check(ev(p,"bankIds().join()==='p,c'"))
 check(ev(p,'[JSON.stringify(S),localStorage.getItem(SK)]')==before)
 p.locator('#ibank-clear-selection').click();check(ev(p,"rootIdeas()[0].collapsed&&bankIds().join()==='p'"))
 ev(p,"async()=>{const p=node('p',[node('c',[node('g')])]);p.collapsed=true;p.children[0].collapsed=true;await seed([p],{c:'done'},{g:{tags:['match']}});tap('#ibank-filter-toggle');tap('.idea-filter-chip')}")
 check(ev(p,"bankIds().join()==='p,c,g'&&rootIdeas()[0].collapsed&&rootIdeas()[0].children[0].collapsed"))
 return 'Filtered paths open temporarily without journal writes, explicit collapse works, reset restores old collapse, legacy deeper context remains visible'

def tags_and_pages(p,c):
 ready(p)
 ev(p,"()=>seed(Array.from({length:9},(_,i)=>node('p'+i)))")
 ev(p,"()=>{ibankAnchorId=null;ibankPage=2;renderIdeaBank(q('#ibank-inner'))}")
 check(ev(p,"bankIds().join()==='p0'"));ev(p,"()=>deleteIdeaById('p0')")
 check(ev(p,'ibankPage===1'))
 p.locator('.ibank-pg-btn[data-dir="-1"]').click();check(ev(p,'ibankPage===0'))
 ev(p,"async()=>{await seed(Array.from({length:5},(_,i)=>node('p'+i)));ibankAnchorId=null;ibankPage=1;renderIdeaBank(q('#ibank-inner'));deleteIdeaById('p0')}")
 check(ev(p,"ibankPage===0&&bankIds().length===4&&!q('.ibank-pg-btn')&&q('#stat-ideas .statnum').textContent==='4'&&q('#ibank-count').textContent==='4'"))
 ev(p,"()=>changeIdeaMeta('p1',m=>m.tags.push('only'))")
 p.locator('#ibank-filter-toggle').click();p.locator('.idea-filter-chip').click();check(ev(p,"bankIds().join()==='p1'"))
 ev(p,"()=>changeIdeaMeta('p1',m=>m.tags=[])")
 check(ev(p,"!ideaTagFilter.length&&!q('.idea-filter-chip')&&!q('#ibank-clear-selection')&&!!q('.ibank-filter-note')"))
 p.locator('[data-tab=active]').click();check(not p.locator('.ibank-filter-note').count())
 p.locator('[data-tab=done]').click();check(p.locator('.ibank-empty').inner_text()=='За цими фільтрами ідей немає')
 p.locator('[data-tab=active]').click()
 ev(p,"()=>seed([])");check(p.locator('.ibank-empty').inner_text()=='Тут з’являться твої ідеї')
 return '9→8 and 5→4 pagination, first Back works, root counts, stale last tag reset, empty bank distinct from no matches'

def drafts(p,c):
 ready(p);ev(p,"()=>seed([node('a'),node('b')])")
 p.locator('[data-addchild=a]').click();f=p.locator('#idea-addchild-input-a');f.fill('Child draft');f.evaluate('e=>e.setSelectionRange(1,5)')
 p.locator('[data-tab=done]').click();p.locator('[data-tab=active]').click()
 check(f.input_value()=='Child draft' and f.evaluate('e=>[e.selectionStart,e.selectionEnd]')==[1,5])
 check(not f.evaluate('e=>document.activeElement===e'))
 ev(p,'async()=>renderDash()');check(f.input_value()=='Child draft')
 ev(p,"()=>{openIdeaDetail('a');tap('#idea-detail-text-view')}")
 p.locator('#idea-edit-textarea').fill('TITLE DRAFT');p.locator('#idea-new-tag-input').fill('TAG DRAFT');p.locator('#idea-new-subtask-input').fill('STEP DRAFT')
 ev(p,"()=>{changeIdeaMeta('a',m=>m.subtasks.push({text:'existing',done:false}));renderIdeaDetail()}")
 p.locator('[data-sti]').click()
 check(p.locator('#idea-edit-textarea').input_value()=='TITLE DRAFT')
 check(p.locator('#idea-new-tag-input').input_value()=='TAG DRAFT' and p.locator('#idea-new-subtask-input').input_value()=='STEP DRAFT')
 ev(p,"()=>{closeIdeaDetail();openIdeaDetail('b');closeIdeaDetail();openIdeaDetail('a')}")
 check(p.locator('#idea-edit-textarea').input_value()=='TITLE DRAFT')
 p.locator('#idea-edit-save-btn').click();check(not p.locator('#idea-edit-textarea').count())
 check(p.locator('#idea-new-tag-input').input_value()=='TAG DRAFT')
 ev(p,'()=>closeIdeaDetail()');p.locator('[data-addchild-save=a]').click()
 check(ev(p,"rootIdeas()[0].children[0].text==='Child draft'&&!ideaBankDrafts.has(ideaBankDraftKey('a','child'))"))
 return 'Child/title/tag/step drafts and selection survive tab changes, renderDash, checklist update and reopening, saving clears only its field'

def import_and_wipe(p,c):
 ready(p);ev(p,"()=>seed([node('a'),node('b')])")
 ev(p,"()=>{tap('[data-addchild=a]');q('#idea-addchild-input-a').value='CHILD_A';tap('[data-addchild=b]');q('#idea-addchild-input-b').value='CHILD_B';openIdeaDetail('a');tap('#idea-detail-text-view');q('#idea-edit-textarea').value='TITLE_A';q('#idea-new-tag-input').value='TAG_A';q('#idea-new-subtask-input').value='STEP_A'}")
 check(ev(p,"countSessionEdits({[TODAY]:day()})===5"))
 ev(p,"""async()=>{
 const full=JSON.stringify(await buildFullExportObj());if(full.includes('CHILD_A')||full.includes('TITLE_A'))throw Error('draft leaked');
 const zip=new JSZip();zip.file('manifest.json',JSON.stringify({entries:[{dayKey:TODAY,entryId:'voice',audioId:'x'}]}));zip.file('x.webm','WAV');
 setVoiceEnabled(true);await restoreVoiceEntriesFromZip(zip);
 const incoming=structuredClone(rootIdeas()[0]);incoming.text='IMPORTED';incoming.updatedAt=Date.now()+1000;
 window.incoming={days:{},ideaTree:{roots:[incoming]}};
 window.importDone=null;safeImportJournal(window.incoming,null,false,true).then(()=>importDone='ok').catch(()=>importDone='cancel');
 }""")
 check('4' in p.locator('#err-dlg').inner_text())
 p.locator('#err-dlg .ob-skip').click();p.wait_for_function("importDone==='cancel'")
 check(p.locator('#idea-edit-textarea').input_value()=='TITLE_A')
 check(ev(p,"""async()=>{
 const disk=localStorage.getItem(SK),old=Storage.prototype.setItem;
 Storage.prototype.setItem=function(k,v){if(k===SK)throw new DOMException('full','QuotaExceededError');return old.call(this,k,v)};
 let failed=false;try{await safeImportJournal(incoming)}catch{failed=true}finally{Storage.prototype.setItem=old}
 return failed&&disk===localStorage.getItem(SK)&&readIdeaBankDrafts().size===5;
 }"""))
 if p.locator('#err-dlg .ob-next').count():p.locator('#err-dlg .ob-next').click()
 check(ev(p,"""async()=>{
 const old=_openPDB;let resume;_openPDB=()=>new Promise(r=>resume=r).then(()=>old());
 const disk=localStorage.getItem(SK),pending=safeImportJournal(incoming);
 q('#idea-new-tag-input').value='TYPED_DURING_IMPORT';q('#idea-new-tag-input').dispatchEvent(new Event('input'));
 resume();let failed=false;try{await pending}catch{failed=true}finally{_openPDB=old}
 return failed&&disk===localStorage.getItem(SK)&&q('#idea-new-tag-input').value==='TYPED_DURING_IMPORT';
 }"""))
 ev(p,"async()=>{await safeImportJournal(incoming);await renderDash()}")
 check(ev(p,"findIdeaNode('a').node.text==='IMPORTED'&&readIdeaBankDrafts().size===1&&q('#idea-addchild-input-b').value==='CHILD_B'"))
 ev(p,"async()=>{window.backup=await wipeAllData({undoable:true});renderToday();await undoWipe(backup);await renderDash()}")
 check(ev(p,"ideaBankDrafts.size===0&&rootIdeas().length===2"))
 return 'Bank drafts excluded from exports, counted for actual changed ID, voice/cancel/failure preserve, successful import keeps other ID, wipe/undo clear drafts'

def legacy_and_responsive(p,c):
 ready(p)
 ev(p,"async()=>{const kids=Array.from({length:7},(_,i)=>node('c'+i));kids[0].children=[node('g')];await seed([node('p',kids)],{g:'done'})}")
 check(not p.locator('[data-addchild=p]').count())
 ev(p,"()=>{openIdeaDetail('g');tap('#idea-detail-text-view');q('#idea-edit-textarea').value='Edited legacy';tap('#idea-edit-save-btn');closeIdeaDetail()}")
 check(ev(p,"findIdeaNode('g').node.text==='Edited legacy'"))
 check(ev(p,"""async()=>{
 const full=await buildFullExportObj();await safeImportJournal(full);return indexIdeas(rootIdeas()).size===9&&findIdeaNode('g').node.text==='Edited legacy';
 }"""))
 # A pre-limit 100-level chain must stay readable at a narrow width.
 p.set_viewport_size({'width':320,'height':844})
 ev(p,"""async()=>{
 const root=node('deep0');let current=root;
 for(let i=1;i<=100;i++){const child=node('deep'+i);current.children.push(child);current=child}
 await seed([root]);
 }""")
 check(ev(p,"q('[data-node-id=deep100]').getBoundingClientRect().width>180&&document.body.scrollWidth<=innerWidth+1"))
 ev(p,"async()=>{const kids=Array.from({length:7},(_,i)=>node('c'+i));kids[0].children=[node('g')];await seed([node('p',kids)],{g:'done'})}")
 for width in [320,375,390,430]:
  p.set_viewport_size({'width':width,'height':844})
  for lang in ['uk','en']:
   for dark in [False,True]:
    ev(p,"v=>{S.settings.lang=v.lang;applyI18n();applyTheme(v.dark);ibankTab='active';ibankSearch='Idea g';renderIdeaBank(q('#ibank-inner'))}",{'lang':lang,'dark':dark})
    check(ev(p,"document.body.scrollWidth<=innerWidth+1&&bankIds().join()==='p,c0,g'"),[width,lang,dark])
    check(not p.locator('#ibank-clear-selection').count())
 ev(p,"()=>{S.settings.lang='uk';applyI18n();ibankTab='active';ibankPeriod='all';ibankSearch='';renderIdeaBank(q('#ibank-inner'))}")
 p.locator('#ibank-dash-card').screenshot(path=str(OUT/'ideas783-legacy.png'))
 return 'Pre-limit seven-child/deep archive remains viewable/editable/importable; filtered context and reset fit four widths, two themes and languages'

with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 for fn in [limits,periods,filtering,paths,tags_and_pages,drafts,import_and_wipe,legacy_and_responsive]:run('ideas783_'+fn.__name__,['78.3 D'],fn)
 browser.close()
server.shutdown()
raise SystemExit(any(r['status']=='FAIL' or r.get('pageErrors') for r in results))
