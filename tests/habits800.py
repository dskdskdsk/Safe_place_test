"""80.0 · isolated habit acceptance. python tests/habits800.py [--webkit] [case ...]"""
from pathlib import Path
import datetime, socket, sys

source = Path(__file__).with_name('regression.py').read_text()
exec(source[:source.index('with sync_playwright() as pw:')], globals())
engine = 'webkit' if '--webkit' in sys.argv else 'chromium'


def ready(p):
    p.wait_for_function('_writeReady')
    check(p.evaluate("['80.1.1','80.2','80.3','80.4','80.4.1','80.4.2','80.4.3','80.4.4'].includes(APP_VERSION)"))


def js(p, code):
    return p.evaluate("""async()=>{
    const q=s=>document.querySelector(s), disk=()=>JSON.parse(localStorage.getItem(SK)),
      assert=(test,why)=>{if(!test)throw Error(why)},
      dayKey=n=>addDaysKey(TODAY,n), key=(id,n=0)=>habitDoneKey(id,dayKey(n));
    """ + code + "}")


def create(p):
    # U04–10, Z12–15. Actual taps, same label, distinct IDs, undo a mark, reload.
    p.click('[data-page=settings]')
    for freq in [3, None]:
        p.click('#habit-add-btn')
        p.fill('#habit-name-input', '  🎨 <3 & чай  ')
        if freq:
            p.click('[data-f="3"]')
        else:
            p.click('#habit-goal-tog')
        p.click('#habit-save-btn')
        p.wait_for_timeout(380)
    p.click('.sh-ch')
    p.wait_for_timeout(390)
    js(p, """
    const [a,b]=S.habits;
    assert(a.id!==b.id&&a.id.length===36&&a.createdOn===TODAY&&a.name===b.name,'identity');
    assert(q('#habit-settings-list .srlbl').textContent==='🎨 <3 & чай','literal');
    assert(q('#habit-settings-list').innerText.includes('Без цілі'),'goal label');
    """)
    p.click('[data-page=today]')
    p.click('.habits-ch')
    p.locator('#habit-list-today .habit-name').first.tap()
    p.reload()
    ready(p)
    js(p, """
    const [a,b]=S.habits;
    assert(!S.shCollapsed&&!S.habitsCollapsed&&isHabitDone(a.id,TODAY)&&!isHabitDone(b.id,TODAY),'toggle/reload');
    assert(q('#habit-list-today .checked').dataset.hid===a.id,'row');
    for(const mode of ['standard','quick','full']){
      q('[data-preset='+mode+']').click();
      assert((getComputedStyle(q('#habits-card')).display==='none')===(mode==='quick'),mode);
    }
    """)
    p.locator('#habit-list-today .habit-cb').first.tap()
    p.reload()
    ready(p)
    js(p, """
    const k=key(S.habits[0].id),x=disk().habitChanges;
    assert(!disk().habitLog[k]&&x.version===1&&x.marks[k].removed&&x.marks[k].rev===2,'uncheck');
    const full=JSON.parse(JSON.stringify(await buildFullExportObj()));
    assert(full.habitChanges.marks[k].removed&&!full.habitLog[k],'full export');
    """)
    p.click('[data-page=settings]')
    p.locator('#habit-settings-list [data-edit]').first.click()
    p.fill('#habit-name-input','Скасовано')
    p.locator('#habit-ov').click(position={'x':90,'y':70})
    p.wait_for_timeout(380)
    p.locator('#habit-settings-list [data-edit]').first.click()
    js(p, """
    assert(q('#habit-name-input').value===S.habits[0].name&&S.habits[0].name!=='Скасовано','cancel');
    for(let i=1;i<=7;i++){
      q('[data-f="'+i+'"]').click();
      assert(_habitFreq===i&&document.querySelectorAll('#freq-btns .sel-pos').length===1,'frequency');
    }
    q('#habit-goal-tog').click();assert(q('#habit-freq-wrap').style.display==='none','off');
    q('#habit-goal-tog').click();assert(_habitFreq===7,'on');
    """)
    p.fill('#habit-name-input','Малювання')
    p.click('[data-f="5"]')
    p.click('#habit-save-btn')
    p.reload()
    ready(p)
    js(p, """
    const h=S.habits[0];
    assert(h.name==='Малювання'&&habitGoalAt(h,TODAY).freq===5,'effective immediately');
    const change=freq=>commitHabitChange('edit',h.id,{name:h.name,freq,hasGoal:true});
    assert(change(4)&&h.goalHistory.length===1&&habitGoalAt(h,TODAY).freq===4,'replace same day');
    assert(change(3)&&h.goalHistory.length===1,'same date once');
    """)


