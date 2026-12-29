"""80.1 · habit backup and merge acceptance. Run with optional --webkit and case names."""
from pathlib import Path
import sys, datetime, socket, zipfile

src = Path(__file__).with_name('habits800.py').read_text()
exec(src[:src.index('def create(p):')],globals())


def detached(p):
    js(p, """
    S.habits=[{id:'a',name:'Walk',freq:3}];S.habitLog={};setHabitDone('a',TODAY,true);
    const saved=await buildFullExportObj();
    setHabitDone('a',TODAY,false);
    assert(saved.habitLog[key('a')]&&!saved.habitChanges.marks[key('a')].removed,'B02 snapshot');
    """)


def stale(p):
    js(p, """
    S.habits=[{id:'a',name:'Walk',freq:3}];S.habitLog={};setHabitDone('a',TODAY,true);
    const saved=structuredClone(await buildFullExportObj());
    setHabitDone('a',TODAY,false);await safeImportJournal(saved);
    assert(!isHabitDone('a',TODAY)&&disk().habitChanges.marks[key('a')].removed,'I02 uncheck resurrected');
    """)


def strict(p):
    js(p, """
    const h={id:'a',name:'Walk',freq:3};
    for(const fields of [{habits:[h,h]},{habits:[{...h,name:'  '}]},{habits:[{id:'a'}]},
       {habits:[{...h,hasGoal:'false'}]},{habitLog:{'a_2024-02-30':1}},{habitLog:{[key('a')]:'false'}}]){
      let failed=false;try{validateJournal({days:{},...fields})}catch{failed=true}
      assert(failed,'I09 invalid '+JSON.stringify(fields));
    }
    """)




def validation(p):
    js(p, """
    const h={id:'a_b',name:'Walk',freq:3},k=key('a_b'),rev={rev:2,updatedAt:10};
    const changes={version:1,marks:{},deleted:[]};
    for(const field of [{id:4},{id:' '},{name:null},{freq:0},{freq:8},{freq:1.5},{freq:'1'},
       {archived:0},{createdOn:'2024-02-30'},{goalHistory:[]},{archiveHistory:[{on:'bad'}]},
       {rev:0},{...rev,changeId:'broken'},{...rev,updatedAt:-10},
       {goalHistory:[{from:null,freq:4,hasGoal:true}]}]){
      let error=false;try{validateJournal({days:{},habits:[{...h,...field}]})}catch{error=true}
      assert(error,JSON.stringify(field));
    }
    for(const fields of [{habitLog:[]},{habitChanges:{...changes,version:2}},
        {habitChanges:{...changes,deleted:[{...rev,id:h.id}]}},
        {habitChanges:{...changes,marks:{[k]:{...rev,removed:false}}}},
        {habitLog:{[k]:true},habitChanges:{...changes,marks:{[k]:{...rev,removed:true}}}},
        {_periodExport:true,_periodFrom:dayKey(-5),_periodTo:dayKey(-1),habitLog:{[k]:1}},
        {_periodExport:true,_periodFrom:dayKey(-5),_periodTo:TODAY,habitChanges:{...changes,deleted:[{...rev,id:'other'}]}}]){
      let error=false;try{validateJournal({days:{},habits:[h],...fields})}catch{error=true}
      assert(error,JSON.stringify(fields));
    }
    const original={days:{[TODAY]:{habits:{a_b:true}}},habits:[h],habitLog:{[key('a_b',-1)]:true,[key('a_b',-2)]:false,[key('a_b',-3)]:0}};
    const first=normalizeHabitData(original);
    assert(JSON.stringify(first)===JSON.stringify(normalizeHabitData(first))&&!('hasGoal' in h),'idempotence');
    await safeImportJournal(original);
    assert(!isHabitDone(h.id,TODAY)&&isHabitDone(h.id,dayKey(-1))&&S.habits[0].hasGoal,'I12 legacy');
    assert(S.days[TODAY].habits.a_b&&!isHabitDone(h.id,dayKey(-2)),'old field isolated');
    const before=localStorage.getItem(SK);
    let rejected=false;try{await safeImportJournal({days:{},habits:[h,h]})}catch{rejected=true}
    assert(rejected&&localStorage.getItem(SK)===before,'duplicate atomic');
    const lost={days:{},habitLog:{[key('secret_key')]:1}};
    const result=await safeImportJournal(lost);
    assert(result.habitCounts.unnamed===1&&disk().habitLog[key('secret_key')]===1,'orphan kept');
    assert(readMemoryDay(S,TODAY).habits[0].name==='Звичка без назви','no leaked id');
    const local=readStoredJournal(JSON.stringify({days:{},habits:[{id:'a',name:'Old'}]}));
    assert(!local.habits[0].hasGoal,'old installation');
    """)
    p.reload()
    ready(p)
    check(p.evaluate("isHabitDone('secret_key',TODAY)&&!document.querySelector('#habit-settings-notice').hidden&&document.querySelector('#habit-settings-notice').textContent.includes(t('habit_missing'))"))
    original=p.evaluate("""()=>{const raw=JSON.stringify({days:{},habits:[{name:'bad',id:'a',freq:9}]});localStorage.setItem(SK,raw);return raw}""")
    p.reload()
    p.wait_for_selector('#err-dlg')
    check(p.evaluate("()=>_storageBlocked&&!persist()&&localStorage.getItem(SK)") == original,'damaged original overwritten')


