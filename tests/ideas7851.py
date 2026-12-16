"""Focused fixes for idea details, branch status and bounded tags."""
from pathlib import Path
source=Path(__file__).with_name('ideas783.py').read_text()
exec(source[:source.index('\nwith sync_playwright() as pw:')],globals())

def overlay_setup(p):
 ready(p)
 ev(p,"""async()=>{
 await seed([node('one'),node('two'),node('three')]);
 }""")
 p.wait_for_timeout(500)
 ev(p,"""()=>{
 const under=q('[data-open=two]');q('#page-dash').scrollTop+=under.getBoundingClientRect().top-105;
 openIdeaDetail('one');
 }""")
 p.wait_for_timeout(350)
 r=ev(p,"""()=>{
 const under=q('[data-open=two]').getBoundingClientRect(),sheet=q('#idea-detail-sheet').getBoundingClientRect();
 const x=under.left+under.width/2,y=under.top+8;
 return {x,y,under:y<sheet.top&&document.elementFromPoint(x,y).id==='idea-detail-ov'};
 }""")
 check(r['under'],r)
 return r

def overlay_mouse(p,c):
 r=overlay_setup(p)
 p.mouse.move(r['x'],r['y']);p.mouse.down()
 check(ev(p,"ideaDetailId==='one'&&q('#idea-detail-sheet').classList.contains('open')"),'sheet must stay for full gesture')
 p.mouse.up();p.wait_for_timeout(350)
 check(ev(p,"ideaDetailId===null&&!q('#idea-detail-sheet').classList.contains('open')"),'underlying card reopened')
 p.locator('[data-open=two]').click();check(ev(p,"ideaDetailId==='two'"))
 p.locator('#idea-new-tag-input').fill('INSIDE');p.locator('#idea-add-tag-btn').click()
 check(ev(p,"ideaDetailId==='two'&&getIdeaMeta('two').tags[0]==='INSIDE'"))
 return 'Backdrop consumes mouse gesture, next deliberate card click works, inputs and buttons inside still work'

def overlay_touch(p,c):
 r=overlay_setup(p)
 p.touchscreen.tap(r['x'],r['y']);p.wait_for_timeout(350)
 check(ev(p,"ideaDetailId===null&&!q('#idea-detail-sheet').classList.contains('open')"),'touch must close details without opening an underlying card')
 p.locator('[data-open=two]').tap();check(ev(p,"ideaDetailId==='two'"))
 p.locator('#idea-detail-close').tap();p.wait_for_timeout(200)
 check(ev(p,"ideaDetailId===null"))
 return 'Touch backdrop only dismisses details, next tap opens intended card, close button works'

def branches(p,c):
 ready(p)
 ev(p,"""async()=>{
 await seed([node('active',[node('sub',[node('leaf')]),node('second')]),node('pending',[node('pendchild')]),node('done',[node('donechild')])],{pending:'pending',done:'done',donechild:'done'});
 }""")
 check(ev(p,"bankIds().join()==='active,sub,leaf,second'"))
 p.locator('.ibank-check[data-id=leaf]').click()
 check(ev(p,"ideaStatus('leaf')==='done'&&bankIds().join()==='active,sub,leaf,second'"))
 p.locator('.ibank-check[data-id=sub]').click()
 check(ev(p,"ideaStatus('sub')==='done'&&ideaStatus('active')==='active'&&bankIds().join()==='active,sub,leaf,second'"))
 p.locator('#ibank-inner [data-tab=done]').click()
 check(ev(p,"bankIds().join()==='done,donechild'"))
 p.locator('#ibank-inner [data-tab=pending]').click()
 check(ev(p,"bankIds().join()==='pending,pendchild'"))
 p.locator('#ibank-inner [data-tab=active]').click()
 p.locator('#ibank-search-toggle').click();p.locator('#ibank-search').fill('Idea leaf')
 check(ev(p,"bankIds().join()==='active,sub,leaf'"))
 p.locator('#ibank-search-toggle').click()
 p.locator('.ibank-check[data-id=active]').click()
 check(ev(p,"bankIds().length===0&&['active','sub','leaf','second'].every(id=>ideaStatus(id)==='done')"))
 p.locator('#ibank-inner [data-tab=done]').click()
 check(ev(p,"bankIds().join()==='done,donechild,active,sub,leaf,second'"))
 p.locator('[data-id=active][data-action=active]').click()
 p.locator('#ibank-inner [data-tab=active]').click()
 check(ev(p,"bankIds().join()==='active,sub,leaf,second'&&ideaStatus('sub')==='done'"))
 data=ev(p,"async()=>(await buildFullExportObj()).ideaStatus")
 check(data['active']=='active' and data['sub']=='done' and data['leaf']=='done')
 p.reload();ready(p);ev(p,"()=>tap('[data-page=dash]')")
 p.wait_for_selector('#ibank-inner .ibank-item')
 check(ev(p,"bankIds().join()==='active,sub,leaf,second'"))
 return 'Root status selects entire branch, children stay checked within it, root completes descendants, search/export/reload preserve progress'

def tag_areas(p,c):
 ready(p)
 ev(p,"()=>seed([node('p',[node('a',[node('leaf')])])],{},{p:{tags:Array.from({length:100},(_,i)=>'мітка '+i)}})")
 for width in [320,375,390,430]:
  p.set_viewport_size({'width':width,'height':844})
  for dark in [True,False]:
   ev(p,"dark=>{applyTheme(dark);ibankFiltersOpen=true;renderIdeaBank(q('#ibank-inner'))}",dark)
   check(ev(p,"""()=>{
    const opts=q('.ibank-tag-options'),tags=q('.ibank-card-tags');
    return [opts,tags].every(el=>el.clientHeight<=96&&el.scrollHeight>el.clientHeight)&&
      !q('.idea-tags-scroll-hint').hidden&&document.body.scrollWidth<=innerWidth+1;
   }"""),[width,dark])
   ev(p,"()=>{q('.ibank-tag-options').scrollTop=9999;openIdeaDetail('p')}")
   p.wait_for_timeout(120)
   check(ev(p,"""()=>{
    const tags=q('#idea-detail-tags');tags.scrollTop=9999;
    return tags.clientHeight<=96&&tags.scrollTop>0&&q('#idea-detail-sheet').scrollWidth<=q('#idea-detail-sheet').clientWidth+1;
   }"""),[width,dark,'detail'])
   ev(p,"()=>closeIdeaDetail()")
 for lang in ['uk','en']:
  ev(p,"lang=>{S.settings.lang=lang;applyI18n();renderIdeaBank(q('#ibank-inner'))}",lang)
  text=p.locator('#ibank-inner').inner_text()
  check(('під-ідея' in text and 'підіде' not in text) if lang=='uk' else 'sub-idea' in text)
  check(ev(p,"t('idea_tags_scroll')")==('Гортай мітки ↕' if lang=='uk' else 'Scroll through tags ↕'))
 ev(p,"()=>changeIdeaMeta('p',m=>m.tags=['one'])")
 check(not p.locator('.idea-tags-scroll-hint').is_visible())
 return 'Filter/card/detail tags scroll vertically within 96px at four widths and two themes, hint only on overflow, UK spelling and EN retained'

with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 original_context=browser.new_context
 def touch_context(**kwargs):return original_context(**kwargs,has_touch=True)
 browser.new_context=touch_context
 for fn in [overlay_mouse,overlay_touch,branches,tag_areas]:run('ideas7851_'+fn.__name__,['78.5.1'],fn)
 browser.close()
server.shutdown()
raise SystemExit(any(r['status']=='FAIL' or r.get('pageErrors') for r in results))
