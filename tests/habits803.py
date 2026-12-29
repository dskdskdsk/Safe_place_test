"""80.3 · synthetic Insights and AI acceptance. Run with optional --webkit."""
from pathlib import Path
src = Path(__file__).with_name('habits800.py').read_text()
exec(src[:src.index('def create(p):')],globals())


def comparisons(p):
    js(p, """
    const id='run_park',h={id,name:'<b>Парк</b>',freq:7};
    S.habits=[h];S.days={};S.habitLog={};
    insPeriod='custom';insCustomFrom=dayKey(-20);insCustomTo=TODAY;insCustomAll=false;
    const body=document.createElement('div'),analysis=()=>{renderInsAnalysis(body);return body.textContent};
    for(let i=-20;i<=0;i++){
      S.days[dayKey(i)]={dayRatings:i%2?[9,7]:[4],habits:{wrong:true}};
      if(i>=-9&&i%2)S.habitLog[key(id,i)]=1;
    }
    const before=JSON.stringify(S);
    const c=selectedHabitComparison(getInsightDays());
    assert(c.A.count===5&&c.B.count===5&&c.A.mean===8&&c.B.mean===4,'first mark, per-day weight');
    assert(analysis().includes(h.name)&&!body.querySelector('b b')&&analysis().includes('5 днів'),'literal label and size');
    renderInsHabits(body);
    assert(body.textContent.includes('8.0/10')&&!body.textContent.includes('настрій'),'descriptive only');
    assert(before===JSON.stringify(S),'no mutations');
    S.settings.lang='en';
    assert(analysis().includes('5 days')&&analysis().includes('Average rating'),'en');
    S.days[TODAY].dayRatings=[];
    assert(!analysis().includes(h.name),'five versus four');
    S.days[TODAY].dayRatings=[4];
    h.archiveHistory=[{on:dayKey(-8),archived:true},{on:dayKey(-7),archived:false}];
    assert(!analysis().includes(h.name),'archive gap excluded from group B');
    const mood=readInsightCandidates(S,'month',TODAY,TODAY).candidates.find(c=>c.id===id);
    assert(mood.B.count===4,'same rule in mood');
    h.archiveHistory=[];
    for(let i=-9;i<=0;i++)S.days[dayKey(i)].dayRatings=[6];
    assert(!analysis().includes(h.name),'equal');
    for(let i=-9;i<=0;i++)S.days[dayKey(i)].dayRatings=[i%2?2:6];
    assert(analysis().includes('2.0/10'),'lower also supported');
    insCustomAll=true;assert(!analysis().includes(h.name),'no all-time association');
    insCustomAll=false;S.habitLog={};
    assert(!analysis().includes(h.name),'ignore obsolete day object');
    """)


def context(p):
    js(p, """
    S.habits=[{id:'a',name:'Walk',freq:7}];S.habitLog={};S.days={};
    insPeriod='custom';insCustomFrom=dayKey(-19);insCustomTo=TODAY;insCustomAll=false;
    for(let i=0;i<20;i++){
      const mark=i<10,home=mark?i<8:i<12;
      S.days[dayKey(i-19)]={dayRatings:[(home?9:4)-(mark?1:0)],status:home?'home':'work'};
      if(mark)S.habitLog[key('a',i-19)]=1;
    }
    const item=readInsightCandidates(S,'month',TODAY,TODAY).candidates.find(x=>x.type==='habit');
    assert(item.delta>0&&item.context.contradiction,'context reverses sign');
    assert(!selectedHabitComparison(getInsightDays()),'no directional analysis');
    """)


def prompts(p):
    js(p, """
    const id='PRIVATE_ID';
    S.habits=[{id,name:'SECRET_HABIT',freq:2,archived:true}];
    S.days={};S.habitLog={[key(id)]:true,[key('other')]:1,[key(id,-2)]:1,[key(id,-1)]:0,
      [key(id,1)]:1,[key('bad',-3)]:'1','x_2024-02-31':1};
    const d=day();d.habits={OLD_PRIVATE:true};addSummaryEntry('PUBLIC');
    const hidden=addSummaryEntry('HIDDEN_TEXT');
    const sent=[];callGemini=async prompt=>{sent.push(prompt);return 'test answer'};
    q('#ai-day-btn').click();assert(!sent.length,'disabled by default');
    setAiEnabled(true);
    const safe=text=>!/(PRIVATE_ID|SECRET_HABIT|OLD_PRIVATE|HIDDEN_TEXT)/.test(text);
    assert(toggleSummaryEntryDigest(hidden.id),'hide after enabling AI');
    const facts=buildDigestFieldsBlock(buildDigestFacts(d,TODAY));
    assert(facts.includes('Habit marks: 2')&&safe(facts)&&!facts.includes('2/'),'count only, no denominator');
    assert(!buildDigestFacts({},dayKey(-1)).habitMarks,'no artificial zero');
    assert(!aiSources().includes('PRIVATE_ID')&&!aiSources().includes('SECRET_HABIT'),'counts only in invalidation');
    for(const lang of ['uk','en']){
      S.settings.lang=lang;
      q('#ai-day-btn').click();await Promise.resolve();
      const request=sent.at(-1);
      assert(request.includes('PUBLIC')&&safe(request)&&request.includes(lang==='en'?'Habit marks: 2':'Відміток звичок — 2'),'day '+lang);
      const stats=buildPeriodStats(dayKey(-2),dayKey(1),1);
      assert(stats.habitFacts.marks===3&&stats.habitFacts.days===2,'range with habit-only and future');
      const prompt=getAiPeriodPrompt('QA',dayKey(-2),dayKey(1),stats,[],{min:1,max:10});
      assert(safe(prompt)&&prompt.includes(lang==='en'?'Days with marks: 2':'Днів з відмітками — 2'),'period '+lang);
    }
    assert(!S.days[dayKey(-2)],'no artificial day');
    for(let i=4;i<19;i++)S.days[dayKey(-i)]={summary:'Visible',habits:{OLD_PRIVATE:true}};
    markNow();
    for(let i=4;i<19;i++)S.days[dayKey(-i)].digest='PUBLIC';
    const result=await generateMonthPanorama('2024-03');
    const month=sent.at(-1);
    assert(result.ok&&safe(month)&&month.includes('Habit marks: 1. Days with marks: 1.')&&month.includes('15 of 31'),'month with separate coverage');
    """)


