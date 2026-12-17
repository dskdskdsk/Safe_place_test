"""Undo isolation, capacity reservations, canonical rename and branch anchoring."""
from pathlib import Path
src=Path(__file__).with_name('roundtrip.py').read_text()
exec(src[:src.index('\nwith sync_playwright() as pw:')],globals())
def steps(p,c):
 ready(p)
 ev(p,"""async()=>{
 await seed([node('a'),node('b')],{},{a:{tags:['tag'],subtasks:[{id:'one',text:'Same',done:true,extra:'preserved'},{id:'two',text:'Same',done:false}]}});
 openIdeaDetail('a');removeIdeaTag('a','tag');
 }""")
 p.locator('[data-step-delete=one]').click()
 check(p.locator('[data-step-undo]').count()==1 and p.locator('[data-tag-undo]').count()==1)
 ev(p,"()=>openIdeaDetail('b')");check(not p.locator('[data-step-undo]').count())
 ev(p,"()=>openIdeaDetail('a')")
 p.locator('[data-step-undo]').click()
 check(ev(p,"getIdeaMeta('a').subtasks.map(x=>x.id).join()==='one,two'&&getIdeaMeta('a').subtasks[0].done&&getIdeaMeta('a').subtasks[0].extra==='preserved'"))
 p.locator('[data-tag-undo]').click()
 check(ev(p,"getIdeaMeta('a').tags.join()==='tag'"))
 ev(p,"()=>{removeIdeaStep('a','two');changeIdeaMeta('a',m=>m.subtasks.unshift({id:'new',text:'new',done:false}));undoIdeaStepRemoval()}")
 check(ev(p,"getIdeaMeta('a').subtasks.map(x=>x.id).join()==='new,two,one'"),'original position after neighbor insertion')
 ev(p,"()=>{removeIdeaStep('a','one');window.saveNative=Storage.prototype.setItem;Storage.prototype.setItem=function(k,v){if(k===SK)throw Error('quota');return saveNative.call(this,k,v)}}")
 check(not ev(p,"undoIdeaStepRemoval()"))
 check(ev(p,"!!ideaStepUndo&&!getIdeaMeta('a').subtasks.some(x=>x.id==='one')"))
 ev(p,"()=>{Storage.prototype.setItem=saveNative;undoIdeaStepRemoval()}")
 check(ev(p,"getIdeaMeta('a').subtasks.some(x=>x.id==='one')"))
 ev(p,"()=>{removeIdeaStep('a','one');q('#idea-new-subtask-input').value='Keep draft';q('#idea-new-subtask-input').dispatchEvent(new Event('input',{bubbles:true}))}")
 p.wait_for_timeout(5150)
 check(p.locator('#idea-new-subtask-input').input_value()=='Keep draft')
 check(not ev(p,"undoIdeaStepRemoval()"))
 ev(p,"async()=>{removeIdeaStep('a','two');await safeImportJournal({days:{},ideaTree:{roots:[node('z')]}})}")
 check(not ev(p,"undoIdeaStepRemoval()"),'stale undo after import')
 ev(p,"async()=>{openIdeaDetail('a');removeIdeaStep('a','two');await wipeAllData({undoable:true})}")
 check(not ev(p,"undoIdeaStepRemoval()"),'stale undo after wipe')
 return 'Independent undo controls, duplicate steps, extra fields, owner switching, neighbor edits, quota retry, draft/timer, import invalidation'
def reservation(p,c):
 ready(p);ev(p,"()=>seed([node('p',Array.from({length:5},(_,i)=>node('c'+i)))])")
 ev(p,"()=>{deleteIdeaById('c0');deleteIdeaById('c1')}")
 check(not ev(p,"addChildIdea('p','replacement')"))
 ev(p,"()=>{q('#undo-btn').click();q('#undo-btn').click()}")
 check(ev(p,"rootIdeas()[0].children.length===5"))
 ev(p,"()=>deleteIdeaById('c0')")
 # An editor elsewhere must keep focus when the reserved place is released.
 ev(p,"()=>{const other=addRootIdea('Other',TODAY);rememberIbankAnchor(other.id);renderIdeaBank(q('#ibank-inner'))}")
 other=ev(p,"rootIdeas().at(-1).id")
 p.locator('[data-addchild="'+other+'"]').click()
 p.locator('#idea-addchild-input-'+other).fill('Unsaved text')
 p.wait_for_timeout(5200)
 check(p.locator('#idea-addchild-input-'+other).input_value()=='Unsaved text')
 check(ev(p,"id=>document.activeElement?.id==='idea-addchild-input-'+id",other),'expiry moved focus')
 ev(p,"()=>{rememberIbankAnchor('p');renderIdeaBank(q('#ibank-inner'))}")
 check(p.locator('[data-addchild=p]').count()==1)
 check(ev(p,"!!addChildIdea('p','after expiry')"))
 ev(p,"()=>seed([node('old',Array.from({length:7},(_,i)=>node('legacy'+i)))])")
 check(ev(p,"rootIdeas()[0].children.length===7&&!addChildIdea('old','extra')"))
 return 'Multiple reservations, undo, expiry returns plus, old oversized branch retained'