def archive(p):
    # U16–17, Z11, I07, B01. Legacy import, restore, cancel, erase exact ID only.
    js(p, """
    await safeImportJournal({days:{},habits:[{id:'run',name:'Біг',freq:3},{id:'run_park',name:'Парк',freq:7}],
      habitLog:{[key('run',-1)]:true,[key('run_park',-1)]:1}});
    setHabitDone('run',TODAY,true);setHabitDone('run_park',TODAY,true);
    setHabitDone('run',dayKey(-2),false);renderHabitSettings();
    """)
    p.click('[data-page=settings]')
    p.click('.sh-ch')
    p.click('[data-archive="run"]')
    js(p, """
    assert(!q('[data-hid="run"]')&&q('[data-hid="run_park"]'),'active');
    assert(!q('#habit-settings-list details').open,'collapsed archive');
    assert(S.habits[0].createdOn===null&&S.habits[0].goalHistory[0].from===null,'unknown');
    assert(readMemoryDay(S,dayKey(-1)).habits.some(h=>h.name==='Біг'),'memory');
    activeDay=dayKey(-1);renderHabitsToday();q('[data-hid="run"]').click();
    assert(isHabitDone('run',activeDay)&&!setHabitDone('run',activeDay,false),'read-only history');
    activeDay=TODAY;renderHabitsToday();
    """)
    p.reload()
    ready(p)
    p.click('[data-page=settings]')
    p.click('#habit-settings-list summary')
    p.click('[data-restore="run"]')
    js(p, """
    assert(q('[data-hid="run"].checked')&&Object.keys(S.habitLog).length===4&&S.habits[0].id==='run','restored');
    """)
    p.click('[data-archive="run"]')
    p.click('#habit-settings-list summary')
    p.click('[data-del="run"]')
    text = p.inner_text('#err-dlg-text')
    check('Біг' in text and '2' in text, text)
    p.click('#err-dlg .ob-skip')
    check(p.evaluate("S.habits.length===2"))
    p.click('[data-del="run"]')
    p.click('#err-dlg .err-danger')
    p.reload()
    ready(p)
    js(p, """
    const s=JSON.parse(JSON.stringify(await buildFullExportObj()));
    assert(s.habits.length===1&&s.habits[0].id==='run_park','definition');
    assert(Object.keys(s.habitLog).length===2&&s.habitLog[key('run_park')]&&s.habitLog[key('run_park',-1)],'prefix');
    assert(Object.keys(s.habitChanges.marks).length===1&&s.habitChanges.marks[key('run_park')],'mark metadata');
    assert(s.habitChanges.deleted[0].id==='run'&&!JSON.stringify(s).includes('Біг'),'tombstone privacy');
    """)


