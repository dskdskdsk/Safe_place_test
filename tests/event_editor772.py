"""Event text/time editing, responsive layout, draft safety and armed deletion."""
from pathlib import Path
src=Path(__file__).with_name('regression.py').read_text()
exec(src[:src.index('with sync_playwright() as pw:')],globals())

def setup(p):
 p.wait_for_function('_writeReady')
 ev(p,"()=>{addDayEvent('First');renderToday();window.eventId=day().events[0].id}")

def text(p,c):
 setup(p)
 long='First line\n'+'Long '+('word '*190)+'\nLast line'
 ev(p,"text=>{day().events[0].text=text;markNow();renderToday()}",long)
 check(p.locator('#event-list .etxt').inner_text()==long)
 p.locator('#event-list [data-edit]').click()
 f=p.locator('#event-list textarea')
 check(f.input_value()==long and f.get_attribute('maxlength') is None)
 check(f.evaluate('e=>e.scrollHeight>e.clientHeight'))
 p.locator('#event-list .save').click()
 check(ev(p,"day().events[0].text")==long)
 p.locator('#event-list [data-edit]').click()
 f.fill('Line one');f.press('End');f.press('Shift+Enter');f.type('Line two')
 check(f.input_value()=='Line one\nLine two')
 f.press('Enter')
 check(ev(p,"day().events[0].text")=='Line one\nLine two')
 p.reload();p.wait_for_function('_writeReady')
 check(ev(p,"day().events[0].text")=='Line one\nLine two')
 return 'Long posts beyond 500 characters and line breaks survive unchanged save, Shift+Enter newline and Enter save'

def time(p,c):
 setup(p)
 for value in ['00:00','23:59']:
  p.locator('#event-list [data-edit]').click()
  p.locator('.event-time-input').fill(value)
  p.locator('#event-list .save').click()
  check(ev(p,"day().events[0].time")==value)
 p.locator('#event-list [data-edit]').click()
 p.locator('.event-time-clear').click()
 check(p.locator('.event-time-input').input_value()=='')
 p.locator('#event-list .save').click()
 check(ev(p,"!Object.hasOwn(day().events[0],'time')"))
 p.reload();p.wait_for_function('_writeReady')
 p.locator('#event-list [data-edit]').click()
 p.locator('.event-time-input').fill('09:15')
 p.locator('#event-list textarea').press('Escape')
 check(ev(p,"!Object.hasOwn(day().events[0],'time')"))
 check(ev(p,"!updateDayEvent(day().events[0].id,'bad',activeDay,'24:00')"))
 return 'Midnight, 23:59, no time, reload, cancellation and invalid API time behave correctly'

def time_drafts(p,c):
 setup(p)
 p.locator('#event-list [data-edit]').click()
 p.locator('.event-time-input').fill('07:05')
 p.locator('.event-time-input').focus()
 ev(p,"()=>renderToday()")
 check(p.locator('.event-time-input').input_value()=='07:05')
 check(p.locator('.event-time-input').evaluate('e=>document.activeElement===e'))
 check(ev(p,"countSessionEdits({[TODAY]:day()})===1"))
 p.locator('#day-prev-btn').click();p.locator('#day-next-btn').click()
 check(p.locator('.event-time-input').input_value()=='07:05')
 p.locator('#event-in').fill('Another');p.locator('#event-add').click()
 check(p.locator('.event-time-input').input_value()=='07:05')
 r=ev(p,"""async()=>{
 const original=_openPDB;let resume;
 _openPDB=()=>new Promise(r=>resume=r).then(()=>original());
 const disk=localStorage.getItem(SK);
 const pending=safeImportJournal({days:{[TODAY]:{events:[]}}});
 await Promise.resolve();
 const time=document.querySelector('.event-time-input');time.value='08:06';time.dispatchEvent(new Event('input'));
 resume();let failed=false;try{await pending}catch{failed=true}finally{_openPDB=original}
 return [failed,localStorage.getItem(SK)===disk,time.value];
 }""")
 check(r==[True,True,'08:06'],r)
 return 'Time-only drafts survive rerender/navigation/add, keep focus, count toward warning and abort concurrent replacement'

