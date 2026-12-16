"""Focused label gestures and local removal protection. Synthetic journals only."""
from pathlib import Path
source=Path(__file__).with_name('ideas783.py').read_text()
exec(source[:source.index('\nwith sync_playwright() as pw:')],globals())

def setup(p):
 ready(p)
 ev(p,"""async()=>{
 await seed([node('a',[node('child')]),node('b')]);openIdeaDetail('a');
 }""")
 p.wait_for_timeout(350)
 p.locator('#idea-new-tag-input').fill('Shared');p.locator('#idea-add-tag-btn').click()
 for owner in ['child','b']:
  ev(p,"id=>{closeIdeaDetail();openIdeaDetail(id)}",owner)
  p.locator('[data-choice-tag=Shared]').tap()
 ev(p,"()=>{closeIdeaDetail();ideaTagFilter=['Shared'];renderIdeaBank(q('#ibank-inner'));openIdeaDetail('a')}")
 p.wait_for_timeout(350)

def gestures(p,c):
 setup(p)
 button=p.locator('[data-tag-edit=Shared]')
 button.tap();check(not p.locator('[data-detail-field=tagRename]').count())
 p.wait_for_timeout(470)
 button.tap();check(not p.locator('[data-detail-field=tagRename]').count())
 button.tap();check(p.locator('[data-detail-field=tagRename]').input_value()=='Shared')
 check(not p.locator('.idea-tag-rename-caption').count())
 p.locator('[data-detail-cancel=tagRename]').click()
 button.dblclick();check(p.locator('[data-detail-field=tagRename]').count()==1)
 p.locator('[data-detail-cancel=tagRename]').click()
 button.focus();p.keyboard.press('Enter');check(p.locator('[data-detail-field=tagRename]').count()==1)
 p.locator('[data-detail-field=tagRename]').fill('Renamed');p.locator('[data-detail-save=tagRename]').click()
 check(ev(p,"['a','b','child'].every(id=>getIdeaMeta(id).tags.includes('Renamed'))"))
 for lang in ['uk','en']:
  ev(p,"lang=>{S.settings.lang=lang;applyI18n();renderIdeaDetail()}",lang)
  text=p.locator('#idea-detail-body').inner_text()
  check(not any(word in text for word in ['Наявні мітки','Existing tags','в усіх ідеях','in all ideas','✎']))
 return 'Single/slow taps do nothing, fast double touch and mouse open editor, Enter works, rename remains global, both redundant captions and tag pencil removed'

def local_removal(p,c):
 setup(p)
 ev(p,"()=>changeIdeaMeta('a',m=>m.tags=['Left','Shared','Right'])")
 ev(p,"()=>renderIdeaDetail()")
 before=ev(p,"localStorage.getItem(SK)")
 button=p.locator('.idea-tag-del[data-tag=Shared]');button.tap()
 check(ev(p,"localStorage.getItem(SK)")==before)
 check('tag-delete-armed' in button.get_attribute('class'))
 button.tap()
 check(ev(p,"getIdeaMeta('a').tags.join()==='Left,Right'&&['b','child'].every(id=>getIdeaMeta(id).tags.join()==='Shared')&&allIdeaTags().includes('Shared')&&ideaTagFilter.join()==='Shared'"))
 check(ev(p,"async()=>(await buildFullExportObj()).ideaMeta.child.tags[0]==='Shared'"))
 p.locator('[data-tag-undo]').tap()
 check(ev(p,"getIdeaMeta('a').tags.join()==='Left,Shared,Right'&&['b','child'].every(id=>getIdeaMeta(id).tags.join()==='Shared')"))
 check(not p.locator('[data-tag-undo]').count())
 return 'First cross tap does not write, second removes only source assignment, nested/other copies and filter/dictionary/export survive, undo restores original position'

