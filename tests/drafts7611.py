"""Session drafts, date isolation and keyboard actions in Day Description."""
from pathlib import Path
src=Path(__file__).with_name('regression.py').read_text()
exec(src[:src.index('with sync_playwright() as pw:')],globals())

def drafts(p,c):
 p.wait_for_function('_writeReady')
 ev(p,"()=>{for(let i=0;i<6;i++)addSummaryEntry('Original '+i);renderSummary()}")
 p.locator('#summary-prev-btn').click()
 edit=p.locator('[data-se-edit]')
 field=p.locator('[data-se-ta]')
 edit.nth(0).evaluate('el=>el.click()')
 field.fill('First unsaved revision')
 field.evaluate('el=>el.setSelectionRange(2,7,"backward")')
 edit.nth(1).evaluate('el=>el.click()')
 field.fill('Second unsaved revision')
 p.locator('#summary-next-btn').click()
 p.locator('#summary-prev-btn').click()
 check(field.input_value()=='Second unsaved revision')
 p.locator('#day-prev-btn').click()
 check(field.count()==0)
 p.locator('#day-next-btn').click()
 check(field.input_value()=='Second unsaved revision')
 p.locator('[data-se-cancel]').click()
 p.locator('#summary-prev-btn').click()
 edit.nth(0).evaluate('el=>el.click()')
 check(field.input_value()=='First unsaved revision')
 check(field.evaluate('el=>[el.selectionStart,el.selectionEnd,el.selectionDirection]')==[2,7,'backward'])
 p.locator('[data-se-save]').click()
 p.reload()
 check(ev(p,"day().summaryEntries[0].text==='First unsaved revision'&&day().summaryEntries[1].text==='Original 1'"))
 return 'Two drafts, paging, date change, selection, cancel and save'

def comments(p,c):
 p.wait_for_function('_writeReady')
 ev(p,"()=>{const a=addSummaryEntry('A');addSummaryEntry('B');renderSummary();}")
 p.locator('[data-se-emo-trigger]').first.evaluate('el=>el.click()')
 p.locator('.se-emo-dropdown.open [data-emo-id="good"]').click()
 comment=p.locator('[data-se-emo-comment]')
 comment.fill('Pending note')
 p.locator('[data-se-digest]').last.evaluate('el=>el.click()')
 check(comment.input_value()=='Pending note')
 p.locator('#day-prev-btn').click()
 check(comment.count()==0)
 p.locator('#day-next-btn').click()
 check(comment.input_value()=='Pending note')
 p.locator('[data-se-emo-save]').click()
 check(ev(p,"getEntryEmotionNote(day(),day().summaryEntries[0].id,'good')==='Pending note'"))
 return 'Pending comment survives rerender and appears only on original date'

def keyboard(p,c):
 p.wait_for_function('_writeReady')
 ev(p,"()=>{addSummaryEntry('Short post');addVoiceSummaryEntry('voice-test',1);renderSummary();document.querySelector('#memory-launch').focus()}")
 toggle=p.get_by_role('button',name='Дії повідомлення').first
 for _ in range(35):
  p.keyboard.press('Tab')
  if toggle.evaluate('e=>document.activeElement===e'):break
 else:raise AssertionError('Actions skipped in Tab order')
 p.keyboard.press('Enter')
 check(toggle.get_attribute('aria-expanded')=='true','Enter did not open actions')
 p.keyboard.press('Tab')
 check(ev(p,"document.activeElement.hasAttribute('data-se-emo-trigger')"),ev(p,'document.activeElement.outerHTML.slice(0,200)'))
 p.keyboard.press('Escape')
 check(toggle.get_attribute('aria-expanded')=='false','Escape did not close actions')
 check(toggle.evaluate('e=>document.activeElement===e'))
 check(p.get_by_role('button',name='Дії повідомлення').count()==2)
 return 'Short text and voice actions are named, keyboard disclosure and Escape restore focus'

def rollback_and_import(p,c):
 p.wait_for_function('_writeReady')
 ev(p,"()=>{const post=addSummaryEntry('Original');addEntryEmotion(post.id,'good','');renderSummary();window.id=post.id;pendingEmoSelectEntryId=id;pendingEmoSelectEmotionId='good';renderSummaryEntries()}")
 field=p.locator('[data-se-emo-comment]')
 field.fill('Unsaved comment')
 ev(p,"()=>{window.setOriginal=Storage.prototype.setItem;Storage.prototype.setItem=function(k,v){if(k===SK)throw new DOMException('quota','QuotaExceededError');return setOriginal.call(this,k,v)}}")
 p.locator('[data-se-emo-save]').click()
 check(field.input_value()=='Unsaved comment')
 check(ev(p,"getEntryEmotionNote(day(),id,'good')===''"))
 ev(p,"()=>{Storage.prototype.setItem=setOriginal}")
 p.locator('#err-dlg .ob-next').click()
 p.locator('[data-se-emo-save]').click()
 check(ev(p,"getEntryEmotionNote(day(),id,'good')==='Unsaved comment'"))
 p.locator('[data-se-edit]').evaluate('el=>el.click()')
 p.locator('[data-se-ta]').fill('Stale edit')
 ev(p,"async()=>{const d=JSON.parse(JSON.stringify(day()));d.summaryEntries[0].text='Imported';await safeImportJournal({days:{[activeDay]:d}});renderToday()}")
 check(p.locator('[data-se-ta]').count()==0)
 p.locator('[data-se-edit]').evaluate('el=>el.click()')
 check(p.locator('[data-se-ta]').input_value()=='Imported')
 return 'Failure leaves comment draft, retry commits, successful import clears stale editor'


with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox'])
 for name,fn in [('drafts',drafts),('comments',comments),('keyboard',keyboard),('rollback_and_import',rollback_and_import)]:run(name,['I'],fn)
 browser.close()
raise SystemExit(any(r['status']=='FAIL' or r.get('pageErrors') for r in results))
