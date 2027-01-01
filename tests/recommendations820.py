"""82.0 · Data safety and synchronized views. Run with --webkit or Chromium."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import datetime, io, json, os, shutil, sys, traceback, zipfile
from playwright.sync_api import sync_playwright


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def ready(p):
    p.wait_for_function('_writeReady')
    p.wait_for_timeout(150)


def js(p, src):
    return p.evaluate("""async()=>{
    const q=s=>document.querySelector(s),all=s=>[...document.querySelectorAll(s)],
      check=(ok,msg)=>{if(!ok)throw Error(msg)}, click=s=>q(s).click(),
      disk=()=>JSON.parse(localStorage.getItem(SK)),
      list=()=>readDayRecommendations(day(),TODAY),
      rec=(id,name='Title',cat='watch')=>({id,name,cat,addedDate:TODAY,done:false,doneDate:null}),
      fail=()=>{const set=Storage.prototype.setItem;
        Storage.prototype.setItem=function(k,v){
          if(k===SK)throw new DOMException('No space','QuotaExceededError');
          return set.apply(this,arguments)};
        return ()=>Storage.prototype.setItem=set;};
    """+src+"}")


def lifecycle(p):
    p.tap('#rec-ch')
    p.fill('#rec-input',' Фільм ')
    p.press('#rec-input','Enter')
    p.tap('[data-rec-edit]')
    p.fill('#rec-today-list input','Зоряний фільм')
    p.press('#rec-today-list input','Enter')
    js(p,"window.stale=q('[data-rid]');check(list()[0].name==='Зоряний фільм','edit')")
    p.tap('[data-page=dash]')
    p.tap('#recdash-ch')
    p.tap('.rec-dash-cat-hdr[data-rcat=watch]')
    p.tap('.rec-check')
    js(p,"""
      check(!q('[data-rec-count]').textContent&&q('#rec-archive-hdr').textContent.includes('1'),'counts');
      check(!day().media?.length,'no automatic media');
      check(!stale.isConnected,'stale button removed');stale.click();
    """)
    p.tap('[data-page=today]')
    assert not p.locator('.rec-today-item').count()
    p.reload()
    ready(p)
    js(p,"""
      const item=disk().days[TODAY].recs[0];
      check(item.name==='Зоряний фільм'&&item.done&&item.doneDate==='2024-04-02','local date after midnight');
      check(commitRecommendation(TODAY,'restore',list()[0]),'restore');
      check(!list()[0].done&&list()[0].doneDate===null&&q('[data-rid]'),'active');
    """)


def identity(p):
    js(p,"""
      const old=addDaysKey(TODAY,-1),copy=JSON.stringify(S);
      check(!readDayRecommendations({},old).length,'empty');
      renderRecList();check(copy===JSON.stringify(S),'render must not mutate');
      for(let i=0;i<3;i++)check(commitRecommendation(TODAY,'add',null,'Same','watch'),'create');
      const rows=list();
      check(new Set(rows.map(r=>r.id)).size===3,'IDs on frozen clock');
      day(old).recs=[{...rows[1],addedDate:old}];markNow();
      const expected=rows[1];rows[0].name='mutated';
      check(day().recs[0].name==='Same','detached');
      click('#rec-ch');click('[data-rec-edit]');q('#rec-today-list input').value='Draft';
      await renderDash();click('#recdash-ch');click('.rec-dash-cat-hdr[data-rcat=watch]');
      all('.rec-check')[1].click();
      check(q('#rec-today-list input').value==='Draft','other editor preserved');
      check(list().map(r=>+r.done).join()==='0,1,0'&&!day(old).recs[0].done,'date and identity');
      check(q('[data-rec-count]').textContent==='3','count');
      check(!commitRecommendation(TODAY,'delete',expected),'stale action');
      click('#rec-archive-hdr');click('.rec-delete-btn');
      check(list().length===2&&disk().days[old].recs.length===1,'delete exactly one');
      const edited=list()[1];day().recs.push({...day().recs[1],name:'Other'});
      check(!commitRecommendation(TODAY,'delete',edited)&&day().recs.length===3,'ambiguous');
    """)


def validation(p):
    js(p,"""
      day().summary='kept';markNow();
      const good=rec('old'),before=localStorage.getItem(SK),memory=JSON.stringify(S);
      for(const rows of [{},[null],[{...good,cat:'bad'}],[{...good,name:' '}],
          [{...good,done:'false'}],[{...good,doneDate:2}],[{...good,done:true,doneDate:'2024-02-31'}],
          [{...good,addedDate:'2020-01-01'}],[good,{...good,name:'Other'}]]){
        let error;
        try{await safeImportJournal({days:{[TODAY]:{recs:rows}}})}catch(e){error=e}
        check(error?.code==='rec_invalid'&&error.info.date===TODAY&&
          error.info.position===(Array.isArray(rows)?rows.length:null),'reject '+JSON.stringify(rows));
        check(before===localStorage.getItem(SK)&&memory===JSON.stringify(S),'no partial changes');
      }
      const raw={days:{[TODAY]:{recs:[{cat:'watch',name:'Old'}, {...good,done:true,doneDate:'2024-04-01',meta:7}]}}};
      const legacy=validateJournal(raw).days[TODAY].recs;
      check(!raw.days[TODAY].recs[0].id&&legacy[0].id===validateJournal(raw).days[TODAY].recs[0].id,'stable legacy');
      check(legacy[1].doneDate==='2024-04-01'&&legacy[1].meta===7,'preserve history');
      const impact=summarizeImportReplacement({[TODAY]:{recs:legacy}},{[TODAY]:{recs:[good]}});
      check(impact.lostRecs===1&&impact.changedRecs===1,'replacement counts');
    """)


def files(p):
    js(p,"day().summary='Keep';markNow()")
    before=p.evaluate("localStorage.getItem(SK)")
    bad=json.dumps({'days':{'2024-04-02':{'recs':[None]}}}).encode()
    buf=io.BytesIO()
    with zipfile.ZipFile(buf,'w') as z:
        z.writestr('journal.json',bad)
    for name,kind,data,label in [('bad.json','json',bad,'Запис №1'),('bad.zip','zip',buf.getvalue(),'Entry 1')]:
        p.set_input_files('#import-file',{'name':name,'mimeType':'application/'+kind,'buffer':data})
        p.wait_for_selector('#err-dlg-text')
        message=p.inner_text('#err-dlg-text')
        assert '2024-04-02' in message and label in message,message
        assert before==p.evaluate("localStorage.getItem(SK)")
        p.locator('#err-dlg .ob-next').click()
        p.wait_for_selector('#err-dlg',state='detached')
        p.evaluate("S.settings.lang='en'")
    p.reload()
    ready(p)
    assert p.evaluate("day().summary==='Keep'")


def recovery(p):
    js(p,"""
      const old=addDaysKey(TODAY,-1);
      day().summary='Keep';
      day().recs=[rec('a'),null,rec('a','Second'),{name:'Book',cat:'read'}];
      day(old).recs={bad:true};markNow();
    """)
    p.reload()
    ready(p)
    before=js(p,"""
      check(day().summary==='Keep'&&list().length===3,'readable');
      check(new Set(list().map(r=>r.id)).size===3,'distinct');
      check(day().recRecovery.length===2&&!q('#rec-recovery').hidden,'notice');
      await renderDash();click('#recdash-ch');
      check(q('[data-rec-count]').textContent==='3','dashboard');
      return disk().days[TODAY];
    """)
    with p.expect_download() as dl:
        js(p,"click('#rec-recovery button')")
    rows=json.loads(dl.value.path().read_text())
    assert rows[0]['entries'][0]=={'position':2,'value':None}
    assert rows[1]['entries'][0]['value']=={'bad':True}
    p.reload()
    ready(p)
    assert before==js(p,'return disk().days[TODAY]')
    js(p,"""
      const part=await buildPeriodExportObj(TODAY,TODAY);
      check(Object.keys(part.days).length===1&&part.days[TODAY].recRecovery.length===2,'scoped recovery');
      await safeImportJournal(part);
      check(day().recRecovery.length===2&&list().length===3,'reimport');
    """)


def failed_write(p):
    js(p,"""
      click('#rec-ch');q('#rec-input').value='Keep';const original=JSON.stringify(S);
      const reset=fail();click('#rec-add-btn');reset();
      check(q('#rec-input').value==='Keep'&&!list().length&&q('#err-dlg'),'draft retained');
      check(!_toastQueue.some(x=>x.msg===t('rec_added'))&&!dirty,'no false success');
      check(original===JSON.stringify(S),'rollback on add');
      click('#err-dlg .ob-next');
    """)
    p.wait_for_selector('#err-dlg',state='detached')
    # A second storage warning is intentionally throttled for eight seconds.
    p.clock.set_fixed_time(datetime.datetime.fromisoformat('2024-04-02T00:31:00+03:00'))
    js(p,"""
      click('#rec-add-btn');check(list().length===1&&q('#rec-input').value==='','retry once');
      click('[data-rec-edit]');q('#rec-today-list input').value='Changed';
      const reset=fail();click('#rec-today-list .save');reset();
      check(disk().days[TODAY].recs[0].name==='Keep'&&q('#rec-today-list input').value==='Changed','retain name');
      click('#err-dlg .ob-next');
    """)
    p.wait_for_selector('#err-dlg',state='detached')
    js(p,"""
      S=structuredClone(S);click('#rec-today-list .save');
      check(disk().days[TODAY].recs[0].name==='Changed','retry after rollback');
      const active=list()[0],reset=fail();
      check(!commitRecommendation(TODAY,'complete',active),'completion rejected');
      check(!commitRecommendation(TODAY,'delete',active),'deletion rejected');
      reset();markNow();
      check(!dirty&&disk().days[TODAY].recs[0].done===false,'unrelated save');
      check(commitRecommendation(TODAY,'complete',active),'retry');
      const archived=list()[0],restore=fail();
      check(!commitRecommendation(TODAY,'delete',archived),'archived deletion rejected');
      restore();markNow();check(disk().days[TODAY].recs[0].done,'archived row preserved');
    """)


cases=[lifecycle,identity,validation,files,recovery,failed_write]
engine='webkit' if '--webkit' in sys.argv else 'chromium'
selected=[v for v in sys.argv[1:] if v!='--webkit']
root=Path(__file__).resolve().parents[1]
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(root)))
Thread(target=server.serve_forever,daemon=True).start()
failures=[]
with sync_playwright() as pw:
    e=getattr(pw,engine)
    browser=e.launch(headless=True,executable_path=e.executable_path if engine=='webkit' else os.getenv('CHROMIUM',shutil.which('chromium') or e.executable_path))
    print(engine,browser.version)
    for case in cases:
        if selected and case.__name__ not in selected:continue
        ctx=browser.new_context(viewport={'width':375,'height':812},has_touch=True,is_mobile=True,timezone_id='Europe/Kyiv',service_workers='block')
        url='http://127.0.0.1:%s/'%server.server_port
        ctx.route('**/*',lambda r:r.continue_() if r.request.url.startswith(url) else r.abort())
        errors=[]
        p=ctx.new_page()
        p.set_default_timeout(25000)
        p.on('pageerror',lambda e: errors.append(str(e)))
        p.clock.set_fixed_time(datetime.datetime.fromisoformat('2024-04-02T00:30:00+03:00'))
        try:
            p.goto(url);ready(p)
            case(p)
            assert not errors,errors
            print('PASS',case.__name__)
        except Exception:
            failures.append(case.__name__)
            print('FAIL',case.__name__,errors)
            traceback.print_exc()
        finally:
            ctx.close()
    browser.close()
server.shutdown()
assert not failures,failures
