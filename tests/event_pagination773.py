"""Five-item event pages, ID addressing, drafts, imports and complete consumers."""
from pathlib import Path
src=Path(__file__).with_name('regression.py').read_text()
exec(src[:src.index('with sync_playwright() as pw:')],globals())

def setup(p,n):
 p.wait_for_function('_writeReady')
 ev(p,"""n=>{
 window.seedEvents=(n,date=activeDay)=>{
  day(date).events=Array.from({length:n},(_,i)=>({id:'ev_'+date+'_'+i,text:'Event '+i,time:'09:00'}));
  eventPages.delete(date);markNow();renderToday();
 };
 seedEvents(n);
 }""",n)

def bounds(p,c):
 setup(p,0)
 for n in [0,1,5,6,10,11,20]:
  ev(p,"n=>seedEvents(n)",n)
  source=ev(p,"JSON.stringify(S)");disk=ev(p,"localStorage.getItem(SK)")
  pages=max(1,(n+4)//5)
  check(p.locator('#event-page-label').inner_text()==f'{pages} / {pages}',n)
  check(p.locator('#event-page-controls').is_visible()==(n>5),n)
  check(p.locator('#event-list li').count()==(min(5,n) if pages==1 else n-(pages-1)*5),n)
  check(p.locator('#event-next-page').is_disabled())
  if n>5:
   for page in range(pages-2,-1,-1):
    p.locator('#event-prev-page').click()
    actual=p.locator('#event-list .etxt').all_text_contents()
    check(actual==[f'Event {i}' for i in range(page*5,min(n,(page+1)*5))],actual)
   check(p.locator('#event-prev-page').is_disabled())
   for page in range(1,pages):p.locator('#event-next-page').click()
  check(ev(p,"JSON.stringify(S)")==source and ev(p,"localStorage.getItem(SK)")==disk,'paging mutated journal')
 return '0/1/5/6/10/11/20 events, five per page, latest on first view, correct ordered subsets and boundary buttons'

def identity(p,c):
 setup(p,11)
 p.locator('#event-list [data-edit]').click()
 p.locator('#event-list textarea').fill('Edited last')
 p.locator('.event-time-input').fill('06:30')
 p.locator('#event-list .save').click()
 check(ev(p,"day().events[10].text==='Edited last'&&day().events[10].time==='06:30'&&day().events[0].text==='Event 0'"))
 check(p.locator('#event-page-label').inner_text()=='3 / 3')
 p.locator('#event-prev-page').click()
 ev(p,"()=>{day().events[6].text='Same';day().events[7].text='Same';markNow();renderToday()}")
 p.locator('#event-list li').nth(1).locator('[data-edit]').click()
 p.locator('#event-list textarea').fill('Edited six');p.locator('#event-list .save').click()
 check(ev(p,"day().events[6].text==='Edited six'&&day().events[7].text==='Same'"))
 b=p.locator('#event-list li').nth(2).locator('.edel');b.click();b.click()
 check(ev(p,"!day().events.some(e=>e.id==='ev_'+activeDay+'_7')&&day().events[2].text==='Event 2'"))
 return 'Later-page edit/time/delete address full ID, duplicate text stays distinct, editing preserves selected page'

def drafts(p,c):
 setup(p,11)
 p.locator('#event-list [data-edit]').click()
 p.locator('#event-list textarea').fill('LAST DRAFT')
 p.locator('.event-time-input').fill('07:05')
 p.locator('#event-list textarea').evaluate('e=>e.setSelectionRange(1,5)')
 p.locator('#event-prev-page').click()
 p.locator('#event-list [data-edit]').first.click();p.locator('#event-list textarea').fill('MIDDLE DRAFT')
 p.locator('#event-next-page').click()
 check(p.locator('#event-list textarea').input_value()=='LAST DRAFT' and p.locator('.event-time-input').input_value()=='07:05')
 check(p.locator('#event-list textarea').evaluate('e=>[e.selectionStart,e.selectionEnd]')==[1,5])
 check(not p.locator('#event-list textarea').evaluate('e=>document.activeElement===e'),'paging opened keyboard')
 p.locator('#day-prev-btn').click();p.locator('#day-next-btn').click()
 check(p.locator('#event-page-label').inner_text()=='3 / 3')
 p.locator('#event-prev-page').click()
 check(p.locator('#event-list textarea').input_value()=='MIDDLE DRAFT')
 p.locator('#day-prev-btn').click();p.locator('#day-next-btn').click()
 check(p.locator('#event-page-label').inner_text()=='2 / 3')
 check(p.locator('#event-list textarea').input_value()=='MIDDLE DRAFT')
 p.locator('#event-in').fill('COMPOSER')
 p.locator('#event-prev-page').click()
 check(p.locator('#event-in').input_value()=='COMPOSER')
 p.locator('#event-next-page').click()
 check(p.locator('#event-list textarea').input_value()=='MIDDLE DRAFT')
 p.locator('#event-add').click()
 check(p.locator('#event-page-label').inner_text()=='3 / 3')
 check(p.locator('#event-list textarea').input_value()=='LAST DRAFT')
 p.locator('#event-prev-page').click()
 check(p.locator('#event-list textarea').input_value()=='MIDDLE DRAFT')
 return 'Text/time/selection drafts survive paging/date navigation, composer unchanged, per-date page remembered without keyboard stealing'

def add_delete(p,c):
 setup(p,5)
 p.locator('#event-in').fill('Sixth');p.locator('#event-add').click()
 check(p.locator('#event-page-label').inner_text()=='2 / 2' and p.locator('#event-list .etxt').inner_text()=='Sixth')
 b=p.locator('#event-list .edel');b.click();b.click()
 check(p.locator('#event-list li').count()==5 and not p.locator('#event-page-controls').is_visible())
 ev(p,"()=>seedEvents(11)")
 b=p.locator('#event-list .edel');b.click();b.click()
 check(p.locator('#event-page-label').inner_text()=='2 / 2' and p.locator('#event-list li').count()==5)
 # Failed add must leave both page and typed text, successful retry jumps to the latest page.
 p.locator('#event-prev-page').click();p.locator('#event-in').fill('New last')
 ev(p,"()=>{window.originalPageSet=Storage.prototype.setItem;Storage.prototype.setItem=function(k,v){if(k===SK)throw new DOMException('full','QuotaExceededError');return originalPageSet.call(this,k,v)}}")
 p.locator('#event-add').click()
 ev(p,"()=>Storage.prototype.setItem=originalPageSet")
 check(p.locator('#event-page-label').inner_text()=='1 / 2' and p.locator('#event-in').input_value()=='New last')
 p.locator('#err-dlg .ob-next').click();p.locator('#event-add').click()
 check(p.locator('#event-page-label').inner_text()=='3 / 3' and p.locator('#event-list .etxt').inner_text()=='New last')
 check(ev(p,"day().events.length===11"))
 return 'Adding jumps to new item, deleting final-page item clamps or hides controls, failed add preserves page/draft, retry is unique'

def complete_data(p,c):
 setup(p,20)
 r=ev(p,"""async()=>{
 const full=await buildFullExportObj(),period=await buildPeriodExportObj(TODAY,TODAY);
 const counts=[];
 for(const data of [full,period]){
  const {zipBlob}=await buildCombinedZip(data,'journal.json'),z=await JSZip.loadAsync(zipBlob);
  counts.push(JSON.parse(await z.file('journal.json').async('string')).days[TODAY].events.length);
 }
 searchQuery='event 0';renderNotesList();renderCal();
 return [...counts,document.querySelectorAll('#notes-content .nday-compact').length,
 readMemoryDay(S,TODAY).events.length,JSON.parse(aiSources()).days[TODAY].events.length,
 JSON.stringify(full).includes('eventPages'),calcStreakStats().current];
 }""")
 check(r==[20,20,1,20,20,False,1],r)
 for _ in range(3):p.locator('#event-prev-page').click()
 p.reload();p.wait_for_function('_writeReady')
 check(p.locator('#event-page-label').inner_text()=='4 / 4')
 check(ev(p,"day().events.length===20"))
 return 'Hidden events remain searchable, both ZIPs/memories/AI sources use all 20, page state stays out of exports, reload defaults to latest'

def imports(p,c):
 setup(p,20)
 for _ in range(3):p.locator('#event-prev-page').click()
 r=ev(p,"""async()=>{
 setVoiceEnabled(true);
 const zip=new JSZip();zip.file('manifest.json',JSON.stringify({entries:[{dayKey:TODAY,entryId:'voice',audioId:'x'}]}));zip.file('x.webm','WAV');
 await restoreVoiceEntriesFromZip(zip);renderToday();
 const before=document.querySelector('#event-page-label').textContent;
 const events=Array.from({length:7},(_,i)=>({id:'replacement_'+i,text:'Replacement '+i}));
 await safeImportJournal({days:{[TODAY]:{events}}});
 return [before,document.querySelector('#event-page-label').textContent,day().events.length];
 }""")
 check(r==['1 / 4','2 / 2',7],r)
 check(p.locator('#event-list .etxt').all_text_contents()==['Replacement 5','Replacement 6'])
 ev(p,"async()=>{await wipeAllData({undoable:false});renderToday()}")
 check(not p.locator('#event-page-controls').is_visible() and p.locator('#event-list li').count()==0)
 return 'Voice-only import preserves selected page, full replacement resets affected date to latest, wipe clears pagination'

def accessible(p,c):
 setup(p,11)
 p.locator('#event-prev-page').focus();p.locator('#event-prev-page').press('Enter')
 check(p.locator('#event-prev-page').evaluate('e=>document.activeElement===e'))
 p.locator('#event-prev-page').press('Enter')
 check(p.locator('#event-next-page').evaluate('e=>document.activeElement===e'))
 for width in [320,375,390,430]:
  p.set_viewport_size({'width':width,'height':844})
  for lang in ['uk','en']:
   for dark in [False,True]:
    ev(p,"([lang,dark])=>{S.settings.lang=lang;applyTheme(dark);applyI18n();renderToday()}",[lang,dark])
    check(ev(p,"document.body.scrollWidth<=innerWidth+1"))
    label=p.locator('#event-page-controls').get_attribute('aria-label')
    check(label==('Сторінки подій дня' if lang=='uk' else 'Day event pages'),label)
    check(p.locator('#event-next-page').evaluate('e=>{const r=e.getBoundingClientRect();return r.width>=44&&r.height>=44}'))
    p.locator('#event-page-controls').evaluate("e=>e.scrollIntoView({block:'center'})")
    check(p.locator('#event-page-controls').evaluate("e=>{const r=e.getBoundingClientRect();return r.top>=document.querySelector('.topbar').getBoundingClientRect().bottom&&r.bottom<=document.querySelector('.bnav').getBoundingClientRect().top}"),'controls hidden by fixed navigation')
    if width==375 and lang=='uk' and dark:
     p.screenshot(path=str(OUT/'event-pagination-375-dark.png'))
 return 'Keyboard focus stays in stable controls with boundary fallback, UK/EN labels, both themes and 320/375/390/430 px'

with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 for name,fn in [('event_page_bounds',bounds),('event_page_identity',identity),('event_page_drafts',drafts),('event_page_add_delete',add_delete),('event_page_data',complete_data),('event_page_imports',imports),('event_page_access',accessible)]:
  run(name,['77.3'],fn)
 browser.close()
server.shutdown()
raise SystemExit(any(r['status']=='FAIL' or r.get('pageErrors') for r in results))