def order(p):
    js(p, """
    const id='same',k=key(id),y=key(id,-1);
    commitHabitChange('create',id,{name:'Old',freq:3,hasGoal:true});
    setHabitDone(id,TODAY,true);
    S.habits[0].createdOn=S.habits[0].goalHistory[0].from=dayKey(-4);
    const a=await buildFullExportObj();
    commitHabitChange('edit',id,{name:'New',freq:4,hasGoal:true});
    commitHabitChange('archive',id);
    setHabitDone('other',TODAY,true);
    commitHabitChange('restore',id);
    setHabitDone(id,TODAY,false);setHabitDone(id,dayKey(-1),true);
    const b=await buildFullExportObj(),before=JSON.stringify([a,b]);
    for(const [local,other] of [[a,b],[b,a]]){
      const plan=planHabitImport(local,other);
      assert(!plan.conflicts.length&&plan.data.habits[0].name==='New'&&plan.data.habits[0].goalHistory.length===2,'I04 ancestry');
      assert(plan.data.habitLog[y]&&!plan.data.habitLog[k]&&plan.data.habitChanges.marks[k].removed,'bidirectional dates');
    }
    assert(JSON.stringify([a,b])===before,'pure planner');
    const fork=structuredClone(b);
    fork.habits[0].name='Different';fork.habits[0].updatedAt+=1000;
    assert(planHabitImport(b,fork).conflicts[0].kind==='definition','equal rev');
    fork.habits[0].rev+=2;fork.habits[0].ancestors=[];
    assert(planHabitImport(b,fork).conflicts.length===1,'counter alone');
    const shifted=structuredClone(b);
    shifted.habitChanges.marks[k].removed=false;shifted.habitLog[k]=1;
    assert(planHabitImport(b,shifted).conflicts[0].kind==='dates','date conflict');
    const more=structuredClone(a);more.habits[0].id='second';more.habits[0].name='New';
    more.habitChanges.marks={};more.habitLog={};
    await safeImportJournal(more);assert(S.habits.length===2,'same label');
    const zip=new JSZip();zip.file('voice/manifest.json',JSON.stringify({entries:[]}));
    const voiceOnly=await safeImportJournal({days:{},habits:[{id:'third',name:'Ignored',freq:3}],habitLog:{[k]:1}},zip,true);
    assert(S.habits.length===2&&!S.habitLog[k]&&!voiceOnly.habitCounts,'voice only');
    """)


