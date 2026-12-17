from pathlib import Path
src=Path(__file__).with_name('ideas783.py').read_text()
exec(src[:src.index('\nwith sync_playwright() as pw:')],globals())
def upload(q,b):
 q.locator('#import-file').set_input_files({'name':'test.zip','mimeType':'application/zip','buffer':bytes(b)})
 q.wait_for_function("!document.querySelector('#import-file').disabled||!!document.querySelector('#err-dlg')",timeout=12000)
 if q.locator('#err-dlg').count():
  check(q.locator('#err-dlg').get_attribute('data-kind')=='warning',q.locator('#err-dlg').inner_text())
  q.locator('#err-dlg .ob-next').click()
 q.wait_for_function("!document.querySelector('#import-file').disabled",timeout=12000)
 q.reload();ready(q)
 check(ev(q,'!_storageBlocked && !_writeBlocked'))
def pack(q,period=False):
 return ev(q,"""async period=>{
 const obj=period?await buildPeriodExportObj('2025-02-02','2025-02-02'):await buildFullExportObj();
 const {zipBlob}=await buildCombinedZip(obj,'journal.json');return Array.from(new Uint8Array(await zipBlob.arrayBuffer()));
 }""",period)
def clean():
 t=browser.new_context(viewport={'width':375,'height':812})
 t.route('**/*',lambda r:r.continue_() if r.request.url.startswith(URL) else r.abort())
 q=t.new_page();q.on('pageerror',lambda e: errors.append(str(e)));q.goto(URL);ready(q)
 return t,q
def normalized(q):
 return ev(q,"""async()=>{const {ideaTree,ideaStatus,ideaMeta,ideaDeletions}=await buildFullExportObj();return {ideaTree,ideaStatus,ideaMeta,ideaDeletions}}""")
def fullcycle(p,c):
 ready(p)
 text='Подорож 🚆\nДва квитки'
 for i in range(4):p.locator('#idea-in').fill(text);p.locator('#idea-add').click()
 check(p.locator('#idea-page-controls span').inner_text()=='2 / 2')
 p.locator('[data-page=dash]').click();p.locator('#stat-ideas').click()
 p.wait_for_selector('#ibank-inner [data-open]')
 ids=ev(p,'bankIds()');check(len(ids)==4)
 parent=ids[0]
 for childtext in ['Запланувати','Квиток']:
  p.locator('[data-addchild="'+parent+'"]').click()
  p.locator('#idea-addchild-input-'+parent).fill(childtext);p.locator('#idea-addchild-input-'+parent).press('Enter')
  parent=ev(p,"id=>findIdeaNode(id).node.children[0].id",parent)
 p.locator('[data-open="'+parent+'"]').click()
 p.locator('#idea-new-tag-input').fill('Літо');p.locator('#idea-add-tag-btn').click()
 for _ in range(2):
  p.locator('#idea-new-subtask-input').fill('Купити');p.locator('#idea-add-subtask-btn').click()
 p.locator('[data-step-toggle]').last.click()
 p.locator('[data-step-edit]').last.click();p.locator('[data-detail-field]').fill('Купити\nквиток');p.locator('[data-detail-save]').click()
 p.locator('#idea-detail-close').click()
 p.locator('[data-open="'+ids[0]+'"]').click()
 p.locator('[data-choice-tag]').click();p.locator('[data-tag-edit]').dblclick()
 p.locator('[data-detail-field]').fill('Літо 2027');p.locator('[data-detail-save]').click()
 p.locator('#idea-detail-text-view').click();p.locator('#idea-edit-textarea').fill(text+'!');p.locator('#idea-edit-save-btn').click()
 p.locator('#idea-detail-close').click()
 p.locator('[data-action=toggle][data-id="'+parent+'"]').click()
 p.locator('[data-page=today]').click()
 check(p.locator('#idea-list .etxt').inner_text()==text+'!')
 p.reload();ready(p)
 check(ev(p,"""id=>{const m=getIdeaMeta(id);return m.tags[0]==='Літо 2027'&&m.subtasks.length===2&&!m.subtasks[0].done&&m.subtasks[1].done&&m.subtasks[1].text==='Купити\\nквиток'&&ideaStatus(id)==='done'}""",parent))
 original=normalized(p);file=pack(p)
 t,q=clean()
 try:
  for i in range(2):
   upload(q,file);check(normalized(q)==original,'full exact metadata mismatch')
  second=pack(q)
 finally:t.close()
 t,q=clean()
 try:
  upload(q,second);check(normalized(q)==original,'second profile mismatch')
  q.locator('#idea-in').fill('новий запис');q.locator('#idea-add').click();q.reload();ready(q)
  check(ev(q,'rootIdeas().length===5 && indexIdeas(rootIdeas()).size===7'))
 finally:t.close()
 check(not errors,errors)
 return 'UI Today > 4 duplicate roots, 3 levels, shared rename, duplicate steps > reload > full ZIP twice > reexport > clean second profile > UI add after reload. Exact tree/status/meta/deletion equality'
def order(p,c):
 ready(p)
 ev(p,"""async()=>{
 const first='2025-02-01',middle='2025-02-02',last='2025-02-03';
 const roots=[node('a',[],first),node('p',[node('l',[],first),node('c',[],middle),node('r',[],last)],middle),node('z',[],last)];
 await seed(roots);
 }""")
 full,part=pack(p),pack(p,True)
 t,q=clean()
 try:
  for file in [part,full,full]:
   upload(q,file)
   print('order after ZIP + reload',ev(q,"[...indexIdeas(rootIdeas()).keys()]"))
  check(ev(q,"indexIdeas(rootIdeas()).size===6&&['l','c','r'].every(id=>findIdeaNode(id).parentId==='p')"))
 finally:t.close()
 check(not errors,errors)
 return 'Node identity, links and repeated import, order logged separately'
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 errors=[]
 for fn in [fullcycle,order]:run('extra_'+fn.__name__,['Additional'],fn)
 browser.close()
server.shutdown()
