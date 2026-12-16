"""Focused stage-F tests. Synthetic journals, no AI requests."""
from pathlib import Path
source=Path(__file__).with_name('ideas783.py').read_text()
exec(source[:source.index('\nwith sync_playwright() as pw:')],globals())

def defaults_and_lazy(p,c):
 ready(p)
 check(ev(p,"ibankTab==='active'&&ibankPeriod==='all'"))
 ev(p,"""async()=>{
 await seed([node('a')]);window.queries=0;window.originalQuery=queryIdeaBank;
 queryIdeaBank=(...args)=>{queries++;return originalQuery(...args)};
 S.dashCollapsed.ibank=true;markNow();await renderDash();
 }""")
 check(ev(p,"queries===0&&!q('#ibank-inner').children.length&&q('#ibank-inner').dataset.dirty==='true'"))
 ev(p,"()=>addRootIdea('NEW WHILE CLOSED',TODAY)")
 check(ev(p,"queries===0&&q('#ibank-count').textContent==='2'"))
 p.locator('#ibank-dash-card > .ch').press('Enter')
 check(ev(p,"queries===1&&bankIds().length===2&&!S.dashCollapsed.ibank"))
 p.locator('#ibank-filter-toggle').click();p.locator('#ibank-inner [data-ip=month]').click()
 p.locator('#ibank-inner [data-tab=pending]').click()
 p.reload();p.wait_for_function('_writeReady');ready(p)
 ev(p,"()=>tap('[data-page=dash]')")
 p.wait_for_selector('#ibank-inner [data-tab=pending]')
 check(ev(p,"ibankTab==='pending'&&ibankPeriod==='month'&&!q('#ibank-filter-panel').offsetHeight"))
 p.locator('#ibank-dash-card > .ch').click()
 p.reload();p.wait_for_function('_writeReady');ready(p);ev(p,"()=>tap('[data-page=dash]')")
 p.wait_for_function("!!q('#ibank-inner')")
 check(ev(p,"!q('#ibank-inner').children.length&&S.dashCollapsed.ibank"))
 p.locator('#stat-ideas').click()
 p.wait_for_selector('#ibank-inner [data-tab=pending]')
 check(ev(p,"!S.dashCollapsed.ibank&&q('.ibank-dash-head').getAttribute('aria-expanded')==='true'"))
 return 'New profile all-time, zero bank queries while closed, fresh counts, keyboard and stat shortcut open, preferences and collapse survive reload'

def filters(p,c):
 ready(p);ev(p,"()=>seed([node('a'),node('b')],{b:'done'},{a:{tags:['тест']}})")
 check(not p.locator('.idea-filter-chip').count())
 p.locator('#ibank-filter-toggle').click();p.locator('.idea-filter-chip').click()
 check(ev(p,"bankIds().join()==='a'&&q('.ibank-active-label').textContent==='Мітки · 1'"))
 p.locator('#ibank-inner [data-ip=month]').click();p.locator('#ibank-prev').click()
 check(ev(p,"bankIds().length===0&&ibankPeriodOffset===-1"))
 p.locator('#ibank-filter-toggle').click()
 check(not p.locator('#ibank-filter-panel').is_visible())
 check(p.locator('.ibank-active-filters').is_visible())
 p.locator('#ibank-search-toggle').click();p.locator('#ibank-search').fill('Idea b')
 p.locator('#ibank-inner [data-tab=done]').click()
 p.locator('#ibank-clear-selection').click()
 check(ev(p,"ibankSearch==='Idea b'&&ibankTab==='done'&&ibankPeriod==='all'&&ibankPeriodOffset===0&&!ideaTagFilter.length&&bankIds().join()==='b'"))
 p.locator('#ibank-filter-toggle').click();p.locator('#ibank-inner [data-ip=week]').focus();p.keyboard.press('Escape')
 check(ev(p,"document.activeElement.id==='ibank-filter-toggle'&&!ibankFiltersOpen"))
 p.locator('#ibank-inner [data-tab=active]').focus();p.keyboard.press('Enter')
 check(ev(p,"ibankTab==='active'"))
 return 'Panel visibility, active selection, combined search and status, reset only period/tags, Escape focus and keyboard tabs'