def reset_and_expire(p,c):
 setup(p)
 button=p.locator('.idea-tag-del[data-tag=Shared]');button.tap()
 ev(p,"()=>q('#idea-detail-sheet').dispatchEvent(new Event('scroll'))")
 check('tag-delete-armed' not in button.get_attribute('class'))
 button.tap();p.wait_for_timeout(2600)
 check('tag-delete-armed' not in button.get_attribute('class') and ev(p,"getIdeaMeta('a').tags.includes('Shared')"))
 button.tap();ev(p,"()=>{closeIdeaDetail();openIdeaDetail('a')}");p.wait_for_timeout(350)
 button.tap();check(ev(p,"getIdeaMeta('a').tags.includes('Shared')"))
 button.tap()
 field=p.locator('#idea-new-subtask-input');field.fill('KEEP FOCUS')
 p.wait_for_timeout(5150)
 check(not p.locator('[data-tag-undo]').count())
 check(field.input_value()=='KEEP FOCUS' and ev(p,"document.activeElement.id==='idea-new-subtask-input'"))
 check(ev(p,"getIdeaMeta('b').tags.includes('Shared')&&getIdeaMeta('child').tags.includes('Shared')"))
 return 'Arming clears on scroll/close and expires in 2.5s, undo expires without rerendering editor or stealing focus'

def failures(p,c):
 setup(p)
 ev(p,"()=>{window.write=Storage.prototype.setItem;window.disk=localStorage.getItem(SK)}")
 button=p.locator('.idea-tag-del[data-tag=Shared]');button.tap()
 ev(p,"()=>{Storage.prototype.setItem=function(k,v){if(k===SK)throw new DOMException('quota','QuotaExceededError');return write.call(this,k,v)}}")
 button.tap()
 check(ev(p,"localStorage.getItem(SK)===disk&&['a','b','child'].every(id=>getIdeaMeta(id).tags.includes('Shared'))"))
 ev(p,"()=>{Storage.prototype.setItem=write;q('#err-dlg .ob-next')?.click()}")
 button.tap();button.tap()
 check(ev(p,"!getIdeaMeta('a').tags.includes('Shared')"))
 ev(p,"()=>{window.disk=localStorage.getItem(SK);Storage.prototype.setItem=function(k,v){if(k===SK)throw new DOMException('quota','QuotaExceededError');return write.call(this,k,v)}}")
 p.locator('[data-tag-undo]').tap()
 check(ev(p,"localStorage.getItem(SK)===disk&&!getIdeaMeta('a').tags.includes('Shared')&&['b','child'].every(id=>getIdeaMeta(id).tags.includes('Shared'))"))
 ev(p,"()=>{Storage.prototype.setItem=write;q('#err-dlg .ob-next')?.click()}")
 p.locator('[data-tag-undo]').tap()
 check(ev(p,"['a','b','child'].every(id=>getIdeaMeta(id).tags.includes('Shared'))"))
 return 'Removal and undo are atomic on storage failure, other copies untouched, retry works'

def ownership_and_rename(p,c):
 setup(p)
 button=p.locator('.idea-tag-del[data-tag=Shared]');button.tap();button.tap()
 ev(p,"()=>{closeIdeaDetail();openIdeaDetail('b')}")
 p.locator('[data-tag-edit=Shared]').tap();p.locator('[data-tag-edit=Shared]').tap()
 p.locator('[data-detail-field=tagRename]').fill('New');p.locator('[data-detail-save=tagRename]').click()
 ev(p,"()=>{closeIdeaDetail();openIdeaDetail('a')}")
 p.locator('[data-tag-undo]').tap()
 check(ev(p,"['a','b','child'].every(id=>getIdeaMeta(id).tags.includes('New'))&&!allIdeaTags().includes('Shared')"))
 ev(p,"()=>{closeIdeaDetail();deleteIdeaById('a')}")
 check(ev(p,"getIdeaMeta('b').tags.join()==='New'&&allIdeaTags().join()==='New'"))
 p.locator('#undo-btn').click()
 check(ev(p,"findIdeaNode('child')&&getIdeaMeta('child').tags.join()==='New'"))
 p.reload();ready(p)
 check(ev(p,"['a','b','child'].every(id=>getIdeaMeta(id).tags.includes('New'))"))
 return 'Undo follows an intervening global rename, deleting first source idea preserves independent copies, branch undo and reload retain labels'

with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 original_context=browser.new_context
 def touch_context(**kwargs):return original_context(**kwargs,has_touch=True)
 browser.new_context=touch_context
 for fn in [gestures,local_removal,reset_and_expire,failures,ownership_and_rename]:run('ideas7861_'+fn.__name__,['78.6.1'],fn)
 browser.close()
server.shutdown()
raise SystemExit(any(r['status']=='FAIL' or r.get('pageErrors') for r in results))
