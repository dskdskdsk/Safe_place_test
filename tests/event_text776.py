"""Three-line fade and text flow underneath the compact event tools."""
from pathlib import Path
src=Path(__file__).with_name('regression.py').read_text()
exec(src[:src.index('with sync_playwright() as pw:')],globals())

def setup(p,text='one\ntwo\nthree\nfour'):
 p.wait_for_function('_writeReady')
 ev(p,"text=>{addDayEvent(text);day().events[0].time='03:28';markNow();renderToday();window.currentEventId=day().events[0].id}",text)

def thresholds(p,c):
 setup(p)
 for count in [1,2,3,4,10]:
  ev(p,"n=>{updateDayEvent(currentEventId,Array.from({length:n},(_,i)=>'Line '+i).join('\\n'));renderToday()}",count)
  r=ev(p,"""()=>{
   const body=document.querySelector('[data-event-body]'),text=body.querySelector('.etxt'),btn=document.querySelector('.event-disclosure');
   return [body.classList.contains('is-collapsed'),btn.hidden,body.getBoundingClientRect().height,
    parseFloat(getComputedStyle(text).lineHeight),getComputedStyle(text).maskImage];
  }""")
  check(r[0]==(count>3) and r[1]==(count<=3),r)
  if count>3:check(abs(r[2]-r[3]*3)<2 and 'gradient' in r[4],r)
  elif count==1:check(r[2]<r[3]*2,'short row grew to two lines')
 p.locator('#event-list .etxt').click()
 check(p.locator('.event-disclosure').get_attribute('aria-expanded')=='true')
 check(p.locator('[data-event-body]').evaluate("e=>!e.classList.contains('is-collapsed')"))
 p.locator('#event-list .etxt').click()
 check(p.locator('.event-disclosure').get_attribute('aria-expanded')=='false')
 return 'One to three lines stay fully visible, longer text clips to three lines with fade, tapping expands/collapses, short rows remain compact'

def flow(p,c):
 setup(p,'m'*400)
 for width in [320,375,390,430]:
  p.set_viewport_size({'width':width,'height':844})
  for dark in [False,True]:
   ev(p,"dark=>{expandedEvents.clear();applyTheme(dark);renderToday()}",dark)
   r=ev(p,"""()=>{
    const body=document.querySelector('[data-event-body]'),text=body.querySelector('.etxt'),tools=body.querySelector('.event-row-tools');
    const range=document.createRange();range.selectNodeContents(text);
    const lines=[...range.getClientRects()].filter(r=>r.height>0);
    const t=tools.getBoundingClientRect(),b=body.getBoundingClientRect(),line=parseFloat(getComputedStyle(text).lineHeight);
    return [lines[0].right<=t.left+1,lines[1].right<=t.left+1,lines[2].width>lines[0].width+35,
      lines[2].right<=b.right+1,Math.abs(t.height-line*2)<2,getComputedStyle(tools).maskImage,
      [...tools.querySelectorAll('button')].every(e=>e.getBoundingClientRect().bottom<=b.bottom+1),document.body.scrollWidth<=innerWidth+1];
   }""")
   check(r==[True,True,True,True,True,'none',True,True],[width,dark,r])
 return 'At all four widths the first two lines avoid controls and third line uses full width, controls remain visible and unfaded in both themes'

def interactions(p,c):
 setup(p,'Long event '+('word '*90))
 before=ev(p,"[JSON.stringify(S),localStorage.getItem(SK)]")
 p.locator('#event-list [data-edit]').click()
 check(p.locator('#event-list textarea').input_value().startswith('Long event '))
 p.locator('#event-list textarea').press('Escape')
 check(p.locator('[data-event-body]').evaluate("e=>e.classList.contains('is-collapsed')"))
 p.locator('#event-list .edel').click()
 check(p.locator('#event-list .edel').evaluate("e=>e.dataset.confirmArm==='1'"))
 p.wait_for_timeout(2650)
 p.locator('.event-disclosure').focus();p.locator('.event-disclosure').press('Enter')
 check(p.locator('.event-disclosure').get_attribute('aria-expanded')=='true')
 ev(p,"""()=>{
  const text=document.querySelector('#event-list .etxt'),range=document.createRange();
  range.selectNodeContents(text);const selection=getSelection();selection.removeAllRanges();selection.addRange(range);
  text.click();
 }""")
 check(p.locator('.event-disclosure').get_attribute('aria-expanded')=='true','selection collapsed event')
 ev(p,"()=>getSelection().removeAllRanges()")
 b=p.locator('#event-list .edel');b.click()
 check(p.locator('.event-disclosure').get_attribute('aria-expanded')=='true','arming delete toggled text')
 p.locator('#event-list [data-edit]').click()
 check(p.locator('#event-list textarea').input_value().startswith('Long event '))
 p.locator('#event-list textarea').press('Escape')
 check(ev(p,"[JSON.stringify(S),localStorage.getItem(SK)]")==before,'view-only operation wrote journal')
 return 'Keyboard disclosure and text selection work, edit/delete controls do not toggle text, expand/cancel never write journal'

