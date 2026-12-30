"""81.0 daily media. python tests/media810.py [--webkit] [case ...]"""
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
    p.wait_for_function('_writeReady', polling=100)
    assert p.evaluate("document.title.endsWith(APP_VERSION)")


def js(p, code):
    return p.evaluate("""async()=>{
    const q=s=>document.querySelector(s),all=s=>Array.from(document.querySelectorAll(s)),
      assert=(test,why)=>{if(!test)throw Error(why)},
      offset=n=>addDaysKey(TODAY,n),disk=()=>JSON.parse(localStorage.getItem(SK)),
      record=(name,status='active',cat='watch')=>({name,status,cat}),
      equal=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
    """+code+"}")


def reader(p):
    js(p, """
    const rows=[{title:'Dune',status:'progress',cat:'watch',meta:{edition:2}},
      {name:'Dune',cat:'watch'},record('Dune','pause','read'),
      {...record('Game','done','play'),rating:5,note:'📚',id:'game',sessionId:'s'},
      record('Plan','planned'),record('Now')];
    const d={media:rows},input={days:{[TODAY]:d}},raw=JSON.stringify(input);
    Object.freeze(rows[0]);Object.freeze(rows);Object.freeze(d);
    const v=readDayMedia(d);
    assert(v.map(x=>x.status).join()==='active,active,pause,done,planned,active','status aliases');
    v[0].name='edit';
    assert(readDayMedia(d)[0].name==='Dune'&&JSON.stringify(input)===raw,'detached');
    assert(equal(validateJournal(input).days[TODAY].media,rows),'keep original format');
    const before=JSON.stringify(S);
    renderMediaList();renderCarryMedia();
    assert(JSON.stringify(S)===before,'render should not create media');
    assert(!readDayMedia().length&&!readDayMedia({media:{}}).length,'missing');
    const mixed=readDayMedia({media:[null,{name:false},rows[0]]});
    assert(mixed.length===1&&mixed[0].sourceIndex===2,'raw address');
    """)


def daily_use(p):
    p.tap('.media-ch')
    p.tap('.media-tab[data-mcat=read]')
    p.fill('#media-in','  Місто  ')
    p.tap('#media-add-btn')
    p.tap('[data-page=dash]')
    p.tap('#mdash-ch')
    p.tap('.mdash-cat-hdr')
    assert 'В ПРОЦЕСІ' in p.inner_text('.mdash-cat-list').upper()
    p.tap('[data-page=today]')
    p.tap('#media-list [data-a=pause]')
    p.tap('[data-page=dash]')
    p.tap('.mdash-cat-hdr')
    assert 'НА ПАУЗІ' in p.inner_text('.mdash-cat-list').upper()
    p.tap('[data-page=today]')
    p.tap('#media-list [data-a=active]')
    p.tap('#media-list [data-a=done]')
    p.tap('#media-list [data-s="4"]')
    p.tap('.media-note-trigger')
    p.fill('#media-list textarea','Раджу 📚')
    p.tap('.media-note-save')
    p.reload();ready(p)
    p.tap('[data-page=dash]')
    p.tap('.mdash-cat-hdr')
    contents=p.inner_text('.mdash-cat-list')
    assert all(value.upper() in contents.upper() for value in ('Завершено','Місто','⭐⭐⭐⭐','Раджу 📚')),contents
    assert p.evaluate("S.days[TODAY].media[0]")==dict(name='Місто',cat='read',status='done',rating=4,note='Раджу 📚')


def screens(p):
    js(p, """
    for(const [st,label] of [['active','В процесі'],['progress','В процесі'],[undefined,'В процесі'],
        ['pause','На паузі'],['done','Завершено'],['planned','Заплановано']]){
      day().media=[{title:'Film <3',status:st,cat:'watch'}];
      renderMediaList();await renderDash();
      assert(q('.media-item-name').textContent==='Film <3','legacy title');
      assert(q('.mdash-name')?.textContent==='Film <3'&&q('.mdash-cat-list').textContent.includes(label),'dash '+st);
      const active=label==='В процесі';
      assert(!!q('#media-list [data-a=pause]')===active,'actions '+st);
      openDrawer(TODAY);
      assert(q('#drawer-content').textContent.includes(label),'calendar '+st);
      closeDrawer();
      const before=JSON.stringify(S),mem=readMemoryDay(S,TODAY);
      assert(renderMemoryDay(mem).includes(label)&&JSON.stringify(S)===before,'memory '+st);
    }
    day().media=[record('Film'),record('Book','pause','read'),record('Game','done','play')];
    await renderDash();
    assert(all('.mdash-cat-hdr').length===3&&all('.mdash-name').length===3,'mixed');
    day().media=[record('Book','pause','read'),{title:'Old',cat:'watch',status:'progress'}];
    renderMediaList();q('[data-media-edit]').click();
    q('.entry-inline-edit input').value='Updated';q('.entry-inline-action.save').click();
    q('#media-list [data-a=pause]').click();
    const [a,b]=disk().days[TODAY].media;
    assert(a.name==='Book'&&b.title==='Updated'&&b.status==='pause','target only selected record');
    """)


