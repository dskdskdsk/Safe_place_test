"""Event drafts are scoped to date and ID, isolated from journal and safe on import."""
from pathlib import Path
src=Path(__file__).with_name('regression.py').read_text()
exec(src[:src.index('with sync_playwright() as pw:')],globals())

def setup(p):
 p.wait_for_function('_writeReady')
 ev(p,"()=>{addDayEvent('First');addDayEvent('Second');renderToday();window.firstDate=activeDay;window.firstId=day().events[0].id}")

def navigation(p,c):
 setup(p)
 f=p.locator('#event-in');f.fill('TODAY DRAFT')
 f.evaluate("e=>e.setSelectionRange(2,7)")
 p.locator('#day-prev-btn').click()
 check(f.input_value()=='','draft moved to yesterday')
 f.fill('YESTERDAY DRAFT')
 p.locator('#day-next-btn').click()
 check(f.input_value()=='TODAY DRAFT')
 check(f.evaluate('e=>[e.selectionStart,e.selectionEnd]')==[2,7])
 p.locator('[data-page="settings"]').click();p.locator('[data-page="today"]').click()
 check(f.input_value()=='TODAY DRAFT')
 p.locator('#event-add').click()
 check(f.input_value()=='' and ev(p,"day().events.at(-1).text==='TODAY DRAFT'"))
 p.locator('#day-prev-btn').click();check(f.input_value()=='YESTERDAY DRAFT')
 p.locator('#event-add').click()
 check(ev(p,"day().events.length===1&&day().events[0].text==='YESTERDAY DRAFT'"))
 p.locator('#day-next-btn').click();check(f.input_value()=='')
 return 'Composer text and selection isolated per date, tabs preserve draft, successful add clears only its date'

def editing(p,c):
 setup(p)
 p.locator('#event-list [data-edit]').first.click()
 f=p.locator('#event-list textarea').first;f.fill('UNSAVED EDIT');f.evaluate("e=>e.setSelectionRange(1,6)")
 ev(p,"()=>renderToday()")
 check(p.locator('#event-list textarea').evaluate('e=>document.activeElement===e'),'rerender interrupted active editor')
 check(p.locator('#event-list textarea').evaluate('e=>[e.selectionStart,e.selectionEnd]')==[1,6])
 p.locator('#event-in').fill('THIRD')
 p.locator('#event-add').click()
 f=p.locator('#event-list textarea').first
 check(f.input_value()=='UNSAVED EDIT' and f.evaluate('e=>[e.selectionStart,e.selectionEnd]')==[1,6])
 check(not f.evaluate('e=>document.activeElement===e'),'rerender stole focus')
 p.locator('#day-prev-btn').click();check(p.locator('#event-list textarea').count()==0)
 p.locator('#day-next-btn').click();check(p.locator('#event-list textarea').input_value()=='UNSAVED EDIT')
 p.locator('[data-page="notes"]').click();p.locator('[data-page="today"]').click()
 check(p.locator('#event-list textarea').input_value()=='UNSAVED EDIT')
 p.locator('#event-list .save').click()
 check(ev(p,"day().events[0].text==='UNSAVED EDIT'&&day().events.length===3&&eventDrafts.size===0"))
 ev(p,"()=>renderToday()");check(p.locator('#event-list textarea').count()==0)
 p.locator('#event-list [data-edit]').first.click();p.locator('#event-list textarea').fill('CANCEL ME')
 p.locator('#event-list textarea').press('Escape')
 check(ev(p,"day().events[0].text==='UNSAVED EDIT'&&eventDrafts.size===0"))
 ev(p,"()=>renderToday()");check(p.locator('#event-list textarea').count()==0)
 return 'Adding another event, date and tab navigation preserve editor text/selection, save/cancel clear only chosen draft'

def isolation(p,c):
 setup(p)
 p.locator('#event-in').fill('SECRET_NEW_DRAFT')
 p.locator('#event-list [data-edit]').first.click();p.locator('#event-list textarea').fill('SECRET_EDIT_DRAFT')
 r=ev(p,"""async()=>{
 const raw=JSON.stringify(await buildFullExportObj()),period=JSON.stringify(await buildPeriodExportObj(TODAY,TODAY));
 searchQuery='secret';renderNotesList();
 return [raw.includes('SECRET'),period.includes('SECRET'),JSON.stringify(aiSources()).includes('SECRET'),
 document.querySelectorAll('#notes-content .nday-compact').length,
 readMemoryDay(S,TODAY).events[0].text,day().events.length, countSessionEdits({[TODAY]:day()})];
 }""")
 check(r==[False,False,False,0,'First',2,2],r)
 return 'Drafts absent from full/period export, search, AI source data and memories; import warning counts both'

def quota(p,c):
 setup(p)
 p.locator('#event-list [data-edit]').first.click();p.locator('#event-list textarea').fill('KEEP_ON_FAILURE')
 ev(p,"()=>{window.originalEventSet=Storage.prototype.setItem;Storage.prototype.setItem=function(k,v){if(k===SK)throw new DOMException('full','QuotaExceededError');return originalEventSet.call(this,k,v)}}")
 p.locator('#event-list .save').click()
 ev(p,"()=>Storage.prototype.setItem=originalEventSet")
 check(p.locator('#event-list textarea').input_value()=='KEEP_ON_FAILURE')
 check(ev(p,"day().events[0].text==='First'&&!dirty"))
 p.locator('#err-dlg .ob-next').click()
 ev(p,"()=>renderToday()")
 check(p.locator('#event-list textarea').input_value()=='KEEP_ON_FAILURE')
 p.locator('#event-list .save').click()
 check(ev(p,"day().events[0].text==='KEEP_ON_FAILURE'&&eventDrafts.size===0"))
 return 'Failed save preserves editor draft through rerender, retry saves once and clears it'

