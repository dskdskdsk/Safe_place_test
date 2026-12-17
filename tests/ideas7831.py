"""Focused checks for completing branches, month labels, tag reset and arrow targets."""
from pathlib import Path
base=Path(__file__).with_name('ideas783.py').read_text()
exec(base[:base.index('\nwith sync_playwright() as pw:')],globals())

def completion(p,c):
 ready(p);ev(p,"()=>seed([node('p',[node('a'),node('b')]),node('other')],{b:'pending'})")
 p.locator('.ibank-check[data-id=p]').click()
 check(ev(p,"['p','a','b'].every(id=>ideaStatus(id)==='done')&&ideaStatus('other')==='active'&&bankIds().join()==='other'"))
 p.locator('[data-tab=done]').click();check(ev(p,"bankIds().join()==='p,a,b'"))
 p.locator('[data-id=p][data-action=active]').click()
 check(ev(p,"ideaStatus('p')==='active'&&ideaStatus('a')==='done'&&ideaStatus('b')==='done'"))
 # Legacy deeper branch and an already-done parent still complete unfinished descendants.
 ev(p,"()=>seed([node('p',[node('a',[node('leaf')])])],{p:'done',a:'pending'})")
 check(ev(p,"setIdeaStatus('p','done')&&['p','a','leaf'].every(id=>ideaStatus(id)==='done')"))
 return 'Checkbox completes all sub-ideas, other roots unchanged, reopening keeps completed children, legacy branch supported'

def atomic_retry(p,c):
 ready(p);ev(p,"()=>seed([node('p',[node('a'),node('b')]),node('other')],{b:'done'},{a:{tags:['keep'],subtasks:[{text:'step',done:false}]}})")
 check(ev(p,"""()=>{
 const before=JSON.stringify(S),disk=localStorage.getItem(SK),old=Storage.prototype.setItem;let writes=0,ok;
 Storage.prototype.setItem=function(k,v){if(k===SK){writes++;throw new DOMException('full','QuotaExceededError')}return old.call(this,k,v)};
 try{ok=setIdeaStatus('p','done')}finally{Storage.prototype.setItem=old}
 return !ok&&writes===1&&JSON.stringify(S)===before&&localStorage.getItem(SK)===disk;
 }"""))
 if p.locator('#err-dlg .ob-next').count():p.locator('#err-dlg .ob-next').click()
 check(ev(p,"""()=>{
 const old=Storage.prototype.setItem;let writes=0,ok;
 Storage.prototype.setItem=function(k,v){if(k===SK)writes++;return old.call(this,k,v)};
 try{ok=setIdeaStatus('p','done')}finally{Storage.prototype.setItem=old}
 const data=JSON.parse(localStorage.getItem(SK));
 return ok&&writes===1&&['p','a','b'].every(id=>data.ideaStatus[id]==='done')&&ideaStatus('other')==='active'&&
 data.ideaMeta.a.tags[0]==='keep'&&!data.ideaMeta.a.subtasks[0].done;
 }"""))
 return 'One atomic write for the branch, quota rolls back all statuses, retry succeeds, tags and checklist progress preserved'

def months_and_tags(p,c):
 ready(p)
 check(ev(p,"""()=>{
 const ua=['Січень','Лютий','Березень','Квітень','Травень','Червень','Липень','Серпень','Вересень','Жовтень','Листопад','Грудень'];
 const en=['January','February','March','April','May','June','July','August','September','October','November','December'];
 ibankPeriod='month';
 for(const [lang,names]of [['uk',ua],['en',en]]){
  S.settings.lang=lang;
  for(let i=0;i<12;i++){
   const bounds=getIbankPeriodBounds('month',0,'2026-'+String(i+1).padStart(2,'0')+'-15');
   if(getIbankPeriodLabel(bounds)!==names[i]+' 2026')return false;
  }
 }
 return true;
 }"""))
 ev(p,"()=>seed([node('p')],{},{p:{tags:['x']}})")
 p.locator('#ibank-filter-toggle').click()
 for period in ['week','month','year','all']:
  p.locator('[data-ip='+period+']').click()
  check(bool(p.locator('#ibank-clear-selection').count())==(period!='all'))
 p.locator('[data-ip=month]').click();p.locator('#ibank-prev').click()
 p.locator('.idea-filter-chip').click()
 check(p.locator('#ibank-clear-selection').inner_text()=='Clear')
 before=ev(p,'[JSON.stringify(S.ibankState),localStorage.getItem(SK)]')
 p.locator('.idea-filter-chip').click()
 check(ev(p,"!ideaTagFilter.length&&ibankPeriod==='month'&&ibankPeriodOffset===-1&&ibankTab==='active'"))
 check(ev(p,'[JSON.stringify(S.ibankState),localStorage.getItem(SK)]')==before)
 ev(p,"()=>{S.settings.lang='uk';ideaTagFilter=['x'];renderIdeaBank(q('#ibank-inner'))}")
 check(p.locator('#ibank-clear-selection').inner_text()=='Скинути')
 p.locator('#ibank-clear-selection').click()
 check(ev(p,"!ideaTagFilter.length&&ibankPeriod==='all'&&ibankPeriodOffset===0&&ibankTab==='active'"))
 check(not p.locator('#ibank-clear-selection').count())
 return '12 months UA/EN, tag deselect keeps period, common clear resets period/tags'

