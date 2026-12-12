"""Long post edit button must reveal and focus its editor after the card shrinks."""
from pathlib import Path
src=Path(__file__).with_name('regression.py').read_text();exec(src[:src.index('with sync_playwright() as pw:')],globals())
def focus_editor(p,c):
 p.wait_for_function('_writeReady')
 p.set_viewport_size({'width':430,'height':844})
 for width in [320,390,430]:
  p.set_viewport_size({'width':width,'height':844})
  text='\n'.join('Довгий рядок '+str(i)+' з текстом для редагування' for i in range(90))
  ev(p,"text=>{S.days={};renderToday();document.querySelector('#day-summary').value=text;submitSummaryEntry();}",text)
  p.locator('[data-se-text]').click()
  edit=p.locator('[data-se-edit]');edit.scroll_into_view_if_needed();edit.evaluate("e=>e.closest('.summary-entry').classList.add('actions-open')");edit.click()
  editor=p.locator('.summary-entry-edit');p.wait_for_timeout(300)
  check(editor.evaluate('e=>document.activeElement===e'),'editor did not receive focus')
  check(editor.input_value()==text,'post changed on opening editor')
  for height in [844,460]:
   p.set_viewport_size({'width':width,'height':height});p.wait_for_timeout(300)
   check(editor.evaluate("e=>{const r=e.getBoundingClientRect(),t=document.querySelector('.topbar').getBoundingClientRect(),b=document.querySelector('.bnav').getBoundingClientRect();return r.top>=t.bottom-1&&r.top<Math.min(innerHeight,b.top)-30}"),'editor top hidden behind chrome')
  editor.fill('EDITED');p.locator('[data-se-save]').click();p.reload();p.wait_for_function('_writeReady');check(ev(p,"day().summary==='EDITED'"))
 return '320/390/430 px, expanded 90-line post, bottom pencil, focused visible editor, reduced viewport, save and reload'
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox']);run('editor_reveal',['76.9.1'],focus_editor);browser.close()
raise SystemExit(any(r['status']=='FAIL' or r.get('pageErrors') for r in results))
