"""Habit calendar, records and streak acceptance. Run with optional --webkit."""
from pathlib import Path
src=Path(__file__).with_name('habits800.py').read_text()
exec(src[:src.index('def create(p):')],globals())


def periods(p):
    js(p, """
    const range=(period,anchor,asOf)=>JSON.stringify(habitPeriodRange(period,anchor,asOf));
    const j=(from,to)=>JSON.stringify({from,to});
    assert(range('week','2024-04-01','2024-04-01')===j('2024-04-01','2024-04-01'),'Monday and DST');
    assert(range('week','2024-01-01','2024-01-08')===j('2024-01-01','2024-01-07'),'year boundary');
    assert(range('week','2024-12-31','2025-01-04')===j('2024-12-30','2025-01-04'),'week spans years');
    assert(range('month','2024-02-01','2024-04-01')===j('2024-02-01','2024-02-29'),'leap');
    assert(range('year','2023-01-01','2024-04-01')===j('2023-01-01','2023-12-31'),'previous year');
    assert(range('year','2024-01-01','2024-04-01')===j('2024-01-01','2024-04-01'),'cutoff');
    assert(range('custom',{from:'2024-02-29',to:'2024-04-02'},TODAY)===j('2024-02-29',TODAY),'custom');
    assert(!habitPeriodRange('custom',{from:TODAY,to:dayKey(-1)},TODAY),'reversed');
    S.habits=[{id:'a',name:'Ходьба',freq:7},{id:'b',name:'Танці',freq:3},{id:'c',name:'Ліплення',freq:7,hasGoal:false}];
    S.days={};
    for(let i=1;i<=7;i++){S.habitLog[key('a',-i)]=1;S.habitLog[key('b',-i)]=true;}
    S.habitLog[key('a',1)]=1;S.habitLog[key('c',-1)]=1;
    const widget=document.createElement('div'),insight=document.createElement('div');
    renderHabitDash(widget);
    const counts=()=>[...widget.querySelectorAll('.habit-week-count')].map(e=>e.firstChild.textContent);
    assert(counts().join()==='0/7,0 з 3 днів,0 днів','new week');
    widget._habitPeriod='all';renderHabitDash(widget);
    assert(counts().join()==='7 днів,7 днів,1 день','all-time count excludes future');
    goEditDay('2024-01-03');goEditDay('2024-01-04');renderHabitDash(widget);
    assert(counts()[0]==='7 днів','empty date has no effect');
    insPeriod='custom';insCustomFrom='2024-03-26';insCustomTo='2024-03-28';
    renderInsHabits(insight);
    assert(insight.querySelector('.habit-week-count').textContent==='3 дні','inclusive bounds');
    assert(!insight.innerText.includes('%')&&!insight.innerText.includes('🔥'),'counts only');
    assert(habitWeekProgress(7,{freq:3,hasGoal:true})==='7 днів · ціль 3 ✓','above target');
    assert(habitWeekProgress(7,{freq:7,hasGoal:true})==='7/7','daily target');
    """)


def records(p):
    js(p, """
    S.habits=[{id:'run_park',name:'Ранкова пробіжка #park',freq:7},
      {id:'other',name:'Фортепіано',freq:7,hasGoal:false}];
    S.days={};S.habitLog={};markNow();renderHabitsToday();
    const beforeAi=JSON.parse(aiSources()).days;
    const row=()=>q('#habit-list-today .habit-row');
    row().click();
    assert(isHabitDone('run_park',TODAY)&&journalDayStats(S).active===1&&calcStreakStats().current===1,'first check-in');
    assert(!S.days[TODAY]&&journalDates(S).includes(TODAY),'no day record created');
    assert(!beforeAi[TODAY]&&JSON.parse(aiSources()).days[TODAY].habitMarks===1&&!S.days[TODAY],'count only, no synthetic entry');
    renderCal();q('.cal-day.today').click();
    assert(q('#drawer-content').textContent.includes('Ранкова пробіжка')&&!q('.drawer-empty'),'calendar drawer');
    assert(!q('#drawer-content').textContent.includes('Фортепіано'),'marked only');
    closeDrawer();
    searchQuery='пробіжка';renderNotesList();
    assert(q('#notes-content .nday-compact')&&q('#notes-content').textContent.includes('Ранкова пробіжка'),'plain search');
    searchQuery='#park';renderNotesList();
    assert(!q('#notes-content .nday-compact'),'not tagged');
    searchQuery='';row().click();renderCal();renderNotesList();
    assert(!q('#notes-content .nday-compact')&&!hasRealContent(TODAY)&&calcStreakStats().current===0,'last mark removed');
    assert(q('.cal-day.today .cal-dot').style.opacity==='0','calendar dot removed');
    const old='2024-03-01';
    setHabitDone('other',old,true);
    assert(getMemoryTargets(S,TODAY).some(x=>x.dateKey===old),'habit-only memory');
    commitHabitChange('archive','other');
    let memory=readMemoryDay(S,old);
    assert(memory.habits[0].name==='Фортепіано'&&memory.habits[0].hasGoal===false,'archive preserves history');
    const pane=document.createElement('div');pane.innerHTML=renderMemoryDay(memory);
    assert(pane.querySelector('.memory-habit-row').textContent.includes('Без цілі')&&!pane.querySelector('.memory-habit-row button'),'read-only');
    addSummaryEntry('Змішаний день',old);searchQuery='фортепіано';renderNotesList();openDrawer(old);
    assert(q('#notes-content').textContent.includes('Змішаний день')&&q('#drawer-content').textContent.includes('Фортепіано'),'mixed day');
    assert(!q('#drawer-content').textContent.includes('Ранкова пробіжка'),'no unmarked habits');
    """)
    p.reload()
    ready(p)
    check(p.evaluate("isHabitDone('other','2024-03-01')&&calcStreakStats().total===1"))