def arrow(p,c):
 ready(p);ev(p,"async()=>{const root=node('p',[node('a')]);root.collapsed=true;await seed([root])}")
 for width in [320,375,390,430]:
  p.set_viewport_size({'width':width,'height':844})
  for dark in [False,True]:
   ev(p,"dark=>{applyTheme(dark);if(!rootIdeas()[0].collapsed)toggleIdeaCollapsed('p');renderIdeaBank(q('#ibank-inner'))}",dark)
   button=p.locator('[data-toggle-collapse=p]')
   r=button.bounding_box();check(r['width']==28 and r['height']==26,[width,dark,r])
   button.tap(position={'x':2,'y':13})
   check(button.get_attribute('aria-expanded')=='true' and ev(p,"!rootIdeas()[0].collapsed&&ideaDetailId===null"))
   button.press('Enter');check(button.get_attribute('aria-expanded')=='false')
   button.press('Space');check(button.get_attribute('aria-expanded')=='true')
   check(ev(p,'document.body.scrollWidth<=innerWidth+1'))
 for lang in ['uk','en']:
  ev(p,"lang=>{S.settings.lang=lang;applyI18n();renderIdeaBank(q('#ibank-inner'))}",lang)
  check(button.get_attribute('aria-label')==('Згорнути під-ідеї' if lang=='uk' else 'Collapse sub-ideas'))
 p.locator('#ibank-dash-card').screenshot(path=str(OUT/'ideas7831-arrow.png'))
 return '28×26 arrow target at four widths and two themes, edge tap and Enter/Space toggle without opening details, localized labels'

def archive(p,c):
 ready(p)
 check(ev(p,"""async()=>{
 await seed([node('p',[node('a'),node('b')])],{b:'pending'});
 const old=await buildFullExportObj();
 if(!setIdeaStatus('p','done'))return false;
 const full=await buildFullExportObj(),part=await buildPeriodExportObj(TODAY,TODAY);
 if(!['p','a','b'].every(id=>full.ideaStatus[id]==='done'&&part.ideaStatus[id]==='done'))return false;
 await safeImportJournal(old);
 return ['p','a','b'].every(id=>ideaStatus(id)==='done');
 }"""))
 p.reload();p.wait_for_function('_writeReady')
 check(ev(p,"['p','a','b'].every(id=>ideaStatus(id)==='done')"))
 return 'New statuses exported for every descendant, older archive does not undo completion, all statuses survive reload'

def hierarchy(p,c):
 ready(p);ev(p,"()=>seed([node('p')])")
 p.locator('[data-addchild=p]').click();p.locator('#idea-addchild-input-p').fill('Sub-idea');p.locator('[data-addchild-save=p]').click()
 sub=ev(p,"rootIdeas()[0].children[0].id")
 p.locator('[data-addchild="'+sub+'"]').click();p.locator('#idea-addchild-input-'+sub).fill('Detail');p.locator('[data-addchild-save="'+sub+'"]').click()
 leaf=ev(p,"rootIdeas()[0].children[0].children[0].id")
 check(p.locator('[data-addchild="'+leaf+'"]').count()==0)
 check(p.locator('.ibank-item[data-id="'+sub+'"] [data-action=pending]').count()==1)
 check(p.locator('.ibank-item[data-id="'+leaf+'"] .ibank-actions button').count()==1)
 check(p.locator('.ibank-item[data-id="'+leaf+'"] .ibank-check').count()==1)
 check(ev(p,"id=>{const before=localStorage.getItem(SK);return !addChildIdea(id,'too deep')&&localStorage.getItem(SK)===before}",leaf))
 ev(p,"id=>{addChildIdea(id,'Detail 2');addChildIdea('p','Other');addChildIdea(id,'Detail 3')}",sub)
 check(ev(p,"""id=>{
 if(indexIdeas(rootIdeas()).size!==6||!addChildIdea('p','Third child'))return false;
 while(rootIdeas()[0].children.length<5)addChildIdea('p','Another child');
 while(findIdeaNode(id).node.children.length<8)addChildIdea(id,'Another detail');
 return !addChildIdea('p','sixth')&&!addChildIdea(id,'ninth');
 }""",sub))
 check(not p.locator('[data-addchild=p]').count() and not p.locator('[data-addchild="'+sub+'"]').count())
 # Filtered ancestor names use ordinary main/sub-idea labels.
 ev(p,"id=>{setIdeaStatus(id,'done');ibankSearch='Detail';selectIbankView(q('#ibank-inner'),{tab:'active'})}",leaf)
 check('Основна ідея' in p.locator('.ibank-item[data-id=p] .ibank-meta').inner_text())
 check('Під-ідея' in p.locator('.ibank-item[data-id="'+sub+'"] .ibank-meta').inner_text())
 # Completing the parent includes the extra level and persists every status.
 ev(p,"()=>setIdeaStatus('p','done')")
 check(ev(p,"[...indexIdeas(rootIdeas()).keys()].every(id=>ideaStatus(id)==='done')"))
 p.locator('#ibank-dash-card').screenshot(path=str(OUT/'ideas7831-hierarchy.png'))
 return 'One extra nested level, five main sub-ideas and eight details per sub-idea, no further plus, quiet delete-only leaf actions, completion includes leaves'

with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 original_context=browser.new_context
 browser.new_context=lambda **kwargs:original_context(has_touch=True,is_mobile=True,**kwargs)
 for fn in [completion,atomic_retry,months_and_tags,arrow,archive,hierarchy]:run('ideas7831_'+fn.__name__,['78.3.1'],fn)
 browser.close()
server.shutdown()
raise SystemExit(any(r['status']=='FAIL' or r.get('pageErrors') for r in results))
