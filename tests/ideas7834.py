"""Two focused checks for the eight-detail limit and compact leaf styling."""
from pathlib import Path
base=Path(__file__).with_name('ideas7831.py').read_text()
exec(base[:base.index('\nwith sync_playwright() as pw:')],globals())

def limits(p,c):
 ready(p);ev(p,"async()=>{await seed([node('p')]);for(let i=0;i<5;i++)addChildIdea('p','Sub '+i);window.sub=rootIdeas()[0].children[0].id}")
 check(not p.locator('[data-addchild=p]').count())
 p.locator('[data-addchild]').first.click()
 field=p.locator('#idea-addchild-input-'+ev(p,'sub'));field.fill('Detail 1');field.press('Enter')
 check(ev(p,"()=>{for(let i=1;i<8;i++)if(!addChildIdea(sub,'Detail '+(i+1)))return false;return findIdeaNode(sub).node.children.length===8}"))
 check(not p.locator('[data-addchild="'+ev(p,'sub')+'"]').count())
 check(ev(p,"""()=>{
 const before=localStorage.getItem(SK),leaf=findIdeaNode(sub).node.children[0];
 return !addChildIdea(sub,'Ninth')&&!addChildIdea('p','Sixth')&&!addChildIdea(leaf.id,'Fourth level')&&before===localStorage.getItem(SK);
 }"""))
 for lang,labels in [('uk',['Додано всі 5 під-ідей','Додано всі 8 під-ідей']),('en',['All 5 sub-ideas added','All 8 sub-ideas added'])]:
  ev(p,"lang=>{S.settings.lang=lang;applyI18n();renderIdeaBank(q('#ibank-inner'))}",lang)
  check(p.locator('.idea-child-limit').all_text_contents()==labels)
 ev(p,"()=>deleteIdeaById(findIdeaNode(sub).node.children[0].id)")
 check(p.locator('[data-addchild="'+ev(p,'sub')+'"]').count()==1)
 p.locator('#undo-btn').click();check(ev(p,"findIdeaNode(sub).node.children.length===8"))
 check(not p.locator('[data-addchild="'+ev(p,'sub')+'"]').count())
 return 'Main idea stays at five, sub-idea accepts eight, ninth/fourth-level rejected without writes, localized 5/8 labels, delete/undo restores capacity'

def presentation(p,c):
 ready(p);ev(p,"()=>seed([node('p',[node('a',[node('leaf')])])])")
 for width in [320,375,390,430]:
  p.set_viewport_size({'width':width,'height':844})
  for dark in [False,True]:
   ev(p,"dark=>{applyTheme(dark);renderIdeaBank(q('#ibank-inner'))}",dark)
   check(ev(p,"""()=>{
    const leaf=q('[data-node-id=leaf]'),parent=q('[data-node-id=a]'),card=leaf.querySelector('.ibank-item'),button=card.querySelector('.ibank-del');
    const b=button.getBoundingClientRect(),r=card.getBoundingClientRect();
    return parseFloat(getComputedStyle(leaf).borderLeftWidth)===0&&parseFloat(getComputedStyle(parent).borderLeftWidth)===2&&
     b.top-r.top<=10&&r.right-b.right<=10&&document.body.scrollWidth<=innerWidth+1;
   }"""),[width,dark])
 # Compare the actual badge style with the existing header hint in both themes.
 ev(p,"()=>{while(rootIdeas()[0].children.length<5)addChildIdea('p','Other')}")
 for dark in [False,True]:
  ev(p,"dark=>{applyTheme(dark);renderIdeaBank(q('#ibank-inner'))}",dark)
  check(ev(p,"""()=>{
   const hint=getComputedStyle(q('.ibank-dash-hint')),badge=getComputedStyle(q('.idea-child-limit'));
   return ['fontSize','color','backgroundColor','borderColor','borderRadius','paddingTop','paddingRight'].every(key=>hint[key]===badge[key]);
  }"""))
 p.set_viewport_size({'width':430,'height':1000})
 ev(p,"()=>{S.ideaTree.roots=[node('p',[node('a',[node('leaf')])])];markNow();renderIdeaBank(q('#ibank-inner'))}")
 p.locator('#ibank-dash-card').screenshot(path=str(OUT/'ideas7834-leaf.png'))
 return 'Leaf line removed at four widths in both themes, first-level line and top-right delete retained, limit badge matches the existing header hint'

with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 for fn in [limits,presentation]:run('ideas7834_'+fn.__name__,['78.3.4'],fn)
 browser.close()
server.shutdown()
raise SystemExit(any(r['status']=='FAIL' or r.get('pageErrors') for r in results))
