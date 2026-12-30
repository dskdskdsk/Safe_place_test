"""Archive regressions, local repair and strict imports. Run with optional --webkit."""
from pathlib import Path
src=Path(__file__).with_name('habits800.py').read_text()
exec(src[:src.index('def create(p):')],globals())


def period_archive(p):
    data=js(p, """
    const id='walk';
    assert(commitHabitChange('create',id,{name:'Прогулянка',freq:7,hasGoal:true}),'create');
    assert(setHabitDone(id,TODAY,true)&&commitHabitChange('archive',id),'archive');
    const part=await buildPeriodExportObj(TODAY,TODAY);
    assert(!('at' in part.habits[0].archiveHistory[0]),'calendar dates only in period');
    assert(commitHabitChange('restore',id),'restore');
    return JSON.stringify(part);
    """)
    p.click('[data-page=settings]')
    p.evaluate("data=>window.part=data",data)
    p.set_input_files('#import-file',{'name':'period.json','mimeType':'application/json','buffer':data.encode()})
    p.locator('[data-kind=habit-conflict]').get_by_text('Взяти з копії').click()
    p.locator('#err-dlg .ob-next').click()
    p.wait_for_function("!document.getElementById('import-file').disabled && !_importBusy")
    js(p, """
    const h=S.habits[0],widget=document.createElement('div'),ins=document.createElement('div');
    assert(habitArchiveAt(h,TODAY)&&!habitArchiveAt(h,dayKey(1)),'period remains bounded');
    assert(!q('#habit-list-today button')&&q('[data-restore="walk"]')&&!q('[data-archive="walk"]'),'settings and Today');
    assert(!commitHabitChange('archive',h.id)&&!setHabitDone(h.id,TODAY,false),'reject stale taps');
    insPeriod='week';renderHabitDash(widget);renderInsHabits(ins);
    assert([widget,ins].every(el=>el.querySelector('.habit-week-count').firstChild.textContent==='1 день'),'counts only');
    const part=JSON.parse(window.part);
    assert(!planHabitImport(S,part).conflicts.length,'idempotent');
    assert(commitHabitChange('restore',h.id)&&commitHabitChange('archive',h.id),'explicit override');
    assert(h.archiveHistory.map(s=>s.archived).join()==='true,false,true','preserve same-day order');
    assert(habitArchiveAt(h,dayKey(1))&&isHabitDone(h.id,TODAY),'override survives midnight');
    """)
    p.reload()
    ready(p)
    js(p,"assert(habitArchiveNow(S.habits[0],TODAY)&&isHabitDone('walk',TODAY),'reload');validateJournal(await buildFullExportObj());")


def westbound(p):
    p.clock.set_fixed_time(datetime.datetime.fromisoformat('2026-10-10T21:15:00+00:00'))
    p.reload()
    ready(p)
    js(p, """
    assert(TODAY==='2026-10-11'&&commitHabitChange('create','h',{name:'Walk',freq:7,hasGoal:true}),'Kyiv');
    assert(setHabitDone('h',TODAY,true)&&commitHabitChange('archive','h'),'archive');
    """)
    ctx=browser.new_context(timezone_id='Europe/London',storage_state=p.context.storage_state(),service_workers='block')
    try:
        london=ctx.new_page()
        london.clock.set_fixed_time(datetime.datetime.fromisoformat('2026-10-10T22:15:00+00:00'))
        london.goto(URL)
        ready(london)
        js(london, """
        assert(TODAY==='2026-10-10'&&q('[data-restore="h"]')&&!q('#habit-list-today button'),'real tap remains in effect');
        q('[data-restore="h"]').click();
        assert(!habitArchiveNow(S.habits[0],TODAY)&&q('#habit-list-today button'),'restored');
        """)
        london.clock.set_fixed_time(datetime.datetime.fromisoformat('2026-10-11T00:15:00+00:00'))
        london.reload()
        ready(london)
        js(london,"assert(TODAY==='2026-10-11'&&q('[data-hid=h].checked')&&!S.habits[0].archived,'no re-archive at midnight')")
    finally:
        ctx.close()


def repair(p):
    raw=js(p, """
    const a=TODAY,b=dayKey(1);
    addSummaryEntry('OTHER TEXT');
    await _photoPut('keep','IMAGE_BYTES');day().photoIds=['keep'];
    for(const id of ['period','zone','other']){
      assert(commitHabitChange('create',id,{name:id,freq:7,hasGoal:true})&&setHabitDone(id,a,true),'seed');
    }
    const original=disk(),[period,zone]=original.habits;
    const event=(on,archived)=>({on,archived});
    Object.assign(period,{archived:true,archiveHistory:[event(a,true),event(b,false),event(a,true)]});
    Object.assign(zone,{archived:false,archiveHistory:[event(b,true),event(a,false)]});
    const before=localStorage.getItem(SK);
    let rejected=false;
    try{await safeImportJournal(original)}catch(e){rejected=e.code==='habit_invalid'}
    assert(rejected&&localStorage.getItem(SK)===before,'strict file import');
    for(const bad of [[event(dayKey(6),true),event(a,false)],[event(b,false),event(a,false)],
                      [event('2024-02-31',true),event(a,false)]]){
      const ambiguous=structuredClone(original);ambiguous.habits[1].archiveHistory=bad;
      let refused=false;try{readStoredJournal(JSON.stringify(ambiguous))}catch{refused=true}
      assert(refused,'ambiguous input remains blocked');
    }
    const raw=JSON.stringify(original);localStorage.setItem(SK,raw);return raw;
    """)
    p.reload()
    ready(p)
    js(p, """
    const [period,zone,other]=S.habits;
    assert(habitArchiveRepaired&&period.archived&&!zone.archived&&!other.archived,'local repair');
    assert(day().summary.includes('OTHER TEXT')&&day().photoIds[0]==='keep'&&(await _photoGet(['keep']))[0]==='IMAGE_BYTES','unrelated data');
    assert(Object.keys(S.habitLog).length===3&&disk().habits.length===3,'marks');
    validateJournal(disk());validateJournal(await buildFullExportObj());
    """)
    p.click('[data-page=settings]')
    with p.expect_download() as download:
        p.locator('#habit-settings-notice button').click()
    check(Path(download.value.path()).read_text()==raw,'exact original')
    p.reload()
    ready(p)
    js(p, """
    assert(!habitArchiveRepaired&&q('#habit-settings-notice').hidden,'repair saved once');
    assert(setHabitDone('other',TODAY,false)&&S.habits[0].archived&&!S.habits[1].archived,'can write');
    """)


cases=[period_archive,westbound,repair]
runner=Path(__file__).with_name('habits802.py').read_text()
runner=runner[runner.index('with sync_playwright() as pw:'):]
exec(runner.replace('p.clock.install(time=', 'p.clock.set_fixed_time(').replace('5500','30000'),globals())