def state(p,c):
 setup(p,'Long first '+('word '*70))
 ev(p,"()=>{for(let i=0;i<3;i++)addDayEvent('Long '+i+' '+('word '.repeat(60)));renderToday()}")
 p.locator('#event-list .etxt').click()
 check(p.locator('.event-disclosure').get_attribute('aria-expanded')=='true')
 p.locator('#event-prev-page').click()
 check(p.locator('#event-list [data-event-body]').count()==3)
 p.locator('#event-next-page').click()
 check(p.locator('.event-disclosure').get_attribute('aria-expanded')=='true')
 p.locator('#event-prev-page').click()
 p.locator('#event-list .etxt').nth(0).click();p.locator('#event-list .etxt').nth(1).click()
 check(p.locator('.event-disclosure').nth(0).get_attribute('aria-expanded')=='false')
 check(p.locator('.event-disclosure').nth(1).get_attribute('aria-expanded')=='true')
 ev(p,"async()=>{const events=JSON.parse(JSON.stringify(day().events));await safeImportJournal({days:{[TODAY]:{events}}})}")
 check(ev(p,"expandedEvents.size===0"))
 check(p.locator('.event-disclosure').get_attribute('aria-expanded')=='false')
 return 'Expansion survives paging, one event expanded per date, replacement resets expansion without changing stored data'

def responsive(p,c):
 setup(p,'m'*50)
 p.set_viewport_size({'width':430,'height':844});p.wait_for_timeout(70)
 large=p.locator('[data-event-body]').evaluate("e=>e.classList.contains('is-collapsed')")
 p.set_viewport_size({'width':320,'height':844});p.wait_for_timeout(70)
 small=p.locator('[data-event-body]').evaluate("e=>e.classList.contains('is-collapsed')")
 check(small and not large,[large,small])
 for lang in ['uk','en']:
  ev(p,"lang=>{S.settings.lang=lang;applyI18n();renderToday()}",lang)
  check(p.locator('.event-disclosure').get_attribute('aria-label')==('Розгорнути подію' if lang=='uk' else 'Expand event'))
 return 'Resize remeasures true wrapped lines and updates clipping, keyboard labels localized in UK/EN'

def screenshots(p,c):
 text='Редагування. Додай дві однакові події та зміни лише одну. Перевір збереження через ✓ і скасування через ×.\nЧернетки. Почни правку, перейди на іншу сторінку подій і повернися.'
 setup(p,text)
 for width in [375,430]:
  p.set_viewport_size({'width':width,'height':844})
  for dark in [False,True]:
   ev(p,"dark=>{expandedEvents.clear();applyTheme(dark);renderToday()}",dark)
   p.locator('[data-block="events"]').screenshot(path=str(OUT/f'event-fade-{width}-{dark}.png'))
   if p.locator('[data-event-body]').evaluate("e=>e.classList.contains('is-collapsed')"):
    p.locator('#event-list .etxt').click()
   p.locator('[data-block="events"]').screenshot(path=str(OUT/f'event-wrap-{width}-{dark}.png'))
 return 'Synthetic collapsed/expanded reference images at 375/430 px in both themes'

class WebKitProfiles:
 def __init__(self,pw):self.pw=pw;self.contexts=[]
 def new_context(self,**kwargs):
  ctx=self.pw.webkit.launch_persistent_context('',executable_path=self.pw.webkit.executable_path,headless=not bool(os.environ.get('SUMMARY_UI_HEADED')),**kwargs)
  self.contexts.append(ctx);return ctx
 def close(self):
  for ctx in self.contexts:ctx.close()


with sync_playwright() as pw:
 browser=WebKitProfiles(pw) if os.environ.get('EVENT_WEBKIT') else pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 for name,fn in [('event_three_lines',thresholds),('event_float_flow',flow),('event_text_controls',interactions),('event_expand_state',state),('event_text_resize',responsive),('event_text_images',screenshots)]:
  run(name,['77.6'],fn)
 browser.close()
server.shutdown()
raise SystemExit(any(r['status']=='FAIL' or r.get('pageErrors') for r in results))
