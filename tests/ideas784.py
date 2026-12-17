"""Focused cross-module and local search checks. Synthetic journals only."""
from pathlib import Path
src=Path(__file__).with_name('ideas783.py').read_text()
exec(src[:src.index('\nwith sync_playwright() as pw:')],globals())

def records(p,c):
 ready(p)
 return ev(p,"""async()=>{
 const past=addDaysKey(TODAY,-3);
 await seed([node('old',[],past)]);
 if(S.days[past]||q('#stat-days .statnum').textContent!=='4')throw Error('tree-only date missing from dashboard');
 openDaysPopup();
 if(!q('#dp-active').textContent.startsWith('1 ')||q('#dp-rate').textContent!=='25%')throw Error('activity');
 const dot=()=>q('.cal-day.today .cal-dot').style.opacity!=='0';
 const a=addRootIdea('FIRST',TODAY);openDrawer(TODAY);
 if(!dot()||calcStreakStats().current!==1||!q('#drawer-content').textContent.includes('FIRST'))throw Error('new day');
 setIdeaStatus(a.id,'done');editIdeaText(a.id,'REVISED');
 if(!q('#drawer-content').textContent.includes('REVISED')||!q('#notes-content').textContent.includes('REVISED'))throw Error('edit');
 const b=addRootIdea('SECOND',TODAY);setIdeaStatus(b.id,'pending');deleteIdeaById(a.id);
 if(!dot()||!q('#notes-content').textContent.includes('SECOND'))throw Error('pending');
 deleteIdeaById(b.id);
 if(dot()||calcStreakStats().current||!q('.drawer-empty')||q('#stat-ideas .statnum').textContent!=='1')throw Error('last delete');
 tap('#undo-btn');
 if(!dot()||calcStreakStats().current!==1)throw Error('undo');
 deleteIdeaById('old');if(q('#stat-days .statnum').textContent!=='1')throw Error('day count stale');
 return 'Tree-only days, activity popup, calendar, list, drawer, status, edit, last deletion, undo and streak';
 }""")

def dependencies(p,c):
 ready(p)
 return ev(p,"""async()=>{
 setAiEnabled(true);
 const d='2025-01-11',other='2025-02-01';
 addSummaryEntry('PUBLIC',d);addSummaryEntry('SECOND',other);
 await seed([node('root',[node('child',[],d)],d)]);
 day(d).digest='JAN';day(other).digest='FEB';
 S.rollups={'2025-01':'JAN','2025-02':'FEB','2024-01':'OTHER'};
 S.aiRollupDependencies={'2025-01':['2025-01'],'2025-02':['2025-01','2025-02'],'2024-01':['2024-01']};markNow();
 const guard=aiRequestGuard(),rev=S.aiSourceRevision;
 toggleIdeaCollapsed('root');setIdeaStatus('root','pending');addChildIdea('root','HIDDEN');
 changeIdeaMeta('root',m=>{m.tags.push('#SECRET');m.subtasks.push({text:'STEP',done:true})});
 editIdeaText('child','NOT A SOURCE');guard();
 if(rev!==S.aiSourceRevision||!day(d).digest||!day(other).digest||Object.keys(S.rollups).length!==3)throw Error('metadata');
 editIdeaText('root','EDITED');
 if(!day(d).digest||!day(other).digest||Object.keys(S.rollups).length!==3)throw Error('root edit cleared unrelated digests or panoramas');
 guard();
 const a=addRootIdea('Only content','2025-01-12');
 if(S.rollups['2025-01']||S.rollups['2025-02']||S.rollups['2024-01']!=='OTHER'||!day(d).digest||!day(other).digest)throw Error('new day coverage');
 S.rollups['2025-01']='AGAIN';S.aiRollupDependencies['2025-01']=['2025-01'];markNow();
 deleteIdeaById(a.id);if(S.rollups['2025-01'])throw Error('lost day coverage');
 updateSummaryEntry(day(d).summaryEntries[0].id,'REVISED',d);
 if(day(d).digest||!day(other).digest||!S.rollups['2024-01'])throw Error('real source');
 return 'Metadata, child and root edits preserve active digests and panoramas, day coverage and inherited dependencies respected';
 }""")

