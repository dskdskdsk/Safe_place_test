"""Timestamp alignment and dismissal of the read-only emotion comment."""
from pathlib import Path
src=Path(__file__).with_name('regression.py').read_text()
exec(src[:src.index('with sync_playwright() as pw:')],globals())

def polish(p,c):
 p.wait_for_function('_writeReady')
 ev(p,"()=>{const post=addSummaryEntry('Test post');addEntryEmotion(post.id,'good','Test note');renderSummary();}")
 p.mouse.move(0,0)
 card=p.locator('#summary-entries .summary-entry')
 for width in [320,390,430]:
  p.set_viewport_size({'width':width,'height':844})
  check(card.evaluate("""e=>{
    const time=e.querySelector('.summary-entry-time').getBoundingClientRect();
    const head=e.querySelector('.summary-entry-head').getBoundingClientRect();
    return Math.abs(time.right-head.right)<1;
  }"""),'Hidden actions reserve width')
  card.locator('[data-se-actions]').evaluate('e=>e.click()')
  check(card.evaluate("""e=>{
    const time=e.querySelector('.summary-entry-time').getBoundingClientRect();
    const actions=e.querySelector('.summary-entry-actions').getBoundingClientRect();
    return actions.width>0 && time.right<=actions.left && Math.abs(time.y+time.height/2-actions.y-actions.height/2)<1;
  }"""),'Time is misaligned beside visible actions')
  card.locator('[data-se-actions]').evaluate('e=>e.click()')
 chip=card.locator('[data-se-emo-tag]')
 chip.evaluate('e=>e.click()')
 tip=card.locator('.se-emo-tag-note-popover')
 check(tip.inner_text()=='Test note')
 tip.evaluate("e=>e.dispatchEvent(new Event('scroll'))")
 check(tip.count()==1,'Internal scroll should keep comment')
 p.locator('#page-today').evaluate("e=>{e.scrollTop=e.scrollTop>0?0:48}")
 tip.wait_for(state='detached')
 check(tip.count()==0 and ev(p,'viewingCommentEntryId===null'),'Page scroll should close comment')
 chip.evaluate('e=>e.click()')
 check(tip.inner_text()=='Test note')
 return 'Time aligns flush right and beside visible controls at 320/390/430 px; page scroll closes comment; reopening works'

with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox'])
 run('summary_polish',['76.11.1'],polish)
 browser.close()
raise SystemExit(any(r['status']=='FAIL' or r.get('pageErrors') for r in results))