def keyboard_and_drafts(p,c):
 ready(p);ev(p,"()=>seed([node('a',[node('child',[node('leaf')])]),node('b')])")
 p.locator('[data-addchild=a]').click();f=p.locator('#idea-addchild-input-a');f.fill('UNSAVED');f.evaluate('e=>e.setSelectionRange(1,4)')
 p.locator('#ibank-filter-toggle').click();p.locator('#ibank-filter-toggle').click()
 check(f.input_value()=='UNSAVED')
 ev(p,"async()=>{S.dashCollapsed.ibank=true;markNow();await renderDash();addRootIdea('closed add',TODAY)}")
 p.locator('#ibank-dash-card > .ch').click()
 check(f.input_value()=='UNSAVED')
 p.locator('[data-toggle-collapse=a]').press('Enter')
 check(ev(p,"findIdeaNode('a').node.collapsed"))
 p.locator('[data-toggle-collapse=a]').press('Space')
 p.locator('.ibank-check[data-id=leaf]').press('Space')
 check(ev(p,"ideaStatus('leaf')==='done'"))
 p.locator('[data-open=b]').press('Enter')
 check(ev(p,"ideaDetailId==='b'"))
 ev(p,"()=>closeIdeaDetail()")
 check(ev(p,"async()=>!JSON.stringify(await buildFullExportObj()).includes('UNSAVED')"))
 return 'Child drafts survive filters and closed rebuild, arrows and completion use keyboard, details open, drafts excluded from export'

def layout_and_tags(p,c):
 ready(p)
 for count in [20,100,300]:
  ev(p,"""async count=>{await seed([node('root',[node('child',[node('leaf')])])],{},{root:{tags:Array.from({length:count},(_,i)=>'мітка '+i)}})}""",count)
  for width in [320,375,390,430]:
   p.set_viewport_size({'width':width,'height':844})
   for lang in ['uk','en']:
    for dark in [True,False]:
     ev(p,"v=>{S.settings.lang=v.lang;applyI18n();applyTheme(v.dark);ibankFiltersOpen=false;renderIdeaBank(q('#ibank-inner'))}",{'lang':lang,'dark':dark})
     check(ev(p,"!q('.idea-filter-chip')&&q('.ibank-item')&&q('#ibank-inner').scrollWidth<=q('#ibank-inner').clientWidth+1"),[count,width,lang,dark])
     p.locator('#ibank-filter-toggle').click()
     check(ev(p,"""()=>{
      const opts=q('.ibank-tag-options'),inner=q('#ibank-inner'),tools=q('.ibank-tools'),filter=q('#ibank-filter-toggle'),search=q('#ibank-search-toggle');
      return opts.getBoundingClientRect().height<=141&&opts.scrollHeight>=opts.clientHeight&&inner.scrollWidth<=inner.clientWidth+1&&
       filter.getBoundingClientRect().right<=search.getBoundingClientRect().left&&tools.getBoundingClientRect().height>=34;
     }"""),[count,width,lang,dark])
  ev(p,"()=>{applyTheme(false);ibankFiltersOpen=false;renderIdeaBank(q('#ibank-inner'))}")
 return '20/100/300 tags, bounded panel, zero chips rendered until opened, four widths/two themes/UA+EN, no horizontal overflow'

def scroll(p,c):
 ready(p)
 ev(p,"async()=>{await seed(Array.from({length:7},(_,i)=>({...node('a'+i),text:'Main idea '+i+' '+('long '.repeat(60))})));q('#ibank-dash-card').scrollIntoView();}")
 p.locator('.ibank-check[data-id=a5]').scroll_into_view_if_needed()
 before=ev(p,"q('.ibank-check[data-id=a5]').closest('.ibank-item').getBoundingClientRect().top")
 p.locator('.ibank-check[data-id=a5]').click()
 after=ev(p,"q('.ibank-check[data-id=a4]').closest('.ibank-item').getBoundingClientRect().top")
 check(abs(before-after)<2,[before,after])
 return 'Completing a visible card keeps the next card at the same viewport position'

def tag_focus(p,c):
 ready(p);ev(p,"()=>seed([node('a')],{},{a:{tags:Array.from({length:300},(_,i)=>'tag'+i)}})")
 p.locator('#ibank-filter-toggle').click()
 p.locator('.idea-filter-chip').last.focus()
 before=ev(p,"q('.ibank-tag-options').scrollTop")
 p.keyboard.press('Space')
 check(ev(p,"q('.ibank-tag-options').scrollTop")>=before-1)
 check(ev(p,"document.activeElement.dataset.tag===ideaTagFilter[0]&&document.activeElement.getAttribute('aria-pressed')==='true'"))
 p.keyboard.press('Space')
 check(ev(p,"!ideaTagFilter.length&&document.activeElement.getAttribute('aria-pressed')==='false'"))
 return 'Selecting a tag near the end preserves panel scroll and keyboard focus, pressed state updates'


with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 for fn in [defaults_and_lazy,filters,keyboard_and_drafts,layout_and_tags,scroll,tag_focus]:run('ideas785_'+fn.__name__,['78.5'],fn)
 browser.close()
server.shutdown()
raise SystemExit(any(r['status']=='FAIL' or r.get('pageErrors') for r in results))