def search(p,c):
 ready(p)
 ev(p,"""async()=>{
 const leaf={...node('camera'),text:'Камера та об’єктиви'};
 const child={...node('bag',[leaf]),collapsed:true,text:'Зібрати речі'};
 const main={...node('trip',[child,node('other')]),collapsed:true,text:'Подорож до Італії'};
 await seed([node('second'),main],{},{camera:{tags:['#Світло'],subtasks:[{text:'Купити <b>батарейки</b>',done:true}]}});
 window.before=localStorage.getItem(SK);
 }""")
 field=p.locator('#ibank-search')
 check(not field.is_visible())
 p.locator('[data-addchild=second]').click();p.locator('#idea-addchild-input-second').fill('UNSAVED')
 p.locator('#ibank-search-toggle').click()
 field.press_sequentially('КАМЕРА')
 check(ev(p,"bankIds().join()==='trip,bag,camera'&&document.activeElement===q('#ibank-search')&&q('#ibank-search').value==='КАМЕРА'"))
 field.fill('  обʼєКтиви  ');check(ev(p,"bankIds().join()==='trip,bag,camera'"))
 field.fill('зібрати');check(ev(p,"bankIds().join()==='trip,bag'"))
 field.fill('ІТАЛІЇ');check(ev(p,"bankIds().join()==='trip'"))
 field.fill('світло');check(ev(p,"bankIds().join()==='trip,bag,camera'&&!Object.keys(getTagFrequency()).length"))
 field.fill('батарейки');check(ev(p,"q('.ibank-step-match').textContent.includes('<b>')&&!q('.ibank-step-match b')"))
 p.locator('[data-toggle-collapse=bag]').click();check(ev(p,"bankIds().join()==='trip,bag'"))
 field.fill('UNSAVED');check(p.locator('.ibank-empty').count()==1)
 field.fill('');check(ev(p,"bankIds().join()==='trip,second'&&q('#idea-addchild-input-second').value==='UNSAVED'"))
 field.fill('NEVER_SAVE_QUERY')
 check(ev(p,"async()=>before===localStorage.getItem(SK)&&!JSON.stringify(await buildFullExportObj()).includes('NEVER_SAVE_QUERY')"))
 field.press('Escape')
 check(not field.is_visible() and ev(p,"ibankSearch===''&&bankIds().join()==='trip,second'&&findIdeaNode('trip').node.collapsed"))
 ev(p,"()=>{searchQuery='камера';renderNotesList()}")
 check(not p.locator('#notes-content .nday-compact').count())
 ev(p,"()=>{searchQuery='італії';renderNotesList()}")
 check(p.locator('#notes-content .nday-compact').count()==1)
 return 'Case, apostrophes, nested paths, tag and escaped step, temporary expansion, draft and disk isolation, Records only searches roots'

def filters(p,c):
 ready(p)
 ev(p,"""async()=>{
 const roots=Array.from({length:7},(_,i)=>node('top'+i,[node('match'+i)]));
 roots[0].children[0].date=addDaysKey(TODAY,-90);
 await seed(roots,{top1:'done'},{match0:{tags:['filter']},match1:{tags:['filter']}});
 tap('#ibank-search-toggle');
 }""")
 field=p.locator('#ibank-search');field.fill('match')
 check(ev(p,"ibankView.pages>1&&ibankView.pageGroups.every(g=>g.length<=4)"))
 visited=ev(p,"bankIds()")
 while not p.locator('#ibank-inner [data-dir="1"]').is_disabled():
  p.locator('#ibank-inner [data-dir="1"]').click()
  visited+=ev(p,"bankIds()")
 check(visited==[s+str(i) for i in [6,5,4,3,2,0] for s in ['top','match']],visited)
 field.fill('match6');check(ev(p,"ibankPage===0&&bankIds().join()==='top6,match6'"))
 field.fill('match');p.locator('#ibank-filter-toggle').click();p.locator('.idea-filter-chip').click()
 check(ev(p,"bankIds().join()==='top0,match0'"))
 p.locator('#ibank-inner [data-ip=week]').click()
 check(ev(p,"bankIds().length===0"))
 p.locator('#ibank-inner [data-tab=done]').click()
 check(ev(p,"bankIds().join()==='top1,match1'&&q('#ibank-search').value==='match'"))
 p.locator('#ibank-search-toggle').click()
 check(ev(p,"!ibankSearch&&ibankTab==='done'&&ibankPeriod==='week'&&ideaTagFilter[0]==='filter'"))
 return 'Combined status, date, tag and text filters, page reset, ancestor shown once and close retains filters'

