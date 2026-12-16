"""Focused checks for whole-branch pagination by visible height."""
from pathlib import Path
source=Path(__file__).with_name('ideas783.py').read_text()
exec(source[:source.index('\nwith sync_playwright() as pw:')],globals())

def setup(p,n=10,large=False):
 ready(p)
 ev(p,"""async data=>{
 window.roots=Array.from({length:data.n},(_,i)=>({...node('r'+i,[node('c'+i)]),collapsed:true}));
 if(data.large)roots[6].children=Array.from({length:5},(_,i)=>node('sub'+i,Array.from({length:8},(_,j)=>node('leaf'+i+'_'+j))));
 await seed(roots);
 window.rootIds=()=>[...q('.ibank-results').children].filter(e=>e.classList.contains('idea-node')).map(e=>e.dataset.nodeId);
 window.pagesValid=()=>ibankView.pageGroups.flat().map(n=>n.id).join()===ibankView.groups.map(n=>n.id).join()&&ibankView.pageGroups.every(page=>page.length>0&&page.length<=4);
 }""",{'n':n,'large':large})
 p.wait_for_timeout(500)

def collapsed_and_expand(p,c):
 setup(p)
 check(ev(p,"rootIds().join()==='r9,r8,r7,r6'&&ibankView.pages===3&&pagesValid()"))
 p.locator('[data-toggle-collapse=r6]').scroll_into_view_if_needed()
 before=ev(p,"q('[data-toggle-collapse=r6]').getBoundingClientRect().top")
 p.locator('[data-toggle-collapse=r6]').click()
 check(ev(p,"rootIds().includes('r6')&&rootIds().length<4&&bankIds().includes('c6')&&pagesValid()"))
 after=ev(p,"q('[data-toggle-collapse=r6]').getBoundingClientRect().top")
 check(abs(before-after)<4,[before,after])
 p.locator('[data-toggle-collapse=r6]').click()
 check(ev(p,"rootIds().join()==='r9,r8,r7,r6'&&ibankPage===0&&pagesValid()"))
 visited=ev(p,'rootIds()')
 while not p.locator('.ibank-pg-btn[data-dir="1"]').is_disabled():
  p.locator('.ibank-pg-btn[data-dir="1"]').click();visited+=ev(p,'rootIds()')
  check(ev(p,"q('.ibank-results .ibank-item').getBoundingClientRect().top>=q('#page-dash .topbar').getBoundingClientRect().bottom"))
 check(visited==['r'+str(i) for i in reversed(range(10))],visited)
 p.locator('.ibank-pg-btn[data-dir="-1"]').click()
 check(ev(p,"rootIds().join()==='r5,r4,r3,r2'"))
 return 'Four collapsed roots, expanded last root stays visible, fewer roots on its page, stable order, collapse restores four and all pages are reachable'

def large_branch(p,c):
 setup(p,large=True)
 p.locator('[data-toggle-collapse=r6]').click()
 check(ev(p,"rootIds().join()==='r6'&&bankIds().length===46&&pagesValid()"))
 check(ev(p,"ibankView.pageGroups.slice(0,ibankPage).flat().map(n=>n.id).join()==='r9,r8,r7'&&ibankView.pageGroups.slice(ibankPage+1).flat().map(n=>n.id).join()==='r5,r4,r3,r2,r1,r0'"))
 p.locator('[data-toggle-collapse=sub0]').click()
 check(ev(p,"rootIds().join()==='r6'&&bankIds().length===38"))
 p.locator('[data-toggle-collapse=r6]').click()
 check(ev(p,"rootIds().length===4&&ibankView.pages===3&&pagesValid()"))
 return 'Fully open 46-node branch alone, preceding/following roots retain order, partial collapse and full collapse restore space'

def filters_and_drafts(p,c):
 setup(p)
 p.locator('[data-addchild=r6]').click();p.locator('#idea-addchild-input-r6').fill('UNSAVED')
 p.locator('[data-toggle-collapse=r6]').click()
 check(p.locator('#idea-addchild-input-r6').input_value()=='UNSAVED')
 p.locator('.ibank-pg-btn[data-dir="1"]').click();p.locator('.ibank-pg-btn[data-dir="-1"]').click()
 check(p.locator('#idea-addchild-input-r6').input_value()=='UNSAVED')
 ev(p,"async()=>{const list=Array.from({length:7},(_,i)=>({...node('p'+i,Array.from({length:5},(_,j)=>({...node('kid'+i+'_'+j),text:'MATCH'}))),collapsed:true}));await seed(list)}")
 p.locator('#ibank-search-toggle').click();p.locator('#ibank-search').fill('MATCH')
 check(ev(p,"rootIds().length===1&&pagesValid()&&rootIdeas().every(n=>n.collapsed)"))
 disk=ev(p,"localStorage.getItem(SK)")
 selected=ev(p,'rootIds()[0]')
 p.locator('[data-toggle-collapse='+selected+']').click()
 check(ev(p,"localStorage.getItem(SK)")==disk)
 check(ev(p,"rootIds().includes(ibankAnchorId)&&pagesValid()"))
 p.locator('#ibank-search-toggle').click()
 check(ev(p,"rootIds().length===4&&rootIdeas().every(n=>n.collapsed)"))
 return 'Child drafts survive repagination and navigation, matching paths determine actual height, temporary search collapse does not write journal'

