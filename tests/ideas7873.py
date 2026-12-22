"""Rerun the six failed Ideas audit scenarios on synthetic journals."""
from pathlib import Path

src=Path(__file__).with_name('ideas783.py').read_text()
exec(src[:src.index('\nwith sync_playwright() as pw:')],globals())


def last_tag(p,c):
 ready(p)
 ev(p,"async()=>{await seed([node('a')],{},{a:{tags:['Work']}});openIdeaDetail('a')}")
 button=p.locator('.idea-tag-del')
 button.click();button.click()
 p.locator('#idea-new-tag-input').fill('work');p.locator('#idea-add-tag-btn').click()
 p.locator('[data-tag-undo]').click()
 tags=ev(p,"getIdeaMeta('a').tags")
 p.reload();ready(p)
 check(ev(p,"getIdeaMeta('a').tags")==tags,'reload changed tags')
 check(tags==['work'],['duplicate even after reload',tags])
 return tags

def branch_tags(p,c):
 ready(p)
 ev(p,"async()=>{await seed([node('a'),node('b')],{},{a:{tags:['Work']}})}")
 btn=p.locator('[data-action=delete][data-id=a]')
 btn.click();btn.click()
 p.locator('[data-open=b]').click()
 p.locator('#idea-new-tag-input').fill('work');p.locator('#idea-add-tag-btn').click()
 p.locator('#idea-detail-close').click()
 p.locator('#undo-btn').click()
 p.reload();ready(p)
 out=ev(p,"[allIdeaTags(),...['Work','work'].map(tag=>[...queryIdeaBank(S,{tags:[tag]}).matches])]")
 check(len(out[0])==1 and all(set(matches)=={'a','b'} for matches in out[1:]),out)
 return out

def search_focus(p,c):
 ready(p)
 ev(p,"async()=>await seed([node('a'),node('b')])")
 btn=p.locator('[data-action=delete][data-id=a]')
 btn.click();btn.click()
 p.locator('#ibank-search-toggle').click();box=p.locator('#ibank-search');box.fill('Ide')
 check(ev(p,"document.activeElement.id==='ibank-search'"))
 p.wait_for_timeout(5250)
 before=ev(p,"[document.activeElement.id,document.activeElement.tagName,ibankSearch]")
 p.keyboard.type('a')
 check(box.input_value()=='Idea',[before,box.input_value()])
 # Expiry must also leave search mounted if a full branch needs a capacity refresh.
 ev(p,"()=>seed([node('p',Array.from({length:5},(_,i)=>node('c'+i)))])")
 ev(p,"()=>deleteIdeaById('c0')")
 p.locator('#ibank-search-toggle').click()
 box.fill('Ide');box.evaluate("el=>el.setSelectionRange(1,2)")
 check(not p.locator('[data-addchild=p]').count())
 p.wait_for_timeout(5250)
 check(ev(p,"document.activeElement.id==='ibank-search'&&document.activeElement.selectionStart===1&&document.activeElement.selectionEnd===2"))
 check(p.locator('[data-addchild=p]').count()==1)
 return before


def draft_undo(p,c):
 ready(p)
 ev(p,"async()=>await seed([node('a'),node('b')])")
 p.locator('[data-addchild=a]').click()
 field=p.locator('#idea-addchild-input-a')
 field.fill('Never submitted');field.evaluate("el=>el.setSelectionRange(2,7)")
 btn=p.locator('[data-action=delete][data-id=a]')
 btn.click();btn.click();p.locator('#undo-btn').click()
 check(ev(p,"!!findIdeaNode('a')"))
 check(field.input_value()=='Never submitted','restored root, lost unsaved child text')
 check(field.evaluate('el=>[el.selectionStart,el.selectionEnd]')==[2,7])
 field.press('Enter')
 check(ev(p,"findIdeaNode('a').node.children[0].text==='Never submitted'"))
 return 'draft retained'

def today_draft(p,c):
 ready(p)
 p.locator('#idea-in').fill('Saved title');p.locator('#idea-add').click()
 p.locator('#idea-list [data-edit]').first.click();p.locator('#idea-list textarea').fill('Draft version')
 p.locator('[data-page=dash]').click()
 if not p.locator('#ibank-inner [data-open]').is_visible():p.locator('#stat-ideas').click()
 delete=p.locator('#ibank-inner [data-action=delete]').first
 delete.click();delete.click()
 p.locator('#undo-btn').click();p.locator('[data-page=today]').click()
 out=ev(p,"[rootIdeas()[0].text,q('#idea-list textarea')?.value??null,Array.from(ideaDrafts.keys())]")
 check(out[0]=='Saved title' and out[1]=='Draft version',out)
 p.locator('#idea-list .entry-inline-action.save').click()
 check(ev(p,"rootIdeas()[0].text==='Draft version'"))
 return out[:2]

def legacy_merge(p,c):
 ready(p)
 ev(p,"async()=>{await seed([node('a')],{},{a:{tags:['Work']}});await safeImportJournal({days:{},ideaTree:{roots:[node('b')]},ideaMeta:{b:{tags:['work']}}})}")
 p.reload();ready(p)
 out=ev(p,"[allIdeaTags(),...['Work','work'].map(tag=>[...queryIdeaBank(S,{tags:[tag]}).matches])]")
 check(len(out[0])==1 and all(set(matches)=={'a','b'} for matches in out[1:]),out)
 ev(p,"()=>{tap('[data-page=dash]');openIdeaDetail('b')}")
 check(p.locator('[data-tag-edit]').inner_text()=='Work')
 p.locator('[data-tag-edit]').dblclick()
 check(p.locator('[data-detail-field=tagRename]').input_value()=='Work')
 p.locator('[data-detail-field=tagRename]').fill('Project')
 p.locator('[data-detail-save=tagRename]').click()
 check(ev(p,"['a','b'].every(id=>getIdeaMeta(id).tags.join()==='Project')"))
 return out

with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 for fn in [last_tag,branch_tags,search_focus,draft_undo,today_draft,legacy_merge]:
  run('review_'+fn.__name__,['78.7.3'],fn)
 browser.close()
server.shutdown()
raise SystemExit(any(r['status']=='FAIL' or r.get('pageErrors') for r in results))