def dependencies(p):
    js(p, """
    setAiEnabled(true);
    const id='a',past='2024-02-01';
    S.habits=[{id,name:'Private',freq:7,hasGoal:true}];
    S.days={[TODAY]:{summary:'today'},[past]:{summary:'past'}};S.habitLog={};markNow();
    S.days[TODAY].digest='keep';S.days[past].digest='obsolete';
    S.rollups={'2024-02':'change','2024-03':'inherited','2024-04':'unrelated'};
    S.aiRollupDependencies={'2024-02':['2024-02'],'2024-03':['2024-02','2024-03'],'2024-04':['2024-04']};
    markNow();
    const guard=aiRequestGuard(TODAY),old=aiRequestGuard(past);
    assert(setHabitDone(id,past,true),'write mark');
    guard();let aborted=false;try{old()}catch(e){aborted=e.code==='aborted'}
    assert(aborted&&!S.days[past].digest&&S.days[TODAY].digest==='keep','only affected date, stale request rejected');
    assert(S.aiLegacyHistory.days[past]==='obsolete'&&Object.keys(S.rollups).join()==='2024-04','dependent rollups only');
    S.days[past].digest='updated';markNow();
    assert(commitHabitChange('edit',id,{name:'Renamed',hasGoal:false,freq:3}),'rename');
    assert(S.days[past].digest==='updated'&&S.days[TODAY].digest==='keep','names and goals irrelevant');
    assert(setHabitDone(id,past,false)&&!S.days[past].digest&&S.rollups['2024-04']==='unrelated','unmark');
    """)


def migration(p):
    js(p, r"""
    localStorage.setItem(SK,JSON.stringify({aiRulesVersion:3,aiSourceRevision:'revision',
      habitLog:{'run_2024-01-02':1},
      days:{'2024-01-02':{summary:'counted',digest:'Rating: 8\nHabits: 1/3\n📖:N\n🎬:N\n🎮:N\nMsg:\n(1) keep\nHabits: 1/2'},
        '2024-01-03':{summary:'no marks',digest:'Habits: 0/4\n📖:N\n🎬:N\n🎮:N\nMsg:\n(1) no marks'},
        '2024-01-01':{summary:'a',digest:'Rating: 6\nHabits: 0/4\nMsg:\n(1) a'},
        '2024-02-01':{summary:'b',digest:'safe'}},
      rollups:{'2024-01':'old','2024-02':'keep'},
      aiRollupDependencies:{'2024-01':['2024-01'],'2024-02':['2024-02']}}));
    """)
    p.reload()
    ready(p)
    js(p, """
    assert(S.aiRulesVersion===4&&!S.days['2024-01-01'].digest&&S.aiLegacyHistory.days['2024-01-01'].includes('0/4'),'ratio moved to history');
    assert(!S.rollups['2024-01']&&S.days['2024-02-01'].digest==='safe'&&S.rollups['2024-02']==='keep','other retained');
    assert(S.days['2024-01-02'].digest==='Rating: 8\\nHabit marks: 1\\n📖:N\\n🎬:N\\n🎮:N\\nMsg:\\n(1) keep\\nHabits: 1/2','only structured field');
    assert(S.days['2024-01-03'].digest.startsWith('📖:N'),'remove empty ratio');
    assert(markNow(),'persist');
    """)
    p.reload()
    ready(p)
    js(p, "assert(S.aiRulesVersion===4&&S.aiLegacyHistory.rollups['2024-01']==='old'&&S.rollups['2024-02']==='keep','reload')")


cases=[comparisons,context,prompts,dependencies,migration]
runner=Path(__file__).with_name('habits802.py').read_text()
exec(runner[runner.index('with sync_playwright() as pw:'):],globals())
