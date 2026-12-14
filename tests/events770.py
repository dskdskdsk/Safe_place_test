"""Day events stage A: old data, identity, atomic UI writes, ZIP and consumers."""
from pathlib import Path
src=Path(__file__).with_name('regression.py').read_text()
exec(src[:src.index('with sync_playwright() as pw:')],globals())

def legacy(p,c):
 p.wait_for_function('_writeReady')
 r=ev(p,"""async()=>{
 const source={days:{'2025-01-01':{summary:'OLD'},
   '2025-01-02':{events:['Legacy',{text:'Same',time:'00:00',extra:{keep:true}},{text:'Same',time:'00:00'},'']}}};
 const a=validateJournal(source),b=validateJournal(source),events=a.days['2025-01-02'].events;
 if(JSON.stringify(a.days['2025-01-02'].events)!==JSON.stringify(b.days['2025-01-02'].events)||source.days['2025-01-02'].events[0]!=='Legacy')throw Error('migration unstable or source mutated');
 if(new Set(events.map(e=>e.id)).size!==4||'time' in events[0]||'createdAt' in events[0]||!events[1].extra.keep)throw Error('legacy metadata changed');
 await safeImportJournal(source);
 activeDay='2025-01-02';renderToday();renderNotesList();
 if(document.querySelector('#event-list').innerText.includes('[object Object]')||
    document.querySelector('#notes-content').innerText.includes('[object Object]'))throw Error('empty legacy event rendered as object');
 activeDay='2025-01-01';renderToday();
 const input=document.querySelector('#event-in');input.value='After import';document.querySelector('#event-add').click();
 return [day().events[0].text,day().events[0].id,JSON.stringify(events)];
 }""")
 check(r[0]=='After import' and r[1].startswith('ev_'))
 p.reload();p.wait_for_function('_writeReady')
 check(ev(p,"S.days['2025-01-01'].events[0].id")==r[1])
 check(ev(p,"JSON.stringify(S.days['2025-01-02'].events)")==r[2])
 return 'Missing events initialized, legacy rows migrate without guessed time, metadata/IDs survive reload'

def invalid(p,c):
 p.wait_for_function('_writeReady')
 return ev(p,"""async()=>{
 addDayEvent('Keep');
 const bad=[[null],[42],[[]],[{}],[{text:3}],[{text:'A',time:'24:00'}],
 [{text:'A',time:'12:60'}],[{text:'A',id:''}],
 [{text:'A',id:'same'},{text:'B',id:'same'}]];
 for(const events of bad){
  const before=JSON.stringify(S),disk=localStorage.getItem(SK);
  let failed=false;try{await safeImportJournal({days:{[TODAY]:{events}}})}catch{failed=true}
  if(!failed||JSON.stringify(S)!==before||localStorage.getItem(SK)!==disk)throw Error('invalid import changed journal');
 }
 const d=validateJournal({days:{[TODAY]:{events:['old',{id:'ev_legacy_'+TODAY+'_0',text:'collision',time:'23:59'},{text:'untimed',time:null}]}}});
 if(new Set(d.days[TODAY].events.map(e=>e.id)).size!==3)throw Error('ID collision');
 return '9 malformed imports rejected atomically; valid explicit IDs, midnight, missing and nullable time supported';
 }""")

def quota(p,c):
 p.wait_for_function('_writeReady')
 r=ev(p,"""()=>{
 const input=document.querySelector('#event-in'),button=document.querySelector('#event-add');
 const before=localStorage.getItem(SK),old=Storage.prototype.setItem;
 input.value='PENDING';
 Storage.prototype.setItem=function(k,v){if(k===SK)throw new DOMException('full','QuotaExceededError');return old.call(this,k,v)};
 try{button.click()}finally{Storage.prototype.setItem=old}
 return [input.value,day().events.length,document.querySelectorAll('#event-list li').length,localStorage.getItem(SK)===before,dirty];
 }""")
 check(r==['PENDING',0,0,True,False],r)
 p.locator('#err-dlg .ob-next').click();p.locator('#err-dlg').wait_for(state='hidden')
 p.locator('#event-add').click()
 check(ev(p,"day().events.length===1&&day().events[0].text==='PENDING'&&document.querySelector('#event-in').value===''"))
 p.reload();p.wait_for_function('_writeReady')
 check(ev(p,"day().events.length===1&&day().events[0].text==='PENDING'"))
 return 'Failed add preserves input and disk, no unsaved row, one retry gives exactly one persisted event'