def period(p):
    js(p, """
    const id='a_b',from=dayKey(-4),to=dayKey(-1);
    S.days={};S.habits=[{id,name:'Included',freq:5,hasGoal:true,createdOn:dayKey(-60),archived:false,
      goalHistory:[{from:dayKey(-60),freq:2,hasGoal:true},{from:dayKey(-3),freq:3,hasGoal:true},{from:dayKey(7),freq:5,hasGoal:true}],
      archiveHistory:[{on:dayKey(-9),archived:true},{on:dayKey(-2),archived:false}]},
      {id:'other',name:'PRIVATE',freq:7,hasGoal:true}];
    S.habitLog={};setHabitDone(id,from,true);setHabitDone(id,to,true);setHabitDone(id,dayKey(-2),false);
    setHabitDone('other',TODAY,true);setHabitDone('other',dayKey(-9),false);
    S.habitChanges.deleted=[{id:'ERASED',rev:1,updatedAt:20}];
    const part=await buildPeriodExportObj(from,to), h=part.habits[0],txt=JSON.stringify(part);
    assert(h.goalHistory.length===2&&h.goalHistory[0].freq===2&&h.freq===3&&h.archiveInitial&&h.archiveHistory.length===1,'clipping');
    for(const value of ['PRIVATE','ERASED',dayKey(-60),dayKey(-9),dayKey(7),key('other')])assert(!txt.includes(value),'period leak '+value);
    assert(!Object.keys(part.days).length&&Object.keys(part.habitLog).length===2&&part.habitChanges.marks[key(id,-2)].removed,'endpoints + removal');
    assert(!planHabitImport(S,part).conflicts.length,'own period');
    const local={habits:[{id,name:h.name,freq:7,hasGoal:true}],habitLog:{[key(id,-8)]:1,[key(id)]:1}};
    const decision=new Map([[id,{action:'incoming'}]]);
    const merged=planHabitImport(local,part,decision).data,m=merged.habits[0];
    normalizeHabitData(merged);
    assert([habitGoalAt(m,dayKey(-5)).freq,habitGoalAt(m,from).freq,habitGoalAt(m,to).freq,habitGoalAt(m,TODAY).freq].join()==='7,2,3,7','window goals');
    assert(merged.habitLog[key(id,-8)]&&merged.habitLog[key(id)]&&merged.habitLog[key(id,-1)],'outside marks');
    assert(!planHabitImport(merged,part).conflicts.length,'period repeat');
    """)
    for offset,removed in [(-4,False),(-2,True)]:
        day=p.evaluate('n=>addDaysKey(TODAY,n)',offset)
        with p.expect_download(timeout=10000) as download:
            p.evaluate("""date=>{for(const id of ['from','to'])document.querySelector('#export-period-'+id).value=date;
                document.querySelector('#export-period-btn').click()}""",day)
        payload=Path(download.value.path()).read_bytes()
        with zipfile.ZipFile(io.BytesIO(payload)) as z:
            check(len(z.namelist())==1)
            part=json.loads(z.read(z.namelist()[0]))
        k='a_b_'+day
        check(not part['days'] and (k in part['habitLog'])!=removed and part['habitChanges']['marks'][k]['removed']==removed)


def conflicts(p):
    # Real UI, 320px, cancellation, local-only receipt, two active or archived trees.
    p.set_viewport_size({'width':320,'height':650})
    js(p, """
    S.habits=[{id:'run',name:'Біг',freq:7,hasGoal:true}];S.habitLog={[key('run',-3)]:1};markNow();
    window.otherCopy={days:{},habits:[{id:'run',name:'Плавання',freq:3,archived:true,
       goalHistory:[{from:null,freq:3,hasGoal:true}],archiveHistory:[{on:TODAY,archived:true}]}],
       habitLog:{[key('run')]:1},habitChanges:{version:1,deleted:[],marks:{[key('run',-1)]:{rev:2,updatedAt:20,removed:true}}}};
    """)
    payload=p.evaluate('JSON.stringify(otherCopy)').encode()
    file={'name':'test.json','mimeType':'application/json','buffer':payload}
    before=p.evaluate('localStorage.getItem(SK)')
    p.set_input_files('#import-file',file)
    dlg=p.locator('[data-kind=habit-conflict]')
    dlg.wait_for()
    check(dlg.evaluate('el=>el.scrollWidth<=el.clientWidth'))
    check('Плавання' in dlg.inner_text() and 'Біг' in dlg.inner_text())
    dlg.get_by_text('Скасувати імпорт').click()
    p.wait_for_function('!_importBusy')
    check(p.evaluate('localStorage.getItem(SK)')==before)
    p.set_input_files('#import-file',file)
    dlg.get_by_text('Зберегти обидві').click()
    p.locator('#err-dlg .ob-next').click()
    p.wait_for_function('!_importBusy')
    target=js(p, """
    const h=S.habits[1];assert(h.id!=='run'&&h.archived&&h.goalHistory.length===1&&h.archiveHistory.length===1,'remapped');
    assert(isHabitDone(h.id,TODAY)&&!isHabitDone('run',TODAY)&&isHabitDone('run',dayKey(-3)),'no cross-link');
    assert(S.habitChanges.marks[key(h.id,-1)].removed&&!S.habitChanges.marks[key('run',-1)],'moved removal');
    assert(!(await buildFullExportObj()).habitImportChoices,'receipt privacy');
    return h.id;
    """)
    p.reload()
    ready(p)
    p.set_input_files('#import-file',file)
    p.wait_for_function("!document.getElementById('import-file').disabled")
    check(p.evaluate("S.habits.length===2&&S.habits[1].id")==target)