def quota(p,c):
 setup(p)
 original=ev(p,"day().events[0].time")
 p.locator('#event-list [data-edit]').click();p.locator('#event-list textarea').fill('Edited')
 p.locator('.event-time-input').fill('05:30')
 ev(p,"()=>{window.setOriginal=Storage.prototype.setItem;Storage.prototype.setItem=function(k,v){if(k===SK)throw new DOMException('full','QuotaExceededError');return setOriginal.call(this,k,v)}}")
 p.locator('#event-list .save').click()
 ev(p,"()=>Storage.prototype.setItem=setOriginal")
 check(ev(p,"day().events[0].text==='First'") and ev(p,"day().events[0].time")==original)
 p.locator('#err-dlg .ob-next').click();ev(p,"()=>renderToday()")
 check(p.locator('#event-list textarea').input_value()=='Edited' and p.locator('.event-time-input').input_value()=='05:30')
 p.locator('#event-list .save').click()
 check(ev(p,"day().events[0].text==='Edited'&&day().events[0].time==='05:30'"))
 return 'Failed save rolls back text and time atomically while retaining both drafts'

def deletion(p,c):
 setup(p)
 b=p.locator('#event-list .edel')
 b.click();check(ev(p,"day().events.length===1"))
 check(b.inner_text()=='✕' and b.evaluate("e=>e.classList.contains('event-delete-armed')"))
 p.wait_for_timeout(2650)
 check(b.evaluate("e=>e.dataset.confirmArm==='0'&&!e.classList.contains('event-delete-armed')"))
 b.click();check(ev(p,"day().events.length===1"))
 b.click();check(ev(p,"day().events.length===0"))
 ev(p,"()=>{addDayEvent('Keep on failed delete');renderToday();window.setOriginal=Storage.prototype.setItem;Storage.prototype.setItem=function(k,v){if(k===SK)throw new DOMException('full','QuotaExceededError');return setOriginal.call(this,k,v)}}")
 b=p.locator('#event-list .edel');b.click();b.click()
 ev(p,"()=>Storage.prototype.setItem=setOriginal")
 check(ev(p,"day().events.length===1"))
 p.locator('#err-dlg .ob-next').click()
 b=p.locator('#event-list .edel');b.click();check(ev(p,"day().events.length===1"));b.click()
 check(ev(p,"day().events.length===0"))
 return 'First tap only arms, timeout resets, second tap deletes; failed deletion requires confirmation again'

def layout(p,c):
 setup(p)
 for width in [320,375,390,430]:
  p.set_viewport_size({'width':width,'height':844})
  for lang in ['uk','en']:
   for dark in [False,True]:
    ev(p,"([lang,dark])=>{S.settings.lang=lang;applyTheme(dark);applyI18n();day().events[0].text='https://example.test/'+('a'.repeat(250));renderToday()}",[lang,dark])
    check(ev(p,"document.body.scrollWidth<=innerWidth+1"),[width,lang,dark])
    for selector in ['#event-list .edel','#event-list .entry-edit-btn']:
     check(p.locator(selector).evaluate("e=>{const r=e.getBoundingClientRect();return r.width>=44&&r.height>=44&&r.right<=innerWidth}"),selector)
    p.locator('#event-list [data-edit]').click()
    check(ev(p,"document.body.scrollWidth<=innerWidth+1"))
    f=p.locator('#event-list textarea');f.fill('Short')
    short=f.evaluate('e=>e.getBoundingClientRect().height')
    f.fill('\n'.join(['line']*4));four=f.evaluate('e=>e.getBoundingClientRect().height')
    f.fill('\n'.join(['line']*15));fifteen=f.evaluate('e=>e.getBoundingClientRect().height')
    check(44<=short<=50 and four>short and abs(fifteen-four)<2,[width,short,four,fifteen])
    check(p.locator('.event-time-clear').inner_text()==('Без часу' if lang=='uk' else 'No time'))
    if width in [375,430] and lang=='uk':
     f.fill('Зустріч із друзями\nОбговорили подорож')
     p.locator('.event-time-input').fill('09:30')
     p.locator('[data-block="events"]').screenshot(path=str(OUT/f'event-editor-{width}-{dark}.png'))
    f.press('Escape')
 return 'UK/EN and both themes at 320/375/390/430 px, long URLs wrap, 44px targets, compact text grows to four rows then scrolls'

with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 for name,fn in [('event_multiline',text),('event_time',time),('event_time_drafts',time_drafts),('event_time_quota',quota),('event_armed_delete',deletion),('event_editor_layout',layout)]:
  run(name,['77.2 C'],fn)
 browser.close()
server.shutdown()
raise SystemExit(any(r['status']=='FAIL' or r.get('pageErrors') for r in results))