def imports(p,c):
 setup(p)
 p.locator('#event-in').fill('COMPOSER')
 p.locator('#event-list [data-edit]').first.click();p.locator('#event-list textarea').fill('EDITOR')
 # Another date has independent edits and must survive a replacement of today.
 p.locator('#day-prev-btn').click()
 p.locator('#event-in').fill('OTHER_DAY')
 p.locator('#day-next-btn').click()
 r=ev(p,"""async()=>{
 const before=JSON.stringify([...readEventDrafts()]);
 let failed=false;try{await safeImportJournal({days:{[TODAY]:{events:[null]}}})}catch{failed=true}
 if(!failed||JSON.stringify([...readEventDrafts()])!==before)throw Error('rejected import lost draft');
 // Voice-only restore must leave event content/drafts available.
 const zip=new JSZip();zip.file('manifest.json',JSON.stringify({entries:[{dayKey:TODAY,entryId:'voice',audioId:'x'}]}));zip.file('x.webm','WAV');
 setVoiceEnabled(true);await restoreVoiceEntriesFromZip(zip);renderToday();
 if(document.querySelector('#event-in').value!=='COMPOSER'||document.querySelector('#event-list textarea').value!=='EDITOR')throw Error('voice import lost event draft');
 await safeImportJournal({days:{[TODAY]:{events:[{id:firstId,text:'REPLACED'}]}}});
 return [document.querySelector('#event-in').value,document.querySelectorAll('#event-list textarea').length,day().events[0].text];
 }""")
 check(r==['',0,'REPLACED'],r)
 p.locator('#day-prev-btn').click();check(p.locator('#event-in').input_value()=='OTHER_DAY')
 return 'Rejected and voice-only imports preserve drafts, successful replacement clears only affected date even for same ID'

def import_cancel_failure(p,c):
 setup(p)
 p.locator('#event-in').fill('NEW_DRAFT')
 p.locator('#event-list [data-edit]').first.click();p.locator('#event-list textarea').fill('EDIT_DRAFT')
 ev(p,"""()=>{window.importEnded=null;safeImportJournal({days:{[TODAY]:{events:[]}}},null,false,true).then(()=>importEnded='ok').catch(()=>importEnded='cancelled')}""")
 p.locator('#err-dlg').wait_for()
 check('2' in p.locator('#err-dlg').inner_text(),'warning missed two drafts')
 p.locator('#err-dlg .ob-skip').click()
 p.wait_for_function("importEnded==='cancelled'")
 check(p.locator('#event-in').input_value()=='NEW_DRAFT' and p.locator('#event-list textarea').input_value()=='EDIT_DRAFT')
 r=ev(p,"""async()=>{
 const before=localStorage.getItem(SK),old=Storage.prototype.setItem;
 Storage.prototype.setItem=function(k,v){if(k===SK)throw new DOMException('full','QuotaExceededError');return old.call(this,k,v)};
 let failed=false;try{await safeImportJournal({days:{[TODAY]:{events:[]}}})}catch{failed=true}finally{Storage.prototype.setItem=old}
 renderToday();
 return [failed,localStorage.getItem(SK)===before,document.querySelector('#event-in').value,
 document.querySelector('#event-list textarea').value,day().events.length];
 }""")
 check(r==[True,True,'NEW_DRAFT','EDIT_DRAFT',2],r)
 return 'Replacement warns about two drafts; cancellation and failed import commit preserve both drafts and journal'

def race(p,c):
 setup(p)
 p.locator('#event-in').fill('BEFORE')
 r=ev(p,"""async()=>{
 const original=_openPDB;let pause,resume;
 _openPDB=()=>{pause=new Promise(r=>resume=r);return pause.then(()=>original())};
 const disk=localStorage.getItem(SK);
 const pending=safeImportJournal({days:{[TODAY]:{events:[]}}});
 await Promise.resolve();
 const f=document.querySelector('#event-in');f.value='DURING_IMPORT';f.dispatchEvent(new Event('input'));
 resume();
 let failed=false;try{await pending}catch{failed=true}finally{_openPDB=original}
 return [failed,localStorage.getItem(SK)===disk,f.value,day().events.length,_importBusy];
 }""")
 check(r==[True,True,'DURING_IMPORT',2,False],r)
 return 'Typing during asynchronous import aborts replacement, keeps live draft and journal'

def deletion_and_wipe(p,c):
 setup(p)
 p.locator('#event-list [data-edit]').first.click();p.locator('#event-list textarea').fill('DELETE THIS DRAFT')
 p.locator('#event-list li').nth(1).locator('[data-edit]').click()
 p.locator('#event-list textarea').nth(1).fill('KEEP THIS DRAFT')
 ev(p,"()=>{deleteDayEvent(firstId);renderToday()}")
 check(p.locator('#event-list textarea').input_value()=='KEEP THIS DRAFT')
 check(ev(p,"!eventDrafts.has(eventDraftKey(firstDate,firstId))"))
 p.locator('#event-in').fill('COMPOSER')
 ev(p,"async()=>{await wipeAllData({undoable:false});renderToday()}")
 check(p.locator('#event-in').input_value()=='' and ev(p,"eventDrafts.size===0"))
 return 'Deleting one event clears only its editor, successful wipe removes all session drafts'

with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 for name,fn in [('event_navigation',navigation),('event_editing',editing),('event_isolation',isolation),('event_quota',quota),('event_imports',imports),('event_import_cancel_failure',import_cancel_failure),('event_race',race),('event_cleanup',deletion_and_wipe)]:
  run(name,['77.1 B'],fn)
 browser.close()
server.shutdown()
raise SystemExit(any(r['status']=='FAIL' or r.get('pageErrors') for r in results))