def deletion(p):
    js(p, """
    const h={id:'run',name:'Run',freq:3},past=key(h.id,-1);
    S.settings.lang='en';S.habits=[h];S.habitLog={[past]:1};markNow();
    window.backup=await buildFullExportObj();
    commitHabitChange('archive',h.id);
    const pending=confirmHabitErase(h.id);q('#err-dlg .err-danger').click();await pending;
    window.erased=await buildFullExportObj();
    window.job=safeImportJournal(backup);
    """)
    dlg=p.locator('[data-kind=habit-conflict]')
    dlg.get_by_text('Keep deleted').click()
    js(p, """
    await job;await safeImportJournal(backup);
    assert(!S.habits.length&&!Object.keys(S.habitLog).length&&S.habitChanges.deleted.length===1,'no resurrection');
    backup.habitLog[key('run')]=1;
    window.job=safeImportJournal(backup);
    """)
    dlg.get_by_text('Restore',exact=True).click()
    js(p, """
    await job;assert(S.habits.length===1&&S.habitChanges.deleted.length===0&&isHabitDone('run',TODAY),'explicit restore');
    window.job=safeImportJournal(erased);
    """)
    dlg.locator('.err-danger').click()
    js(p, """
    await job;await safeImportJournal(erased);
    assert(!disk().habits.length&&!Object.keys(S.habitLog).length&&S.habitChanges.deleted.length===1,'confirmed delete');
    """)




def files(p):
    # Old and current full/period JSON and ZIP, both empty and populated profiles.
    js(p, """
    const id='run_park';S.days={};
    commitHabitChange('create',id,{name:'Walk',freq:3,hasGoal:true});
    setHabitDone(id,TODAY,true);setHabitDone(id,dayKey(-1),false);
    commitHabitChange('edit',id,{name:'Walk',freq:7,hasGoal:true});
    commitHabitChange('archive',id);
    const full=await buildFullExportObj(),part=await buildPeriodExportObj(dayKey(-1),TODAY);
    const old={days:{},habits:[{id,name:'Walk',freq:3}],habitLog:{[key(id)]:true}};
    const v80=structuredClone(full);
    for(const entity of [...v80.habits,...Object.values(v80.habitChanges.marks)]){
      delete entity.changeId;delete entity.ancestors;
    }
    const delivered=async obj=>{
      const packed=await buildCombinedZip(obj,'journal.json');
      const zip=await JSZip.loadAsync(packed.zipBlob);
      const unpacked=JSON.parse(await zip.file('journal.json').async('string'));
      assert(JSON.stringify(unpacked.habits)===JSON.stringify(obj.habits),'definition ZIP');
      assert(JSON.stringify(unpacked.habitChanges)===JSON.stringify(obj.habitChanges),'metadata ZIP');
      return {unpacked,zip};
    };
    for(const obj of [old,v80,full,part]){
      const {unpacked,zip}=await delivered(obj);
      for(const firstZip of [true,false]){
        S.habits=[];S.habitLog={};delete S.habitChanges;markNow();
        if(firstZip)await safeImportJournal(unpacked,zip);else await safeImportJournal(JSON.parse(JSON.stringify(obj)));
        const state=()=>JSON.stringify([S.habits,S.habitLog,S.habitChanges]),once=state();
        assert(S.habits.length===1&&isHabitDone(id,TODAY),'first');
        if(obj!==old){
          assert(S.habits[0].archived&&S.habitChanges.marks[key(id,-1)].removed,'removed');
          assert(S.habits[0].goalHistory.length===1&&S.habits[0].goalHistory[0].freq===7,'history');
        }
        if(firstZip)await safeImportJournal(obj);else await safeImportJournal(unpacked,zip);
        assert(state()===once,'same copy twice');
      }
    }
    """)
    p.reload()
    ready(p)
    check(p.evaluate("S.habits[0].archived&&isHabitDone('run_park',TODAY)&&!!S.habitChanges.marks['run_park_2024-03-31'].removed"))