def chronology(p):
    js(p, """
    day(offset(-2)).media=[record('Book'),record('Pause','pause'),record('Old','progress'),record('End')];
    day(offset(-1)).media=[record('End','done')];
    day().media=[record('Book','done'),record('New')];
    day(offset(1)).media=[record('Future')];
    markNow();goEditDay(offset(-1));
    const names=()=>all('[data-mcarry]').map(b=>b.dataset.mcarry).sort().join();
    assert(names()==='Book,Old,Pause','no later influence');
    const btn=q('[data-mcarry=Book]');assert(btn.textContent==='+ Цього дня','date label');btn.click();
    assert(names()==='Old,Pause'&&disk().days[TODAY].media[0].status==='done','copy only');
    q('#media-list [data-ri="1"][data-a=del]').click();
    q('#err-dlg .ob-next').click();
    await new Promise(resolve=>setTimeout(resolve,0));
    assert(names()==='Book,Old,Pause','refresh after removal');
    goEditDay(TODAY);assert(names()==='Old,Pause','latest wins');
    await renderDash();q('[data-mp=all]').click();
    assert(!q('#mdash-body').textContent.includes('Future'),'future omitted');
    """)


def invalid(p):
    js(p, """
    day().media=[record('Keep')];markNow();
    const good=record('A'),before=JSON.stringify(S),saved=localStorage.getItem(SK);
    for(const value of [null,{},'test',[null],[[]],[1],...[{name:123},{name:'  '},{status:'odd'},
      {cat:'listen'},{rating:-1},{rating:6},{rating:1.5},{rating:'5'},{note:3}].map(m=>[good,{...good,...m}])]){
      let error;
      try{await safeImportJournal({days:{[TODAY]:{media:value}}})}catch(e){error=e}
      const pos=Array.isArray(value)?value.length:null;
      assert(error?.code==='daily_media_invalid'&&error.info.date===TODAY&&error.info.position===pos,'reject '+JSON.stringify(value));
      assert(before===JSON.stringify(S)&&saved===localStorage.getItem(SK)&&!_importBusy,'rollback');
    }
    let rejected=false;
    try{validateJournal({days:{'2025-02-29':{media:[good]}}})}catch(e){rejected=e.code==='daily_media_invalid'}
    assert(rejected,'invalid date');
    """)
    raw=json.dumps({'days':{'2024-03-30':{'media':[{'cat':'read','name':'valid'},{'cat':'read'}]}}}).encode()
    archive=io.BytesIO()
    with zipfile.ZipFile(archive,'w') as z:
        z.writestr('journal.json',raw)
    for lang,ext,data,expected in [('uk','json',raw,'Запис №2'),('en','zip',archive.getvalue(),'Entry 2')]:
        p.evaluate('lang=>S.settings.lang=lang',lang)
        p.set_input_files('#import-file',{'name':'bad.'+ext,'mimeType':'application/'+ext,'buffer':data})
        p.wait_for_selector('#err-dlg-text')
        message=p.inner_text('#err-dlg-text')
        assert expected in message and '2024-03-30' in message, message
        p.locator('#err-dlg .ob-next').click()
        p.wait_for_selector('#err-dlg',state='detached')
        js(p,"assert(!disk().days['2024-03-30']&&day().media[0].name==='Keep','unchanged')")