def failure(p):
    # F01–05. Real persistence failures across writes and later retry.
    js(p, """
    S.habits=[{id:'a',name:'A',freq:7}];S.habitLog={};markNow();refreshHabitViews();
    const old=Storage.prototype.setItem;
    function fail(){Storage.prototype.setItem=function(k,v){
      if(k===SK)throw new DOMException('No space','QuotaExceededError');return old.call(this,k,v);
    }}
    const reset=()=>{Storage.prototype.setItem=old;q('#err-dlg .ob-next')?.click()};
    const same=()=>JSON.stringify([S.habits,S.habitLog,S.habitChanges])===JSON.stringify([disk().habits,disk().habitLog,disk().habitChanges]);
    fail();q('#habit-list-today .habit-row').click();
    assert(same()&&!dirty&&!q('.habit-cb.checked')&&!S.habitLog[key('a')],'failed check');
    openHabitSheet();q('#habit-name-input').value='Новий';q('#habit-save-btn').click();
    assert(same()&&S.habits.length===1&&q('#habit-sheet.open')&&q('#habit-name-input').value==='Новий','failed create');
    closeHabitSheet();q('[data-archive="a"]').click();assert(same()&&!S.habits[0].archived,'failed archive');
    let rejected=false;try{await safeImportJournal({days:{},habits:[{id:'bad',name:'B',freq:3}]})}catch{rejected=true}
    assert(rejected&&same()&&S.habits.length===1,'failed import');
    reset();assert(markNow()&&same()&&disk().habits.length===1&&!Object.keys(disk().habitLog).length,'no phantom');
    q('[data-edit="a"]').click();q('#habit-name-input').value='Retry';fail();q('#habit-save-btn').click();
    assert(same()&&q('#habit-sheet.open')&&q('#habit-name-input').value==='Retry','edit failed');
    reset();q('#habit-save-btn').click();assert(same()&&disk().habits[0].name==='Retry','edit retry');
    setHabitDone('a',TODAY,true);fail();q('#habit-list-today .habit-row').click();
    assert(same()&&isHabitDone('a',TODAY)&&q('.habit-cb.checked'),'failed uncheck');reset();
    commitHabitChange('archive','a');fail();
    assert(!commitHabitChange('restore','a')&&same(),'restore failure');
    const pending=confirmHabitErase('a');q('#err-dlg .err-danger').click();await pending;
    assert(same()&&S.habits[0].archived&&S.habitChanges.deleted.length===0,'failed erase');
    reset();assert(commitHabitChange('restore','a')&&same(),'restore retry');
    day().gratitude=['draft','',''];mark();fail();
    assert(!setHabitDone('a',TODAY,false)&&dirty&&day().gratitude[0]==='draft','preserve draft');
    reset();assert(flushAutosave()&&disk().days[TODAY].gratitude[0]==='draft'&&isHabitDone('a',TODAY),'flush');
    """)


def import_wipe(p):
    # I13–16. Actual file input, check all 3 screens without reloading.
    p.click('[data-page=settings]')
    p.click('.sh-ch')
    data = {'days':{},'habits':[{'name':'Уроки гітари','id':'gtr','freq':4}],'habitLog':{'gtr_2024-03-29':1}}
    p.set_input_files('#import-file',{'name':'journal.json','mimeType':'application/json','buffer':json.dumps(data).encode()})
    p.wait_for_function("document.querySelector('#habit-settings-list').textContent.includes('Уроки гітари')")
    js(p, """
    for(const id of ['#habit-list-today','#habit-dash-inner'])assert(q(id).textContent.includes('Уроки гітари'),id);
    """)
    p.reload()
    ready(p)
    js(p, """
    assert(q('#habit-settings-list').textContent.includes('Уроки гітари'),'reload');
    setHabitDone('gtr',TODAY,true);openHabitSheet('gtr');
    const before=JSON.stringify(S.habitChanges),bak=await wipeAllData({undoable:true});
    renderAfterWipe();
    assert(!q('#habit-name-input').value&&!q('#habit-sheet.open')&&_editHabitId===null,'sheet reset');
    assert(!disk().habitChanges&&!disk().habits.length&&!Object.keys(disk().habitLog).length,'disk wiped');
    for(const id of ['#habit-settings-list','#habit-list-today','#habit-dash-inner'])
      assert(!q(id).textContent.includes('Уроки гітари'),id+' cleared');
    assert(q('#habits-card').style.display==='none','hidden');
    await undoWipe(bak);renderAfterWipe();
    assert(JSON.stringify(disk().habitChanges)===before&&q('[data-hid="gtr"].checked'),'undo');
    for(const id of ['#habit-settings-list','#habit-list-today','#habit-dash-inner'])
      assert(q(id).textContent.includes('Уроки гітари'),id+' restored');
    """)