def streaks(p):
    js(p, """
    const daily={id:'a',name:'Walk',freq:7,hasGoal:true};
    S.habits=[daily];S.days={};S.habitLog={};
    for(let i=0;i<400;i++)S.habitLog[key('a',-i)]=1;
    const length=(anchor=TODAY,h=daily)=>habitStreakAt(habitDatesById(readHabitIndex(S)),h,anchor,TODAY);
    assert(length()===400&&calcStreakStats().current===365,'separate streaks');
    assert(length(dayKey(-20))===380,'selected date');
    delete S.habitLog[key('a')];
    assert(length()===399,'open today falls back');
    delete S.habitLog[key('a',-20)];
    assert(length(dayKey(-20))===0&&length()===19,'closed day breaks');
    const archived={...daily,archived:false,archiveHistory:[{on:dayKey(-5),archived:true},{on:dayKey(-2),archived:false}]};
    assert(length(TODAY,archived)===2,'archive pause breaks series');
    assert(length(dayKey(-6),archived)===14,'legacy dates before archive');
    markNow();renderHabitsToday();
    assert(q('.habit-streak').textContent==='🔥19','before tap');
    q('.habit-row').click();assert(q('.habit-streak').textContent==='🔥20','after tap');
    q('.habit-row').click();assert(q('.habit-streak').textContent==='🔥19','after uncheck');
    activeDay=dayKey(-20);renderHabitsToday();assert(!q('.habit-streak'),'older open day');
    activeDay=TODAY;
    commitHabitChange('edit','a',{name:'Walk',freq:3,hasGoal:true});
    assert(!q('.habit-streak'),'weekly mode without fire');
    assert(length(dayKey(-1))===19,'past daily mode intact');
    commitHabitChange('edit','a',{name:'Walk',freq:7,hasGoal:false});
    assert(!q('.habit-streak')&&!length(),'hobby without fire');
    """)


def rollover(p):
    js(p, """
    S.habits=[{id:'x',name:'Рух',freq:7}];S.habitLog={[key('x')]:1};markNow();
    q('[data-page=dash]').click();
    const widget=q('#habit-dash-inner');
    widget.querySelector('[data-hp=month]').click();
    widget.querySelector('[data-hmo="-1"]').click();
    window.originalWidget=widget;
    assert(widget._habitPeriod==='month'&&widget._habitMonthOffset===-1,'previous month');
    """)
    p.clock.set_fixed_time(datetime.datetime.fromisoformat('2024-04-02T00:01:00+03:00'))
    js(p, """
    if(TODAY!=='2024-04-02')checkDayRollover();
    const widget=q('#habit-dash-inner');
    assert(TODAY==='2024-04-02'&&widget===originalWidget&&widget._habitPeriod==='month'&&widget._habitMonthOffset===-1,'rollover keeps selection');
    widget.querySelector('[data-hp=week]').click();
    assert(widget.querySelector('.current.hwdot').title===TODAY&&widget.querySelector('.hwdot.done').title==='2024-04-01','new day updates dots');
    """)


cases=[periods,records,streaks,rollover]
with sync_playwright() as pw:
    opts = {'executable_path':os.getenv('CHROMIUM','/usr/bin/chromium'),'args':['--no-sandbox']} if engine=='chromium' else {'headless':not os.getenv('DISPLAY'),'executable_path':pw.webkit.executable_path}
    browser = getattr(pw, engine).launch(**opts)
    print(engine,browser.version)
    selected = [s for s in sys.argv[1:] if s!='--webkit']
    failures = []
    for case in cases:
        if selected and case.__name__ not in selected:
            continue
        ctx = browser.new_context(viewport={'width':375,'height':812},has_touch=True,is_mobile=True,
            locale='uk-UA',timezone_id='Europe/Kyiv',service_workers='block')
        ctx.route('**/*',lambda r:r.continue_() if r.request.url.startswith(URL) else r.abort())
        p = ctx.new_page()
        p.set_default_timeout(5500)
        p.set_default_navigation_timeout(20000)
        errors = []
        p.on('pageerror',lambda e: errors.append(str(e)))
        p.clock.install(time=datetime.datetime.fromisoformat('2024-04-01T10:00:00+03:00'))
        try:
            p.goto(URL)
            ready(p)
            case(p)
            check(not errors,errors)
            print('PASS',case.__name__)
        except Exception:
            failures.append(case.__name__)
            print('FAIL',case.__name__,errors)
            traceback.print_exc()
            if not p.is_closed():
                p.screenshot(path=str(OUT/f'{engine}-habit-{case.__name__}.png'))
        finally:
            ctx.close()
    browser.close()
server.shutdown()
check(not failures,failures)