def recovery(p):
    js(p, """
    const broken={days:{[TODAY]:{media:[null,{cat:'read'},record('Safe'),{...record('Bad'),rating:-1}]},
      [offset(-1)]:{summary:'Untouched',media:{other:'keep'}},[offset(-2)]:{media:[record('Previous')]}}};
    localStorage.setItem(SK,JSON.stringify(broken));
    """)
    p.reload();ready(p)
    js(p, """
    const d=day(),saved=d.mediaRecovery;
    assert(!_storageBlocked&&d.media.length===1&&d.media[0].name==='Safe','usable');
    assert(saved.length===3&&saved[2].position===4&&saved[2].value.rating===-1,'quarantine');
    assert(day(offset(-1)).summary==='Untouched'&&q('[data-mcarry=Previous]'),'other days');
    assert(!q('#media-recovery').hidden,'notice');
    assert(markNow(),'writable');
    const full=validateJournal(await buildFullExportObj()),part=validateJournal(await buildPeriodExportObj(TODAY,TODAY));
    assert(equal(part.days[TODAY].mediaRecovery,saved)&&!part.days[offset(-1)],'period');
    assert(full.days[offset(-1)].mediaRecovery[0].value.other==='keep','full');
    await renderDash();
    assert(!q('#mdash-body').textContent.includes('Bad'),'no invalid entries rendered');
    """)
    with p.expect_download() as downloaded:
        p.evaluate("document.querySelector('#media-recovery button').click()")
    rows=json.loads(Path(downloaded.value.path()).read_text())
    assert len(rows)==2 and rows[0]['entries'][0]['value'] is None
    p.reload();ready(p)
    js(p,"assert(day().mediaRecovery.length===3&&day().media.length===1,'idempotent recovery')")


def archives(p):
    js(p, """
    const rows=[{title:'Legacy',cat:'read',status:'progress'},record('A','pause'),
      {...record('A','done','play'),rating:5,note:'коментар 🎮',id:'abc',sessionId:'xyz'}];
    day().media=rows;day(offset(-1)).media=[record('Other')];markNow();
    const full=await buildFullExportObj(),part=await buildPeriodExportObj(TODAY,TODAY);
    for(const backup of [full,part]){
      assert(equal(backup.days[TODAY].media,rows),'roundtrip fields');
      const zip=await buildCombinedZip(backup,'journal.json');
      const z=await JSZip.loadAsync(await zip.zipBlob.arrayBuffer());
      const parsed=JSON.parse(await z.file('journal.json').async('string'));
      day().media=[];markNow();
      await safeImportJournal(parsed,z);
      assert(equal(disk().days[TODAY].media,rows),'ZIP restored');
    }
    assert(!part.days[offset(-1)]&&disk().days[offset(-1)].media.length===1,'period boundaries');
    """)
    p.reload();ready(p)
    js(p,"assert(readDayMedia(day())[0].status==='active'&&day().media[2].sessionId==='xyz','reloaded')")


def drafts(p):
    p.tap('.media-ch')
    p.fill('#media-in','Film draft')
    p.tap('[data-mcat=read]')
    assert p.input_value('#media-in')==''
    p.fill('#media-in','My book')
    js(p,"goEditDay(offset(-1))")
    assert p.input_value('#media-in')==''
    p.fill('#media-in','Yesterday')
    js(p,"goEditDay(TODAY)")
    assert p.input_value('#media-in')=='My book'
    p.tap('[data-mcat=watch]')
    assert p.input_value('#media-in')=='Film draft'
    p.tap('[data-mcat=read]')
    p.tap('#media-add-btn')
    assert p.input_value('#media-in')==''
    assert p.inner_text('#streak-count')=='1'
    p.fill('#media-in','MY BOOK')
    p.tap('#media-add-btn')
    assert p.input_value('#media-in')=='MY BOOK'
    assert p.locator('#media-list .media-item').count()==1
    p.fill('#media-in','')
    p.tap('#media-list [data-a=done]')
    p.tap('.media-note-trigger')
    p.fill('#media-list textarea','First draft 📝')
    p.tap('#media-list [data-s="5"]')
    assert p.input_value('#media-list textarea')=='First draft 📝'
    js(p,"await safeImportJournal({days:{[offset(-1)]:{summary:'Other entry'}}});renderToday()")
    assert p.input_value('#media-list textarea')=='First draft 📝'
    p.tap('[data-mcat=watch]')
    p.tap('[data-mcat=read]')
    assert p.input_value('#media-list textarea')=='First draft 📝'
    js(p,"goEditDay(offset(-1));goEditDay(TODAY)")
    assert p.input_value('#media-list textarea')=='First draft 📝'
    p.tap('.media-note-save')
    p.tap('.media-note-trigger')
    assert p.input_value('#media-list textarea')=='First draft 📝'
    p.fill('#media-list textarea','')
    p.tap('.media-note-save')
    assert p.inner_text('.media-note-trigger')=='Додати коментар'
    p.tap('.media-note-trigger')
    p.fill('#media-list textarea','Saved')
    p.tap('.media-note-save')
    p.tap('#media-list [data-a=active]')
    p.tap('#media-list [data-a=done]')
    js(p,"assert(day().media[0].rating===5&&day().media[0].note==='Saved','review preserved')")


