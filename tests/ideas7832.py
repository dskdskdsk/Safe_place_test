"""Four focused checks for per-parent limits and compact nested actions."""
from pathlib import Path
base=Path(__file__).with_name('ideas7831.py').read_text()
exec(base[:base.index('\nwith sync_playwright() as pw:')],globals())

def per_parent(p,c):
 ready(p);ev(p,"()=>seed([node('p')])")
 ev(p,"()=>{for(let i=0;i<5;i++)addChildIdea('p','Sub '+i)}")
 check(p.locator('[data-addchild=p]').count()==0 and p.locator('[data-addchild]').count()==5)
 sub=ev(p,'rootIdeas()[0].children[0].id')
 p.locator('[data-addchild="'+sub+'"]').click();p.locator('#idea-addchild-input-'+sub).fill('Nested detail');p.locator('[data-addchild-save="'+sub+'"]').click()
 leaf=ev(p,'rootIdeas()[0].children[0].children[0].id')
 check(p.locator('[data-addchild="'+leaf+'"]').count()==0)
 check(ev(p,"id=>{const before=localStorage.getItem(SK);return !addChildIdea(id,'No fourth level')&&before===localStorage.getItem(SK)}",leaf))
 check(ev(p,"""()=>{
 for(const sub of rootIdeas()[0].children)while(sub.children.length<8){if(!addChildIdea(sub.id,'Detail '+sub.children.length))return false}
 const before=localStorage.getItem(SK);
 if(indexIdeas(rootIdeas()).size!==46||addChildIdea(rootIdeas()[0].children[0].id,'Ninth')||localStorage.getItem(SK)!==before)return false;
 return setIdeaStatus('p','done')&&[...indexIdeas(rootIdeas()).keys()].every(id=>ideaStatus(id)==='done');
 }"""))
 return 'Five main sub-ideas each accept eight details, maximum 46 nodes, no fourth level or sixth direct child, completion covers the full branch'

def postpone(p,c):
 ready(p);ev(p,"()=>seed([node('p',[node('a',[node('leaf')]),node('b')])])")
 check(p.locator('.ibank-item[data-id=a] [data-action=pending]').count()==1)
 check(p.locator('.ibank-item[data-id=leaf] .ibank-actions button').count()==1)
 p.locator('.ibank-item[data-id=a] [data-action=pending]').click()
 check(ev(p,"ideaStatus('a')==='pending'&&ideaStatus('p')==='active'&&ideaStatus('leaf')==='active'&&ideaDetailId===null"))
 p.locator('[data-tab=pending]').click()
 check(ev(p,"!bankIds().length"))
 p.locator('[data-tab=active]').click()
 check(ev(p,"bankIds().join()==='p,a,leaf,b'"))
 p.locator('.ibank-item[data-id=a] [data-action=active]').click()
 check(ev(p,"ideaStatus('a')==='active'&&ideaStatus('leaf')==='active'"))
 return 'First-level sub-idea can postpone/return independently, last level has only delete and completion checkbox'

def compact(p,c):
 ready(p);ev(p,"()=>seed([node('p',[node('a',[node('leaf')])])])")
 for width in [320,375,390,430]:
  p.set_viewport_size({'width':width,'height':844})
  for dark in [False,True]:
   ev(p,"dark=>{applyTheme(dark);renderIdeaBank(q('#ibank-inner'))}",dark)
   check(ev(p,"""()=>{
    const buttons=[...document.querySelectorAll('#ibank-inner .ibank-actions .ibank-act')];
    const arrow=q('[data-toggle-collapse=p]').getBoundingClientRect();
    const leaf=q('.ibank-item[data-id=leaf] .ibank-del').getBoundingClientRect();
    return buttons.every(b=>b.getBoundingClientRect().height===22)&&arrow.width===28&&arrow.height===26&&leaf.width===24&&document.body.scrollWidth<=innerWidth+1;
   }"""),[width,dark])
   b=p.locator('[data-toggle-collapse=p]');b.tap(position={'x':2,'y':13})
   check(b.get_attribute('aria-expanded')=='false' and ev(p,'ideaDetailId===null'))
   b.press('Enter');check(b.get_attribute('aria-expanded')=='true')
 p.locator('#ibank-dash-card').screenshot(path=str(OUT/'ideas7832-compact.png'))
 return '22px action buttons, 28×26 arrow and 24×22 leaf delete at four widths and two themes, edge tap and Enter remain usable'

def retry(p,c):
 ready(p);ev(p,"async()=>{await seed([node('p')]);for(let i=0;i<5;i++)addChildIdea('p','Sub '+i)}")
 sub=ev(p,'rootIdeas()[0].children[0].id')
 p.locator('[data-addchild="'+sub+'"]').click();p.locator('#idea-addchild-input-'+sub).fill('KEEP ON FAILURE')
 check(ev(p,"""id=>{
 const before=JSON.stringify(S),disk=localStorage.getItem(SK),old=Storage.prototype.setItem;let writes=0;
 Storage.prototype.setItem=function(k,v){if(k===SK){writes++;throw new DOMException('full','QuotaExceededError')}return old.call(this,k,v)};
 try{q('[data-addchild-save="'+id+'"]').click()}finally{Storage.prototype.setItem=old}
 return writes===1&&JSON.stringify(S)===before&&localStorage.getItem(SK)===disk&&q('#idea-addchild-input-'+id).value==='KEEP ON FAILURE';
 }""",sub))
 if p.locator('#err-dlg .ob-next').count():p.locator('#err-dlg .ob-next').click()
 p.locator('[data-addchild-save="'+sub+'"]').click()
 check(ev(p,"id=>rootIdeas()[0].children.length===5&&findIdeaNode(id).node.children[0].text==='KEEP ON FAILURE'&&!ideaBankDrafts.has(ideaBankDraftKey(id,'child'))",sub))
 return 'Nested addition still works with a full main idea, quota rollback retains the draft and retry writes once'

with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 original_context=browser.new_context
 browser.new_context=lambda **kwargs:original_context(has_touch=True,is_mobile=True,**kwargs)
 for fn in [per_parent,postpone,compact,retry]:run('ideas7832_'+fn.__name__,['78.3.2'],fn)
 browser.close()
server.shutdown()
raise SystemExit(any(r['status']=='FAIL' or r.get('pageErrors') for r in results))