def atomic(p):
    js(p, """
    S.habits=[{id:'a',name:'Run',freq:3,hasGoal:true}];S.habitLog={};markNow();
    window.imp={days:{[dayKey(-4)]:{photoIds:['pic'],events:['Archive']}},photoData:{pic:'data:image/png;base64,AAA='},
      habits:[{id:'a',name:'Swim',freq:7}],habitLog:{[key('a')]:1}};
    window.before=localStorage.getItem(SK);window.keysBefore=JSON.stringify(await _mediaKeys());
    window.start=()=>{window.job=safeImportJournal(imp).then(()=>false,()=>true)};start();
    """)
    dlg=p.locator('[data-kind=habit-conflict]')
    dlg.wait_for()
    p.evaluate("S.days[TODAY].summary='intervening edit'")
    dlg.get_by_text('Зберегти обидві').click()
    js(p, """
    assert(await job&&S.days[TODAY].summary==='intervening edit'&&localStorage.getItem(SK)===before,'intervening edit');
    assert(JSON.stringify(await _mediaKeys())===keysBefore,'media unchanged');
    window.oldSet=Storage.prototype.setItem;
    Storage.prototype.setItem=function(k,v){
      if(k===SK)throw new DOMException('Full','QuotaExceededError');return oldSet.call(this,k,v);
    };
    start();
    """)
    dlg.get_by_text('Зберегти обидві').click()
    js(p, """
    assert(await job,'quota');Storage.prototype.setItem=oldSet;
    assert(S.habits.length===1&&!S.habitImportChoices&&!isHabitDone('a',TODAY)&&localStorage.getItem(SK)===before,'F04 rollback');
    assert(JSON.stringify(await _mediaKeys())===keysBefore&&!localStorage.getItem(PENDING_IMPORT_KEY),'media rollback');
    q('#err-dlg .ob-next')?.click();start();
    """)
    dlg.wait_for()
    p.evaluate("localStorage.setItem(SK,JSON.stringify({...S,external:true}))")
    dlg.get_by_text('Взяти з копії').click()
    js(p, """
    assert(await job&&disk().external&&disk().habits.length===1,'concurrent disk change');
    assert(JSON.stringify(await _mediaKeys())===keysBefore,'nothing staged');
    """)


def mark_choices(p):
    js(p, """
    const h={id:'a',name:'Walk',freq:3,hasGoal:true};
    S.habits=[h];S.habitLog={[key('a')]:1};
    S.habitChanges={version:1,deleted:[],marks:{[key('a')]:{rev:2,removed:false,updatedAt:10}}};
    markNow();
    window.incoming={days:{},habits:[h],habitLog:{[key('a',-3)]:true},
      habitChanges:{version:1,deleted:[],marks:{[key('a')]:{rev:2,removed:true,updatedAt:20}}}};
    window.job=safeImportJournal(incoming);
    """)
    dlg=p.locator('[data-kind=habit-conflict]')
    dlg.get_by_text('Залишити свої').click()
    js(p, """
    await job;await safeImportJournal(incoming);
    assert(isHabitDone('a',TODAY)&&isHabitDone('a',dayKey(-3)),'non-conflicting day');
    incoming.habitLog[key('a',-2)]=true;window.job=safeImportJournal(incoming);
    """)
    dlg.get_by_text('Взяти з копії').click()
    js(p, """
    await job;assert(!isHabitDone('a',TODAY)&&disk().habitChanges.marks[key('a')].removed,'accepted removal');
    assert(isHabitDone('a',dayKey(-3))&&isHabitDone('a',dayKey(-2)),'earlier days');
    """)


def asynchronous(p):
    js(p, """
    const oldGet=_photoGet;
    S.habits=[{id:'a',name:'Initial',freq:3}];S.habitLog={};day().photoIds=['p'];markNow();
    let release;_photoGet=()=>new Promise(r=>release=r);
    const pending=buildFullExportObj();
    S.days[TODAY].summary='Later';S.habits[0].name='Later';setHabitDone('a',TODAY,true);
    release([]);const full=await pending;
    assert(!full.days[TODAY].summary&&full.habits[0].name==='Initial'&&!full.habitLog[key('a')],'snapshot before I/O');
    const pending2=buildPeriodExportObj(TODAY,TODAY);
    S.habits[0].name='Newer';setHabitDone('a',TODAY,false);
    release([]);const part=await pending2;_photoGet=oldGet;
    assert(part.habitLog[key('a')]&&part.habits[0].name==='Later'&&!part.habitChanges.marks[key('a')].removed,'period before I/O');
    """)


cases=[detached,stale,strict,validation,order,period,conflicts,deletion,files,atomic,mark_choices,asynchronous]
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