def pagination(p):
    p.set_viewport_size({'width':320,'height':750})
    p.tap('.media-ch')
    for n in range(1,8):
        p.fill('#media-in',f'Long movie title {n}')
        p.tap('#media-add-btn')
    assert p.inner_text('#media-page-controls').find('3 / 3')>=0
    assert p.locator('#media-list .media-item').count()==1
    assert p.locator('#media-list .media-item-name').inner_text()=='Long movie title 7'
    p.tap('#media-list [data-a=del]')
    p.tap('#err-dlg .ob-skip')
    assert p.locator('#media-list .media-item').count()==1
    p.tap('#media-list [data-a=del]')
    p.tap('#err-dlg .ob-next')
    assert '2 / 2' in p.inner_text('#media-page-controls')
    assert p.locator('#media-list .media-item').count()==3
    p.locator('#media-list [data-a=pause]').first.tap()
    js(p, """
      const buttons=all('#media-list .media-item:first-child .media-actions button');
      assert(buttons.length===3&&new Set(buttons.map(b=>b.offsetTop)).size===1,'compact paused actions');
    """)
    for _ in range(3):
        p.locator('#media-list [data-a=done]').first.tap()
    for _ in range(3):
        p.locator('#media-list .media-note-trigger').first.tap()
    js(p, """
      const body=q('#media-body'), c=q('.media-reveal');
      assert(c.scrollHeight<=body.clientHeight+1,'card does not clip');
      assert(document.documentElement.scrollWidth===innerWidth,'no horizontal page overflow');
    """)
    p.tap('.media-ch')
    p.wait_for_function("document.querySelector('#media-body').clientHeight===0")
    p.tap('.media-ch')
    p.locator('.media-note-save').last.tap()
    assert p.locator('.media-note-trigger').last.is_visible()
    p.set_viewport_size({'width':430,'height':880})
    p.tap('#theme-btn')
    p.locator('#media-page-controls button').first.tap()
    assert '1 / 2' in p.inner_text('#media-page-controls')


def failed_write(p):
    js(p, """
    const input=q('#media-in');
    input.value='Retry';
    input.dispatchEvent(new Event('input'));
    const setItem=Storage.prototype.setItem;
    let failing=true;
    Storage.prototype.setItem=function(key,value){
      if(failing&&key===SK)throw new DOMException('Storage full','QuotaExceededError');
      setItem.call(this,key,value);
    };
    q('#media-add-btn').click();
    assert(!readDayMedia(S.days[TODAY]).length&&input.value==='Retry','add rollback');
    assert(q('#err-dlg'),'storage warning');
    q('#err-dlg .ob-next').click();
    failing=false;
    q('#media-add-btn').click();
    q('#media-list [data-a=done]').click();
    q('.media-note-trigger').click();
    const comment=q('.media-note');
    comment.value='Retry comment';
    comment.dispatchEvent(new Event('input'));
    const before=localStorage.getItem(SK);
    failing=true;
    q('[data-s="4"]').click();
    q('.media-note-save').click();
    assert(localStorage.getItem(SK)===before&&day().media[0].note===undefined&&
      !day().media[0].rating&&comment.value==='Retry comment','rating and note rollback');
    q('[data-a=del]').click();
    q('#err-dlg .ob-next').click();
    await new Promise(resolve=>setTimeout(resolve,0));
    assert(day().media.length===1&&q('.media-note').value==='Retry comment','delete rollback');
    failing=false;
    q('.media-note-save').click();
    assert(disk().days[TODAY].media[0].note==='Retry comment','retry');
    q('[data-a=del]').click();
    q('#err-dlg .ob-next').click();
    await new Promise(resolve=>setTimeout(resolve,0));
    assert(q('#streak-count').textContent==='0'&&!disk().days[TODAY].media.length,'delete updates streak');
    Storage.prototype.setItem=setItem;
    """)



cases=[reader,screens,chronology,invalid,recovery,archives,daily_use,drafts,pagination,failed_write]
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
        p.clock.set_fixed_time(datetime.datetime.fromisoformat('2024-04-01T10:00:00+03:00'))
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
