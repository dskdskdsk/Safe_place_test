from pathlib import Path
src=Path(__file__).with_name('ideas783.py').read_text()
exec(src[:src.index('\nwith sync_playwright() as pw:')],globals())
def perf(p,c):
 ready(p)
 ev(p,"()=>tap('[data-page=dash]')")
 p.wait_for_timeout(600)
 for n in [20,100,300]:
  stats=ev(p,"""async size=>{
   clearIdeaBankDrafts();S.ideaTree={roots:[],_migrated:true};S.ideaMeta={};S.ideaDeletions={};S.ideaStatus={};S.days={};
   ibankTab='active';ibankPeriod='all';ibankPeriodOffset=0;ibankPage=0;ideaTagFilter=[];
   for(let i=0;i<1095;i++)S.days[addDaysKey(TODAY,-i)]={summary:'День '+i,dayRatings:[5+i%5],events:[]};
   for(let i=0;i<600;i++){
    const d=addDaysKey(TODAY,-Math.floor((599-i)*1094/599)),make=(id,text,kids=[])=>({id,text,date:d,collapsed:true,children:kids});
    const leaf=make('l'+i,'Деталь '+i);
    const child=make('c'+i,'Розділ '+i,[leaf]);
    const root=make('r'+i,'Подорож '+i,[child]);
    S.ideaTree.roots.push(root);
    S.ideaMeta[leaf.id]={tags:['Тема '+String(i%size).padStart(3,'0')],subtasks:[{id:'one',text:'Зібрати валізу '+i,done:i%2===0}]};
   }
   S.dashCollapsed.ibank=true;if(!markNow())throw Error('save');
   const metrics={labels:size,days:Object.keys(S.days).length,roots:rootIdeas().length,nodes:indexIdeas(rootIdeas()).size,bytes:new Blob([localStorage.getItem(SK)]).size};
   const assert=(cond,key)=>{if(!cond)throw Error(key)};
   const measure=async(key,fn)=>{const a=performance.now();await fn();void q('#page-dash').scrollHeight;metrics[key]=Math.round((performance.now()-a)*10)/10};
   const valid=()=>ibankView.pageGroups.flat().map(n=>n.id).join()===ibankView.groups.map(n=>n.id).join()&&ibankView.pageGroups.every(g=>g.length<=4);
   const search=s=>{const f=q('#ibank-search');f.value=s;f.dispatchEvent(new Event('input',{bubbles:true}))};
   await measure('dashboardClosed',()=>renderDash());
   assert(q('#ibank-inner').dataset.dirty==='true','eager bank');
   await measure('openCold',()=>tap('.ibank-dash-head'));
   assert(valid()&&ibankView.pages===150&&bankIds().length===4,'initial pages');
   await measure('dashboardWarm',()=>renderDash());
   await measure('filters',()=>tap('#ibank-filter-toggle'));
   assert(document.querySelectorAll('.idea-filter-chip').length===size,'count');
   const box=q('.ibank-tag-options');box.scrollTop=box.scrollHeight;
   const last=box.lastChild;assert(box.scrollTop>0&&box.clientHeight<=96,'panel');
   await measure('selectLast',()=>last.click());
   assert(valid()&&ibankView.groups.length===600/size&&bankIds().includes('l599'),'tag results');
   tap('#ibank-clear-selection');tap('#ibank-filter-toggle');tap('#ibank-search-toggle');
   const before=localStorage.getItem(SK);
   await measure('narrowStep',()=>search('Зібрати валізу 599'));
   assert(valid()&&bankIds().join()==='r599,c599,l599'&&q('.ibank-step-match'),'step');
   await measure('broadSearch',()=>search('д'));
   assert(valid()&&ibankView.groups.length===600&&ibankView.matches.size===1800,'broad');
   await measure('next',()=>tap('.ibank-pg-btn[data-dir="1"]'));
   const pg=ibankPage,ids=bankIds().join();
   const page=q('#page-dash');
   page.scrollTop=0;let moved=0;
   for(let i=0;i<12;i++){
    await new Promise(resolve=>requestAnimationFrame(resolve));
    const top=page.scrollTop;page.scrollTop+=70;if(page.scrollTop>top)moved++;
    assert(ibankPage===pg&&bankIds().join()===ids,'scroll repagination');
   }
   assert(moved>3&&valid(),'scroll');metrics.scrollMoves=moved;
   await measure('clearSearch',()=>search(''));
   assert(valid()&&ibankView.pages===150&&before===localStorage.getItem(SK),'journal mutation');
   metrics.liveCards=bankIds().length;
   return metrics;
  }""",n)
  print(json.dumps(stats),flush=True)
 return '1095 days, 600 three-level branches, 20/100/300 tags each, cold and warm dashboards, final chip, step search, 1800 matches, paging, scroll, no search mutation'
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 print(browser.version)
 run('benchmark',['Additional'],perf)
 browser.close()
server.shutdown()
