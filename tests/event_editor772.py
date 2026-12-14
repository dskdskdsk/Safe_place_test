"""Current compact editor contract, superseding the historical 77.2 time UI."""
from pathlib import Path
src=Path(__file__).with_name('regression.py').read_text()
exec(src[:src.index('with sync_playwright() as pw:')],globals())

def setup(p):
 p.wait_for_function('_writeReady')
 ev(p,"()=>{addDayEvent('First');renderToday()}")

def text(p,c):
 setup(p)
 long='First line\n'+('word '*190)+'\nLast line'
 ev(p,"text=>{day().events[0].text=text;day().events[0].time='03:20';day().events[0].extra={keep:true};markNow();renderToday()}",long)
 original=ev(p,"day().events[0].id")
 p.locator('#event-list [data-edit]').click()
 f=p.locator('#event-list textarea')
 check(f.input_value()==long and f.get_attribute('maxlength') is None)
 check(p.locator('#event-list input[type=time],#event-list .event-time-row').count()==0)
 p.locator('#event-list .save').click()
 check(ev(p,"day().events[0].text")==long)
 check(ev(p,"day().events[0].time==='03:20'&&day().events[0].extra.keep"))
 p.locator('#event-list [data-edit]').click()
 f.fill('Line one');f.press('End');f.press('Shift+Enter');f.type('Line two');f.press('Enter')
 check(ev(p,"day().events[0].text")=='Line one\nLine two')
 p.reload();p.wait_for_function('_writeReady')
 check(ev(p,"day().events[0].time==='03:20'") and ev(p,"day().events[0].id")==original)
 return 'Text-only editor preserves long text, line breaks, existing time, ID and metadata after reload'

def quota(p,c):
 setup(p)
 p.locator('#event-list [data-edit]').click();p.locator('#event-list textarea').fill('Edited')
 ev(p,"()=>{window.setOriginal=Storage.prototype.setItem;Storage.prototype.setItem=function(k,v){if(k===SK)throw new DOMException('full','QuotaExceededError');return setOriginal.call(this,k,v)}}")
 p.locator('#event-list .save').click()
 ev(p,"()=>Storage.prototype.setItem=setOriginal")
 check(ev(p,"day().events[0].text==='First'"))
 p.locator('#err-dlg .ob-next').click();ev(p,"()=>renderToday()")
 check(p.locator('#event-list textarea').input_value()=='Edited')
 p.locator('#event-list .save').click()
 check(ev(p,"day().events[0].text==='Edited'"))
 return 'Failed save preserves compact text draft, retry persists successfully'

def deletion(p,c):
 setup(p)
 b=p.locator('#event-list .edel');b.click()
 check(ev(p,"day().events.length===1"))
 p.wait_for_timeout(2650)
 check(b.evaluate("e=>e.dataset.confirmArm==='0'"))
 b.click();check(ev(p,"day().events.length===1"))
 b.click();check(ev(p,"day().events.length===0"))
 return 'Small delete icon retains two-tap protection and timeout'

def layout(p,c):
 setup(p)
 for width in [320,375,390,430]:
  p.set_viewport_size({'width':width,'height':844})
  for lang in ['uk','en']:
   for dark in [False,True]:
    ev(p,"([lang,dark])=>{S.settings.lang=lang;applyTheme(dark);applyI18n();day().events[0].text='https://example.test/'+('a'.repeat(250));renderToday()}",[lang,dark])
    check(ev(p,"document.body.scrollWidth<=innerWidth+1"))
    p.locator('#event-list [data-edit]').click()
    check(p.locator('#event-list input[type=time],.event-time-clear').count()==0)
    f=p.locator('#event-list textarea');f.fill('#тест')
    short=f.evaluate('e=>e.getBoundingClientRect().height')
    check(25<=short<=40,short)
    check(p.locator('#event-list .save').evaluate('e=>e.offsetWidth<=32&&e.offsetHeight<=32'))
    check(p.locator('#event-list .entry-inline-action:not(.save)').evaluate('e=>e.offsetWidth<=32&&e.offsetHeight<=32'))
    if width in [375,430] and lang=='uk':
     p.locator('[data-block="events"]').screenshot(path=str(OUT/f'event-simple-{width}-{dark}.png'))
    f.fill('\n'.join(['line']*4));four=f.evaluate('e=>e.getBoundingClientRect().height')
    f.fill('\n'.join(['line']*15));fifteen=f.evaluate('e=>e.getBoundingClientRect().height')
    check(four>short and abs(fifteen-four)<2)
    f.press('Escape')
 return 'Compact one-row text editor and 30px buttons, no time UI, UK/EN x themes x four widths, long text still grows safely'

with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 for name,fn in [('compact_event_text',text),('compact_event_quota',quota),('compact_event_delete',deletion),('compact_event_layout',layout)]:
  run(name,['77.5'],fn)
 browser.close()
server.shutdown()
raise SystemExit(any(r['status']=='FAIL' or r.get('pageErrors') for r in results))