def mutations(p,c):
 setup(p,9)
 p.locator('.ibank-pg-btn[data-dir="1"]').click();p.locator('.ibank-pg-btn[data-dir="1"]').click()
 check(ev(p,"rootIds().join()==='r0'"))
 ev(p,"()=>deleteIdeaById('r0')")
 check(ev(p,"rootIds().length===4&&ibankView.page===1&&ibankView.pages===2&&pagesValid()"))
 p.locator('#undo-btn').click();check(ev(p,"pagesValid()&&findIdeaNode('r0')"))
 ev(p,"()=>setIdeaStatus('r5','done')")
 check(ev(p,"pagesValid()&&!ibankView.groups.some(n=>n.id==='r5')"))
 ev(p,"()=>addRootIdea('NEW',TODAY)")
 check(ev(p,"pagesValid()"))
 ev(p,"()=>{window.exportBefore=JSON.stringify(S);renderIdeaBank(q('#ibank-inner'));}")
 check(ev(p,"JSON.stringify(S)===exportBefore"))
 check(ev(p,"async()=>{const a=await buildFullExportObj();return !('ibankAnchorId' in a)&&a.ideaTree.roots.length===rootIdeas().length}"))
 p.reload();ready(p);ev(p,"()=>tap('[data-page=dash]')")
 p.wait_for_selector('#ibank-inner .ibank-item')
 check(ev(p,"ibankView.pageItems.length<=4&&ibankView.pageItems.length>0"))
 return 'Last-page deletion clamps correctly, undo/status/add keep branches complete, layout is read-only and excluded from archives, reload works'

def responsive_and_scroll(p,c):
 setup(p,large=True)
 p.locator('[data-toggle-collapse=r6]').click()
 for width in [320,375,390,430]:
  p.set_viewport_size({'width':width,'height':844});p.wait_for_timeout(180)
  for dark in [False,True]:
   for lang in ['uk','en']:
    ev(p,"v=>{applyTheme(v.dark);S.settings.lang=v.lang;applyI18n();renderIdeaBank(q('#ibank-inner'))}",{'dark':dark,'lang':lang})
    check(ev(p,"rootIdeas().some(n=>n.id==='r6')&&ibankView.pageItems.length===1&&ibankView.pageItems[0].id==='r6'&&pagesValid()&&q('#ibank-inner').scrollWidth<=q('#ibank-inner').clientWidth+1"),[width,dark,lang])
    check(not p.locator('.idea-tags-scroll-hint').count())
 p.locator('[data-toggle-collapse=r6]').scroll_into_view_if_needed();p.locator('[data-toggle-collapse=r6]').press('Enter')
 check(ev(p,"rootIds().length===4&&document.activeElement.dataset.toggleCollapse==='r6'"))
 before=ev(p,"JSON.stringify([ibankPage,ibankView.pageGroups.map(nodes=>nodes.map(n=>n.id))])")
 ev(p,"()=>q('#page-dash').scrollBy(0,150)");p.wait_for_timeout(180)
 check(ev(p,"JSON.stringify([ibankPage,ibankView.pageGroups.map(nodes=>nodes.map(n=>n.id))])")==before)
 ev(p,"()=>{ibankFiltersOpen=true;renderIdeaBank(q('#ibank-inner'))}")
 check('Scroll through tags' not in p.locator('#ibank-inner').inner_text() and 'Гортай мітки' not in p.locator('#ibank-inner').inner_text())
 return 'Large branch remains alone at four widths in both themes and languages, width changes preserve anchor, keyboard works, scrolling never changes pages, hint removed'

with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 for fn in [collapsed_and_expand,large_branch,filters_and_drafts,mutations,responsive_and_scroll]:run('ideas7852_'+fn.__name__,['78.5.2'],fn)
 browser.close()
server.shutdown()
raise SystemExit(any(r['status']=='FAIL' or r.get('pageErrors') for r in results))
