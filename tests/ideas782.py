"""Stage C. Today ideas, session drafts and full saved-text consumers."""
from pathlib import Path
src=Path(__file__).with_name('regression.py').read_text()
exec(src[:src.index('with sync_playwright() as pw:')],globals())

def setup(p,n=1):
 p.wait_for_function('_writeReady')
 ev(p,"""n=>{
 window.seedIdeas=(n,date=activeDay)=>{
  clearIdeaDrafts();S.ideaTree.roots=Array.from({length:n},(_,i)=>createIdea('Idea '+i,date));
  markNow();renderToday();
 };
 seedIdeas(n);window.firstDate=activeDay;window.firstId=rootIdeas()[0]?.id;
 }""",n)

def paging(p,c):
 setup(p,0)
 for n in [0,1,3,4,6,7]:
  ev(p,'n=>seedIdeas(n)',n)
  pages=max(1,(n+2)//3)
  before=ev(p,'[JSON.stringify(S),localStorage.getItem(SK)]')
  check(p.locator('#idea-page-controls span').inner_text()==f'{pages} / {pages}')
  check(p.locator('#idea-page-controls').is_visible()==(n>3))
  for page in range(pages-1,-1,-1):
   check(p.locator('#idea-list .etxt').all_text_contents()==[f'Idea {i}' for i in range(page*3,min(n,(page+1)*3))])
   if page:p.locator('#idea-prev-page').click()
  check(ev(p,'[JSON.stringify(S),localStorage.getItem(SK)]')==before,'paging wrote journal')
 p.locator('#idea-in').fill('New last');p.locator('#idea-add').click()
 check(p.locator('#idea-page-controls span').inner_text()=='3 / 3')
 check(p.locator('#idea-list .etxt').last.inner_text()=='New last')
 b=p.locator('#idea-list .edel').last;b.click();b.click()
 b=p.locator('#idea-list .edel').last;b.click();b.click()
 check(p.locator('#idea-page-controls span').inner_text()=='2 / 2')
 return '0/1/3/4/6/7 ideas, three per page, last page on first view/add, delete clamps, paging never writes journal'

def navigation(p,c):
 setup(p,7)
 p.locator('#idea-in').fill('TODAY DRAFT')
 p.locator('#idea-in').evaluate('e=>e.setSelectionRange(2,7)')
 p.locator('#idea-list [data-edit]').first.click()
 p.locator('#idea-list textarea').fill('LAST EDIT')
 p.locator('#idea-list textarea').evaluate('e=>e.setSelectionRange(1,5)')
 p.locator('#idea-prev-page').click()
 p.locator('#idea-list [data-edit]').first.click();p.locator('#idea-list textarea').fill('MIDDLE EDIT')
 p.locator('#day-prev-btn').click();check(p.locator('#idea-in').input_value()=='')
 p.locator('#idea-in').fill('YESTERDAY DRAFT')
 p.locator('#day-next-btn').click()
 check(p.locator('#idea-in').input_value()=='TODAY DRAFT')
 check(p.locator('#idea-in').evaluate('e=>[e.selectionStart,e.selectionEnd]')==[2,7])
 check(p.locator('#idea-page-controls span').inner_text()=='2 / 3')
 check(p.locator('#idea-list textarea').input_value()=='MIDDLE EDIT')
 check(not p.locator('#idea-list textarea').evaluate('e=>document.activeElement===e'),'navigation opened keyboard')
 p.locator('#idea-next-page').click()
 check(p.locator('#idea-list textarea').input_value()=='LAST EDIT')
 check(p.locator('#idea-list textarea').evaluate('e=>[e.selectionStart,e.selectionEnd]')==[1,5])
 p.locator('[data-page=settings]').click();p.locator('[data-page=today]').click()
 check(p.locator('#idea-list textarea').input_value()=='LAST EDIT')
 p.locator('#idea-list .save').click()
 check(ev(p,"rootIdeas()[6].text==='LAST EDIT'&&rootIdeas()[3].text==='Idea 3'"))
 p.locator('#idea-prev-page').click();p.locator('#idea-list textarea').press('Escape')
 check(ev(p,"rootIdeas()[3].text==='Idea 3'&&!ideaDrafts.has(ideaDraftKey(TODAY,rootIdeas()[3].id))"))
 p.locator('#day-prev-btn').click();p.locator('#idea-add').click()
 check(ev(p,"dayIdeaNodes(activeDay)[0].text==='YESTERDAY DRAFT'"))
 p.locator('#idea-in').fill('KEEP_YESTERDAY')
 p.locator('#day-next-btn').click();check(p.locator('#idea-in').input_value()=='TODAY DRAFT')
 # Simulate the owner date changing before the old field has been rendered again.
 ev(p,"()=>{window.ownerDate=activeDay;activeDay=addDays(activeDay,-1);document.querySelector('#idea-add').click()}")
 check(ev(p,"dayIdeaNodes(ownerDate).at(-1).text==='TODAY DRAFT'&&dayIdeaNodes(activeDay).length===1"))
 check(p.locator('#idea-in').input_value()=='KEEP_YESTERDAY')
 return 'Two dates and hidden pages retain text/selection independently, save/cancel by ID, no forced focus on return'

def editor(p,c):
 setup(p)
 text='План 🧪 <script>\nhttps://example.com/'+('long/'*130)+'\nКінець'
 p.locator('#idea-in').fill(text)
 # IME Enter must not submit, Shift+Enter inserts a newline, Enter submits.
 ev(p,"()=>document.querySelector('#idea-in').dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',isComposing:true,bubbles:true}))")
 check(ev(p,'rootIdeas().length===1'))
 p.locator('#idea-in').press('End');p.locator('#idea-in').press('Shift+Enter')
 p.locator('#idea-in').press('Enter')
 check(ev(p,'rootIdeas().length===2&&rootIdeas()[1].text',None)==text)
 p.locator('#idea-list [data-edit]').last.click()
 f=p.locator('#idea-list textarea');check(f.input_value()==text)
 f.fill(text+'\nЗміна');f.press('Enter')
 check(ev(p,'rootIdeas()[1].text')==text+'\nЗміна')
 p.reload();p.wait_for_function('_writeReady')
 p.locator('#idea-list [data-edit]').last.click();check(p.locator('#idea-list textarea').input_value()==text+'\nЗміна')
 p.locator('#idea-list textarea').fill('cancel');p.locator('#idea-list .entry-inline-action:not(.save)').click()
 check(ev(p,'rootIdeas()[1].text')==text+'\nЗміна')
 p.locator('#idea-in').fill('SESSION ONLY');p.reload();p.wait_for_function('_writeReady');check(p.locator('#idea-in').input_value()=='')
 return '600+ characters, Unicode, URL and literal HTML, IME/Shift+Enter/Enter, multiline edit/reload and cancel; reload ends drafts'

def conflicts_after_paging(p,c):
 setup(p,4)
 p.locator('#idea-prev-page').click();p.locator('#idea-list [data-edit]').first.click()
 p.locator('#idea-list textarea').fill('my draft')
 p.locator('#idea-next-page').click()
 ev(p,"()=>editIdeaText(firstId,'saved in bank')")
 p.locator('#idea-prev-page').click();p.locator('#idea-list .save').click()
 check('my draft' in p.locator('#err-dlg').inner_text() and 'saved in bank' in p.locator('#err-dlg').inner_text())
 p.locator('#err-dlg .ob-x').click();check(p.locator('#idea-list textarea').input_value()=='my draft')
 p.locator('#idea-list .save').click();p.locator('#err-dlg .ob-next').click()
 check(ev(p,"findIdeaNode(firstId).node.text==='my draft'"))
 return 'Original conflict baseline survives hidden page, later bank edit still requires choice and keeps draft on dismissal'

def isolation_and_import(p,c):
 setup(p,2)
 p.locator('#idea-in').fill('SECRET_COMPOSER')
 p.locator('#idea-list [data-edit]').first.click();p.locator('#idea-list textarea').fill('SECRET_EDITOR')
 r=ev(p,"""async()=>{
 const raw=JSON.stringify(await buildFullExportObj()),period=JSON.stringify(await buildPeriodExportObj(TODAY,TODAY));
 return [raw.includes('SECRET'),period.includes('SECRET'),JSON.stringify(aiSources()).includes('SECRET'),countSessionEdits({[TODAY]:day()})];
 }""")
 check(r==[False,False,False,2],r)
 # A journal day replacement clears its composer, but the unchanged idea ID keeps its edit.
 ev(p,"async()=>{await safeImportJournal({days:{[TODAY]:{events:[]}}});renderToday()}")
 check(p.locator('#idea-in').input_value()=='' and p.locator('#idea-list textarea').input_value()=='SECRET_EDITOR')
 p.locator('#day-prev-btn').click();p.locator('#idea-in').fill('OTHER_DAY');p.locator('#day-next-btn').click()
 p.locator('#idea-list [data-edit]').last.click();p.locator('#idea-list textarea').last.fill('OTHER_ID_DRAFT')
 ev(p,"""async()=>{
 const node=JSON.parse(JSON.stringify(rootIdeas()[0]));node.text='IMPORTED';node.updatedAt=Date.now()+1000;
 window.inputIdeas={days:{},ideaTree:{roots:[node]},ideaStatus:{},ideaMeta:{}};
 window.importDone=null;safeImportJournal(inputIdeas,null,false,true).then(()=>importDone='ok').catch(()=>importDone='cancel');
 }""")
 check('1' in p.locator('#err-dlg').inner_text())
 p.locator('#err-dlg .ob-skip').click();p.wait_for_function("importDone==='cancel'")
 check(p.locator('#idea-list textarea').first.input_value()=='SECRET_EDITOR')
 ev(p,"async()=>{await safeImportJournal(inputIdeas);renderToday()}")
 check(p.locator('#idea-list textarea').count()==1 and p.locator('#idea-list textarea').input_value()=='OTHER_ID_DRAFT' and ev(p,"rootIdeas()[0].text==='IMPORTED'"))
 p.locator('#day-prev-btn').click();check(p.locator('#idea-in').input_value()=='OTHER_DAY')
 return 'Drafts excluded from archives/AI, warning counts by actual affected ID, day-only import retains unchanged edit, cancel preserves, other date survives'

def failures_and_race(p,c):
 setup(p)
 p.locator('#idea-list [data-edit]').click();p.locator('#idea-list textarea').fill('KEEP_EDIT')
 p.locator('#idea-in').fill('KEEP_NEW')
 ev(p,"""async()=>{
 const before=localStorage.getItem(SK),old=Storage.prototype.setItem;
 Storage.prototype.setItem=function(k,v){if(k===SK)throw new DOMException('full','QuotaExceededError');return old.call(this,k,v)};
 document.querySelector('#idea-list .save').click();
 Storage.prototype.setItem=old;window.diskUnchanged=before===localStorage.getItem(SK);
 }""")
 check(ev(p,'diskUnchanged'))
 p.locator('#err-dlg .ob-next').click();ev(p,'()=>renderToday()')
 check(p.locator('#idea-list textarea').input_value()=='KEEP_EDIT' and p.locator('#idea-in').input_value()=='KEEP_NEW')
 r=ev(p,"""async()=>{
 const before=localStorage.getItem(SK),old=Storage.prototype.setItem;
 Storage.prototype.setItem=function(k,v){if(k===SK)throw new DOMException('full','QuotaExceededError');return old.call(this,k,v)};
 let failed=false;try{await safeImportJournal({days:{[TODAY]:{events:[]}}})}catch{failed=true}finally{Storage.prototype.setItem=old}
 renderToday();return [failed,localStorage.getItem(SK)===before,document.querySelector('#idea-in').value,document.querySelector('#idea-list textarea').value];
 }""")
 check(r==[True,True,'KEEP_NEW','KEEP_EDIT'],r)
 # Repeated storage failures may use the existing notification throttle.
 if p.locator('#err-dlg .ob-next').count():p.locator('#err-dlg .ob-next').click()
 r=ev(p,"""async()=>{
 const old=_openPDB;let resume;_openPDB=()=>new Promise(r=>resume=r).then(()=>old());
 const before=localStorage.getItem(SK),pending=safeImportJournal({days:{[TODAY]:{events:[]}}});
 const field=document.querySelector('#idea-in');field.value='DURING_IMPORT';field.dispatchEvent(new Event('input'));
 resume();let failed=false;try{await pending}catch{failed=true}finally{_openPDB=old}
 return [failed,localStorage.getItem(SK)===before,field.value];
 }""")
 check(r==[True,True,'DURING_IMPORT'],r)
 p.locator('#idea-list .save').click();check(ev(p,"rootIdeas()[0].text==='KEEP_EDIT'"))
 return 'Quota leaves journal and drafts intact, rerender/retry works, typing during asynchronous import aborts replacement'

def voice_and_wipe(p,c):
 setup(p)
 p.locator('#idea-list [data-edit]').click();p.locator('#idea-list textarea').fill('EDIT')
 p.locator('#idea-in').fill('NEW')
 ev(p,"""async()=>{
 const zip=new JSZip();zip.file('manifest.json',JSON.stringify({entries:[{dayKey:TODAY,entryId:'voice',audioId:'x'}]}));zip.file('x.webm','WAV');
 setVoiceEnabled(true);await restoreVoiceEntriesFromZip(zip);renderToday();
 }""")
 check(p.locator('#idea-list textarea').input_value()=='EDIT' and p.locator('#idea-in').input_value()=='NEW')
 ev(p,"async()=>{window.backup=await wipeAllData({undoable:true});renderToday()}")
 check(ev(p,'ideaDrafts.size===0&&ideaPages.size===1&&expandedIdeas.size===0&&rootIdeas().length===0'))
 check(p.locator('#idea-in').input_value()=='')
 ev(p,'async()=>{await undoWipe(backup);renderToday()}')
 check(p.locator('#idea-list textarea').count()==0 and p.locator('#idea-in').input_value()=='')
 check(ev(p,"rootIdeas()[0].text==='Idea 0'"))
 return 'Voice-only restore preserves idea drafts; wipe and undo never resurrect unsaved text'

def text_and_geometry(p,c):
 setup(p)
 for value,long in [('a\nb\nc',False),('a\nb\nc\nd',True)]:
  ev(p,'v=>editIdeaText(firstId,v)',value)
  check(p.locator('[data-idea-body]').evaluate("e=>e.classList.contains('is-collapsed')")==long)
 for width in [320,375,390,430]:
  p.set_viewport_size({'width':width,'height':844})
  for dark in [False,True]:
   ev(p,"dark=>{expandedIdeas.clear();applyTheme(dark);editIdeaText(firstId,'m'.repeat(650));renderToday()}",dark)
   r=ev(p,"""()=>{
    const body=document.querySelector('[data-idea-body]'),text=body.querySelector('.etxt'),tools=body.querySelector('.event-row-tools');
    const range=document.createRange();range.selectNodeContents(text);const lines=[...range.getClientRects()].filter(r=>r.height>0);
    const t=tools.getBoundingClientRect(),b=body.getBoundingClientRect();
    return [lines[0].right<=t.left+1,lines[1].right<=t.left+1,lines[2].width>lines[0].width+25,
     body.classList.contains('is-collapsed'),document.body.scrollWidth<=innerWidth+1,getComputedStyle(text).maskImage.includes('linear-gradient')];
   }""")
   check(r==[True]*6,[width,dark,r])
   before=ev(p,'[JSON.stringify(S),localStorage.getItem(SK)]')
   p.locator('#idea-list .etxt').click();check(p.locator('#idea-list .event-disclosure').get_attribute('aria-expanded')=='true')
   ev(p,"""()=>{const r=document.createRange();r.selectNodeContents(document.querySelector('#idea-list .etxt'));getSelection().removeAllRanges();getSelection().addRange(r);document.querySelector('#idea-list .etxt').click()}""")
   check(p.locator('#idea-list .event-disclosure').get_attribute('aria-expanded')=='true')
   ev(p,'()=>getSelection().removeAllRanges()')
   p.locator('#idea-list .event-disclosure').focus();p.locator('#idea-list .event-disclosure').press('Enter')
   check(p.locator('#idea-list .event-disclosure').get_attribute('aria-expanded')=='false')
   check(ev(p,'[JSON.stringify(S),localStorage.getItem(SK)]')==before)
   p.locator('#idea-list [data-edit]').click();p.locator('#idea-list textarea').fill('line\n'*30)
   check(p.locator('#idea-list textarea').evaluate("e=>e.clientHeight<parseFloat(getComputedStyle(e).lineHeight)*5+15&&e.scrollHeight>e.clientHeight"))
   p.locator('#idea-list textarea').press('Escape')
 for lang in ['uk','en']:
  ev(p,'lang=>{S.settings.lang=lang;applyI18n();renderToday()}',lang)
  check(p.locator('#idea-list .event-disclosure').get_attribute('aria-label')==('Розгорнути ідею' if lang=='uk' else 'Expand idea'))
 ev(p,"()=>{S.settings.lang='uk';applyI18n();applyTheme(true);editIdeaText(firstId,'На вихідних хочу поїхати в гори. Спочатку обрати маршрут, перевірити погоду та домовитися з друзями.\\nВзяти термос, камеру й записник. Дорогою зупинитися біля озера та зробити кілька фото.');renderToday()}")
 p.locator('[data-block=ideas]').screenshot(path=str(OUT/'ideas782-collapsed.png'))
 p.locator('#idea-list .etxt').click();p.locator('[data-block=ideas]').screenshot(path=str(OUT/'ideas782-expanded.png'))
 return 'Three/four real lines, floated controls, fade, full-width third line, safe selection, keyboard, bounded editor, two languages/themes at four widths'

def consumers(p,c):
 setup(p,7)
 ev(p,"()=>{editIdeaText(rootIdeas()[0].id,'HIDDEN_PAGE_TOKEN\\n'+('🧪 '.repeat(350)));searchQuery='hidden_page_token';renderNotesList()}")
 r=ev(p,"""async()=>{
 const full=await buildFullExportObj(),period=await buildPeriodExportObj(TODAY,TODAY);
 return [full.ideaTree.roots.length,period.ideaTree.roots.length,full.ideaTree.roots[0].text,
  document.querySelectorAll('#notes-content .nday-compact').length,dayIdeasForDisplay(TODAY).length,readMemoryDay(S,TODAY).ideas.length];
 }""")
 check(r[0:2]==[7,7] and r[2].startswith('HIDDEN_PAGE_TOKEN\n') and r[3:]==[1,7,7],r)
 p.reload();p.wait_for_function('_writeReady');check(ev(p,"rootIdeas()[0].text.startsWith('HIDDEN_PAGE_TOKEN\\n')"))
 return 'All seven saved ideas and full multiline text remain available in full/period exports, search, day reader, memories and reload'

with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 for fn in [paging,navigation,editor,conflicts_after_paging,isolation_and_import,failures_and_race,voice_and_wipe,text_and_geometry,consumers]:
  run('ideas782_'+fn.__name__,['78.2 C'],fn)
 browser.close()
server.shutdown()
raise SystemExit(any(r['status']=='FAIL' or r.get('pageErrors') for r in results))