def guards(p):
    js(p, """
    const s=Object.freeze({habitLog:Object.freeze({'a_b_2024-02-29':true,'z_2024-02-29':1,
      'a_2024-02-29':0,'off_2024-02-29':false,'x_2024-02-29':'false','a_b_2023-02-29':1,'_2024-02-29':1})});
    const rows=readHabitIndex(s);
    assert(rows.size===1&&rows.get('2024-02-29').join()==='a_b,z','valid dates and flags');
    assert(readInsightDay(s,'2024-02-29',TODAY).habits.markedIds.join()==='a_b,z','direct reader');
    S.habits=[{name:'Walk',freq:7,id:'a'}];S.habitLog={};markNow();renderHabitsToday();
    for(const k of ['2024-02-30','',dayKey(1)])assert(!setHabitDone('a',k,true),'invalid date');
    assert(!setHabitDone('bad',TODAY,true),'unknown id');
    _importBusy=true;assert(!setHabitDone('a',TODAY,true),'import');_importBusy=false;
    const stale=q('#habit-list-today .habit-row');activeDay=dayKey(-1);stale.click();
    assert(!Object.keys(S.habitLog).length,'stale date');
    renderHabitsToday();q('#habit-list-today .habit-row').click();
    assert(isHabitDone('a',activeDay)&&!isHabitDone('a',TODAY),'right day');
    """)
    # Z05–06. Real Web Lock, second tab and handoff after closing the first.
    second=p.context.new_page()
    second.set_default_timeout(7000)
    second.goto(URL)
    second.wait_for_function('_writeBlocked||_writeReady')
    check(second.evaluate("_writeBlocked&&!_writeReady&&!setHabitDone('a',TODAY,true)"))
    p.close()
    second.reload()
    ready(second)
    check(second.evaluate("Object.keys(S.habitLog).length===1&&setHabitDone('a',TODAY,true)"))
    second.close()


def equal(p):
    # Z09. 6 vs 6, for both types, plus the next eligible candidate.
    js(p, """
    const s={days:{},habits:[{id:'a',name:'Біг'}],habitLog:{}};
    for(let i=0;i<14;i++){
      const d=dayKey(-i);s.days[d]={dayRatings:[6],status:i%2?'work':'home'};
      if(i%2)s.habitLog[key('a',-i)]=1;
    }
    const model=readInsightOverview(s,'week',TODAY,TODAY),ev=readInsightCandidates(s,'week',TODAY,TODAY);
    for(const type of ['habit','status']){
      const c=ev.candidates.find(x=>x.type===type);
      assert(c.level>=2&&c.A.mean===6&&c.B.mean===6&&c.delta===0,'equal '+type);
      const next={...c,id:'b',level:2,delta:-1};
      const card=selectMoodCards(model,{candidates:[c,{...c,delta:null},{...c,delta:NaN},next]}).find(x=>x.type==='association');
      assert(card?.evidence===next,'next '+type);
    }
    assert(!selectMoodCards(model,ev).some(x=>x.type==='association'),'no false direction');
    for(const lang of ['uk','en']){
      const html=renderMoodCards(model,s,lang);
      assert(!/нижчою|вищою|higher|lower|Біг/.test(html),'render '+lang);
    }
    """)


def history(p):
    p.set_viewport_size({'width':320,'height':650})
    js(p, """
    S.settings.lang='en';applyTheme(true);applyI18n();
    S.habits=[{id:'a',name:'Morning walk',freq:7}];S.habitLog={};markNow();
    commitHabitChange('edit','a',{name:'Walk',freq:2,hasGoal:true});
    setHabitDone('a',dayKey(-1),true);
    assert(readMemoryDay(S,dayKey(-1)).habits[0].freq===7,'no future goal in memory');
    setHabitDone('a',dayKey(-1),false);
    setHabitDone('a',TODAY,true);setHabitDone('a',TODAY,false);
    commitHabitChange('archive','a');
    assert(!q('#habit-list-today').textContent&&q('#habits-card').style.display==='none','last archived');
    q('[data-page=settings]').click();q('.sh-ch').click();q('#habit-settings-list summary').click();
    assert(q('#habit-settings-list summary').textContent==='Archive (1)','en archive');
    """)
    p.wait_for_timeout(450)
    check(p.locator('#habit-settings-list').evaluate('e=>e.scrollWidth<=e.clientWidth'))
    p.click('[data-del="a"]')
    check('Walk' in p.inner_text('#err-dlg-text') and 'Days marked — 0' in p.inner_text('#err-dlg-text'))
    p.click('#err-dlg .ob-skip')
    p.reload()
    ready(p)
    js(p, """
    const full=JSON.parse(JSON.stringify(await buildFullExportObj()));
    assert(full.habits[0].archived&&full.habits[0].goalHistory.length===2&&full.habitChanges.marks[key('a')].removed,'metadata export');
    assert(full.habits[0].createdOn===null&&full.habits[0].archiveHistory[0].on===TODAY,'dates');
    assert(!q('#habit-list-today').textContent,'hidden after reload');
    """)