def memories(p,c):
 ready(p)
 return ev(p,"""async()=>{
 const k='2025-05-02',other='2025-05-03',id=k+'_0';
 const root={...node(id,[node('a',[node('b',[],k)],k),node('foreign',[],other)],k),text:'DUP'};
 const snap={days:{[k]:{ideas:['DUP','DUP']}},ideaTree:{roots:[root,node('cross',[node('local',[],k)],other)]}};
 const before=JSON.stringify(snap),data=readMemoryDay(snap,k),box=document.createElement('div');
 box.innerHTML=renderMemoryDay(data);
 if(JSON.stringify(snap)!==before||data.ideas.join()!=='DUP,Idea a,Idea b,Idea local,DUP'||data.ideaDepths.join()!=='0,1,2,0,0')throw Error('snapshot or day boundaries');
 if(box.querySelectorAll('.memory-list .eitem').length!==5||box.querySelector('button,input,textarea')||box.textContent.includes('foreign'))throw Error('readonly');
 if(!readInsightDay(snap,k,k,insightReadContext(snap)).flags.hasSubmittedData||dayIdeasForDisplay(k,snap).join()!=='DUP')throw Error('context');
 const dataIn={days:{[k]:{ideas:['DUP','DUP']}},ideaTree:{roots:[root]}};
 await safeImportJournal(structuredClone(dataIn));await safeImportJournal(structuredClone(dataIn));
 if(readMemoryDay(S,k).ideas.join()!=='DUP,Idea a,Idea b,DUP'||dayIdeasCount(k)!==2)throw Error('repeat legacy import');
 return 'Read-only memory across three levels, date boundaries, separate snapshot, repeated mixed import keeps intentional duplicates';
 }""")

def requests(p,c):
 ready(p)
 ev(p,"""async()=>{
 window.calls=[];callGemini=async prompt=>{calls.push(prompt);return 'ACCEPTED'};
 tap('#ai-day-btn');if(isAiEnabled()||calls.length)throw Error('AI disabled');
 setAiEnabled(true);
 const hidden=addSummaryEntry('EXCLUDED');toggleSummaryEntryDigest(hidden.id);
 const roots=Array.from({length:7},(_,i)=>node('SOURCE'+i));
 roots[0].children=[node('PRIVATE_CHILD',[node('PRIVATE_LEAF')])];
 roots.push(node('OTHER_DATE',[],addDaysKey(TODAY,-1)));
 await seed(roots,{SOURCE0:'done',SOURCE1:'pending'},{SOURCE0:{tags:['PRIVATE_TAG'],subtasks:[{text:'PRIVATE_STEP',done:false}]}});
 renderToday();tap('#ai-day-btn');
 }""")
 p.wait_for_function("calls.length===1&&!q('#ai-day-btn').disabled")
 check(ev(p,"""()=>{
 const prompt=calls[0];
 return rootIdeas().slice(0,7).every(n=>prompt.includes(n.text))&&!/EXCLUDED|PRIVATE_|OTHER_DATE/.test(prompt)&&!JSON.stringify(buildDigestPrompt(day(),TODAY)).includes('SOURCE');
 }"""))
 for action,accepted in [("toggleIdeaCollapsed('SOURCE0');changeIdeaMeta('SOURCE0',m=>m.tags.push('more'));editIdeaText('OTHER_DATE','Another')",True),
                         ("editIdeaText('SOURCE0','Updated')",False),("setAiEnabled(false)",False)]:
  ev(p,"()=>{window.release=null;callGemini=()=>new Promise(r=>release=r);tap('#ai-day-btn')}")
  p.wait_for_function("typeof release==='function'")
  ev(p,"()=>{"+action+";release('DELAYED')}")
  p.wait_for_function("!q('#ai-day-btn').disabled")
  check(ev(p,"q('#ai-day-result').style.display!=='none'&&q('#ai-result-body').textContent.includes('DELAYED')")==accepted,action)
 return 'AI off, all root pages and statuses, excluded entry and nested metadata private, unrelated edits allowed, stale or disabled responses ignored'