def tags(p,c):
 ready(p)
 ev(p,"""async()=>{
 await seed([node('p',[node('c')]),node('z')],{z:'done'},{p:{tags:['Work',"L’été"]},c:{tags:['Project']},z:{tags:['Project']}});
 deleteIdeaById('c');renameIdeaTag('Project','work');renameIdeaTag('Work','WORK');q('#undo-btn').click();
 }""")
 p.reload();ready(p)
 check(ev(p,"getIdeaMeta('c').tags.join()==='WORK'&&getIdeaMeta('z').tags.join()==='WORK'"))
 ev(p,"()=>renameIdeaTag('WORK',\" L'été \" )")
 check(ev(p,"allIdeaTags().length===1&&getIdeaMeta('c').tags.join()===getIdeaMeta('p').tags.join()"))
 return 'Global canonical merge, case-only rename, NFC/apostrophe/whitespace, branch undo and reload'
def anchor_and_wrap(p,c):
 ready(p)
 ev(p,"()=>seed(Array.from({length:6},(_,i)=>node('p'+i)))")
 p.wait_for_timeout(500)
 parent=ev(p,'bankIds().at(-1)')
 p.locator('[data-addchild="'+parent+'"]').click()
 p.locator('#idea-addchild-input-'+parent).fill('Idea child')
 p.locator('#idea-addchild-input-'+parent).press('Enter')
 child=ev(p,'id=>findIdeaNode(id).node.children[0].id',parent)
 check(ev(p,'id=>bankIds().includes(id)',parent))
 p.locator('[data-addchild="'+child+'"]').click()
 p.locator('#idea-addchild-input-'+child).fill('Idea leaf')
 p.locator('[data-addchild-save="'+child+'"]').click()
 check(ev(p,'id=>bankIds().includes(findIdeaNode(id).node.children[0].id)',child))
 ev(p,"()=>{changeIdeaMeta('"+parent+"',m=>m.tags.push('Tag'));ideaTagFilter=['Tag'];ibankSearch='Idea';renderIdeaBank(q('#ibank-inner'))}")
 p.locator('[data-addchild="'+parent+'"]').click()
 p.locator('#idea-addchild-input-'+parent).fill('Idea filtered')
 p.locator('[data-addchild-save="'+parent+'"]').click()
 check(ev(p,"id=>bankIds().includes(id)&&ideaTagFilter.join()==='Tag'&&ibankSearch==='Idea'",parent))
 for width in [320,375,390,430]:
  p.set_viewport_size({'width':width,'height':844})
  for dark in [False,True]:
   for lang in ['uk','en']:
    ev(p,"""async data=>{
     applyTheme(data.dark);S.settings.lang=data.lang;
     await seed([{...node('wrap'),text:'ONE\\nTWO\\nhttps://example.com/'+('abcdef'.repeat(50))}]);
     openIdeaDetail('wrap');
    }""",{'dark':dark,'lang':lang})
    check(ev(p,"""()=>{
     const sheet=q('#idea-detail-sheet'),bank=q('.ibank-txt');
     return sheet.scrollWidth<=sheet.clientWidth+1&&getComputedStyle(bank).whiteSpace==='pre-wrap'
      &&bank.innerText.startsWith('ONE\\nTWO')&&q('#idea-detail-text-view').innerText.startsWith('ONE\\nTWO');
    }"""),[width,dark,lang])
 return 'Enter and plus retain both nested levels, search/tag filter retained, paragraphs and URL at four widths in both themes and languages'

with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 errors=[]
 for fn in [steps,reservation,tags,anchor_and_wrap]:run('ideas7872_'+fn.__name__,['78.7.2'],fn)
 browser.close()
server.shutdown()
raise SystemExit(any(r['status']=='FAIL' or r.get('pageErrors') for r in results) or bool(errors))