def identity(p,c):
 p.wait_for_function('_writeReady')
 ev(p,"()=>{addDayEvent('Same');addDayEvent('Same');renderToday();window.targetEventId=day().events[1].id}")
 p.locator('#event-list [data-edit]').nth(1).click()
 p.locator('#event-list textarea').fill('Edited second')
 # Simulate another local operation changing array positions without replacing the open editor.
 ev(p,"()=>{deleteDayEvent(day().events[0].id)}")
 p.locator('#event-list .save').click()
 check(ev(p,"day().events.length===1&&day().events[0].id===targetEventId&&day().events[0].text==='Edited second'"))
 p.reload();p.wait_for_function('_writeReady')
 ev(p,"()=>renderToday()")
 p.locator('#event-list .edel').click();p.locator('#event-list .edel').click()
 check(ev(p,"day().events.length===0"))
 return 'Duplicate labels get different IDs, inline edit finds ID after positions change, deletion survives reload'

def mutations(p,c):
 p.wait_for_function('_writeReady')
 return ev(p,"""()=>{
 addDayEvent('Keep');const id=day().events[0].id;
 const before=localStorage.getItem(SK),old=Storage.prototype.setItem;
 Storage.prototype.setItem=function(k,v){if(k===SK)throw new DOMException('full','QuotaExceededError');return old.call(this,k,v)};
 let a,b;try{a=updateDayEvent(id,'Changed');b=deleteDayEvent(id)}finally{Storage.prototype.setItem=old}
 if(a||b||day().events[0].text!=='Keep'||localStorage.getItem(SK)!==before||dirty)throw Error('failed edit/delete mutated event');
 _importBusy=true;try{if(addDayEvent('Blocked')||updateDayEvent(id,'Blocked')||deleteDayEvent(id))throw Error('write during import')}finally{_importBusy=false}
 return 'Edit and delete failure roll back, import lock blocks all event writes';
 }""")

def archives(p,c):
 p.wait_for_function('_writeReady')
 return ev(p,"""async()=>{
 addDayEvent('EventSearchToken #route');day().events[0].extra={keep:true};markNow();
 const original=JSON.stringify(day().events);
 for(const data of [await buildFullExportObj(),await buildPeriodExportObj(TODAY,TODAY)]){
  const {zipBlob}=await buildCombinedZip(data,'journal.json'),zip=await JSZip.loadAsync(zipBlob);
  const imp=JSON.parse(await zip.file('journal.json').async('string'));
  for(let i=0;i<2;i++){
   await safeImportJournal(imp,zip);
   if(JSON.stringify(day().events)!==original)throw Error('ZIP changed IDs/order/time/metadata');
  }
 }
 searchQuery='eventsearchtoken';renderNotesList();renderCal();
 if(!document.querySelector('#notes-content .nday-compact')||!hasRealContent(TODAY)||!hasMemoryContent(S,TODAY)||
    readMemoryDay(S,TODAY).events[0].text!=='EventSearchToken #route'||calcStreakStats().current!==1)throw Error('consumer lost event');
 return 'Full and period ZIP restored twice preserve IDs/order/time/metadata, text search/calendar content/streak/memories remain available';
 }""")

with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 for name,fn in [('events_legacy',legacy),('events_invalid',invalid),('events_quota',quota),('events_identity',identity),('events_mutations',mutations),('events_archives',archives)]:
  run(name,['77.0 A'],fn)
 browser.close()
server.shutdown()
raise SystemExit(any(r['status']=='FAIL' or r.get('pageErrors') for r in results))