def layout(p,c):
 ready(p)
 ev(p,"""async()=>{
 await seed([node('parent',[node('child',[node('leaf')])])],{},{leaf:{subtasks:[{text:'wrap'+'x'.repeat(88),done:false}],tags:['test']}});
 tap('#ibank-search-toggle');
 }""")
 p.locator('#ibank-search').fill('wrap')
 for width in [320,375,390,430]:
  p.set_viewport_size({'width':width,'height':844})
  for lang in ['uk','en']:
   for dark in [True,False]:
    ev(p,"v=>{S.settings.lang=v.lang;applyI18n();applyTheme(v.dark);renderIdeaBank(q('#ibank-inner'))}",{'lang':lang,'dark':dark})
    info=ev(p,"""()=>{
     const el=q('#ibank-inner'),btn=q('#ibank-search-toggle'),input=q('#ibank-search');
     return [el.scrollWidth-el.clientWidth,q('#ibank-filter-toggle').getBoundingClientRect().right-btn.getBoundingClientRect().left,
       btn.getAttribute('aria-label'),input.placeholder,input.value,getComputedStyle(input).fontSize];
    }""")
    check(info[0]<=1 and info[1]<=0 and info[2:]==(['Закрити пошук','Ідеї, мітки й кроки'] if lang=='uk' else ['Close search','Ideas, tags and steps'])+['wrap','16px'],[width,lang,dark,info])
 ev(p,"""async()=>{
  S.settings.lang='uk';applyI18n();
  const leaf={...node('camera'),text:'Камера та об’єктиви'};
  const child={...node('bag',[leaf]),collapsed:true,text:'Зібрати речі'};
  await seed([{...node('trip',[child]),collapsed:true,text:'Подорож до Італії'}]);
  tap('#ibank-search-toggle');
 }""")
 p.locator('#ibank-search').fill('камера')
 p.set_viewport_size({'width':430,'height':1050})
 p.locator('#ibank-dash-card').screenshot(path=str(OUT/'ideas784-search.png'))
 return 'Search geometry, localized labels, long steps and no overflow in UA/EN, two themes, 320/375/390/430 px'

def consent(p,c):
 ready(p)
 ev(p,"""async()=>{
 setAiEnabled(true);
 await seed([node('initial',[node('hidden')])]);
 localStorage.setItem(GEMINI_KEY_SK,'mock');
 window.sent=0;
 fetch=async()=>{sent++;return {ok:true,json:async()=>({candidates:[{content:{parts:[{text:'OK'}]}}]})}};
 tap('#ai-day-btn');
 }""")
 p.wait_for_selector('#err-dlg')
 check(ev(p,"q('#err-dlg').textContent.includes('Idea initial')&&!q('#err-dlg').textContent.includes('Idea hidden')"))
 ev(p,"()=>editIdeaText('initial','New title')")
 p.locator('#err-dlg .ob-next').click()
 p.wait_for_function("!q('#ai-day-btn').disabled")
 check(ev(p,"sent===0&&q('#ai-day-result').style.display==='none'"))
 return 'A title changed during consent cannot send the previous prompt'

cases=[records,dependencies,search,filters,memories,requests,consent,layout]
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 for fn in cases:run('ideas784_'+fn.__name__,['78.4'],fn)
 browser.close()
server.shutdown()
raise SystemExit(any(r['status']=='FAIL' or r.get('pageErrors') for r in results))