def offline(p):
    js(p, """
    S.habits=[{id:'a',name:'Offline',freq:7}];S.habitLog={};markNow();setHabitDone('a',TODAY,true);
    await navigator.serviceWorker.ready;
    assert((await caches.keys()).includes('journal-pwa-v'+APP_VERSION),'cache');
    """)
    p.wait_for_function('!!navigator.serviceWorker.controller')
    ctx=p.context
    # Run last. WebKit's offline emulation can abort before service worker dispatch.
    # Take the actual HTTP origin down in both engines, also emulate offline in Chromium.
    server.shutdown()
    server.server_close()
    if engine=='chromium':
        ctx.set_offline(True)
    with socket.socket() as probe:
        check(probe.connect_ex(server.server_address)!=0, 'origin still accessible')
    js(p, """
    assert(setHabitDone('a',TODAY,false)&&setHabitDone('a',TODAY,true),'offline edits');
    """)
    p.close()
    page=ctx.new_page()
    page.on('pageerror',lambda e: errors.append(str(e)))
    page.goto(URL,timeout=9000)
    ready(page)
    check(page.evaluate("isHabitDone('a',TODAY)&&!!document.querySelector('#habit-list-today .checked')&&S.habitChanges.marks[habitDoneKey('a',TODAY)].rev===3"))
    page.close()


def week(p):
    p.clock.set_fixed_time(datetime.datetime.fromisoformat('2024-04-04T10:00:00+03:00'))
    p.reload()
    ready(p)
    js(p, """
    S.habits=[{id:'a',name:'Walk',freq:7,hasGoal:true},{id:'b',name:'Daily',freq:7,hasGoal:true},{id:'c',name:'Run',freq:3,hasGoal:true}];
    S.habitLog={[key('a',-3)]:1,[key('a',-1)]:1,[key('a',-4)]:1,[key('b')]:1};
    markNow();refreshHabitViews();
    openHabitSheet('a');q('#habit-goal-tog').click();q('#habit-save-btn').click();
    assert(q('.habit-freq').textContent==='Без цілі'&&q('#habit-settings-list .srsub').textContent==='Без цілі','immediate');
    """)
    p.reload()
    ready(p)
    for width in (320,390,430):
        p.set_viewport_size({'width':width,'height':840})
        js(p, """
        assert(!habitGoalAt(S.habits[0],TODAY).hasGoal&&habitGoalAt(S.habits[0],dayKey(-1)).hasGoal,'history');
        const el=document.createElement('div');document.body.append(el);el.style.width=(innerWidth-74)+'px';
        for(const dark of [true,false]){
          applyTheme(dark);S.settings.lang=dark?'en':'uk';renderHabitDash(el);
          const rows=[...el.querySelectorAll('.habit-week-row')];
          assert(rows.length===3&&rows.every(r=>r.querySelectorAll('.hwdot').length===7&&r.scrollWidth<=r.clientWidth),'row layout');
          assert(rows[0].querySelectorAll('.done').length===2&&rows[1].querySelector('.current.done')&&rows[2].querySelectorAll('.future').length===3,'week');
          const center=e=>e.getBoundingClientRect().x+e.getBoundingClientRect().width/2;
          const header=el.querySelector('.habit-week-head');
          assert([...rows[0].querySelectorAll('.hwdot')].every((dot,i)=>Math.abs(center(dot)-center(header.children[i+1]))<1),'day alignment');
          const dot=rows[0].querySelector('.done');
          assert(getComputedStyle(dot).backgroundColor===(dark?'rgb(79, 152, 163)':'rgb(163, 78, 51)'),'palette');
        }
        el.remove();
        """)


cases=[create,archive,failure,import_wipe,guards,equal,history,week,offline]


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
            locale='uk-UA',timezone_id='Europe/Kyiv',service_workers='allow' if case==offline else 'block')
        ctx.route('**/*',lambda r:r.continue_() if r.request.url.startswith(URL) else r.abort())
        p = ctx.new_page()
        p.set_default_timeout(5500)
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
