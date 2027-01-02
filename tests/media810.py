"""81.0–81.4.1 daily media. python tests/media810.py [--webkit] [case ...]"""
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
    if p.get_attribute('.mdash-cat-hdr','aria-expanded')!='true': p.tap('.mdash-cat-hdr')
    assert 'В ПРОЦЕСІ' in p.inner_text('.mdash-cat-list').upper()
    p.tap('[data-page=today]')
    p.tap('#media-list [data-a=pause]')
    p.tap('[data-page=dash]')
    if p.get_attribute('.mdash-cat-hdr','aria-expanded')!='true': p.tap('.mdash-cat-hdr')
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
    if p.get_attribute('.mdash-cat-hdr','aria-expanded')!='true': p.tap('.mdash-cat-hdr')
    p.tap('.mdash-item-summary')
    contents=p.inner_text('.mdash-cat-list')
    assert all(value.upper() in contents.upper() for value in ('Завершено','Місто','⭐⭐⭐⭐','Раджу 📚')),contents
    saved=p.evaluate("S.days[TODAY].media[0]")
    assert saved.pop('id') and saved.pop('sessionId')
    assert saved==dict(name='Місто',cat='read',status='done',rating=4,note='Раджу 📚')


def screens(p):
    js(p, """
    for(const [st,label] of [['active','В процесі'],['progress','В процесі'],[undefined,'В процесі'],
        ['pause','На паузі'],['done','Завершено'],['planned','Заплановано']]){
      day().media=[{title:'Film <3',status:st,cat:'watch'}];
      renderMediaList();await renderDash();
      if(q('.mdash-cat-hdr').getAttribute('aria-expanded')==='false')q('.mdash-cat-hdr').click();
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
    assert(all('.mdash-cat-hdr').length===3&&all('.mdash-name').length===1,'only open category rendered');
    day().media=[record('Book','pause','read'),{title:'Old',cat:'watch',status:'progress'}];
    renderMediaList();q('[data-media-edit]').click();
    q('.entry-inline-edit input').value='Updated';q('.entry-inline-action.save').click();
    q('#media-list [data-a=pause]').click();
    const [a,b]=disk().days[TODAY].media;
    assert(a.name==='Book'&&b.title==='Updated'&&b.status==='pause','target only selected record');
    """)


def chronology(p):
    js(p, """
    await safeImportJournal({days:{
      [offset(-2)]:{media:[record('Book'),record('Pause','pause'),record('Old','progress'),record('End')]},
      [offset(-1)]:{media:[record('End','done')]},
      [TODAY]:{media:[record('Book','done'),record('New')]},
      [offset(1)]:{media:[record('Future')]}
    }});
    goEditDay(offset(-1));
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
    await safeImportJournal({days:{[TODAY]:{media:rows},[offset(-1)]:{media:[record('Other')]}}});
    const migrated=disk().days[TODAY].media;
    assert(migrated.every(m=>m.id&&m.sessionId)&&equal(migrated[2],rows[2]),'new and existing ids');
    assert(equal(migrated.slice(0,2).map(({id,sessionId,...fields})=>fields),rows.slice(0,2)),'legacy fields');
    const full=await buildFullExportObj(),part=await buildPeriodExportObj(TODAY,TODAY);
    for(const backup of [full,part]){
      assert(equal(backup.days[TODAY].media,migrated),'roundtrip fields');
      const zip=await buildCombinedZip(backup,'journal.json');
      const z=await JSZip.loadAsync(await zip.zipBlob.arrayBuffer());
      const parsed=JSON.parse(await z.file('journal.json').async('string'));
      day().media=[];markNow();
      await safeImportJournal(parsed,z);
      assert(equal(disk().days[TODAY].media,migrated),'ZIP restored');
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



def sessions(p):
    js(p, """
    const saved=n=>disk().days[offset(n)].media[0];
    const rename=name=>{
      q('[data-media-edit]').click();
      q('.entry-inline-edit input').value=name;q('.entry-inline-action.save').click();
    };
    goEditDay(offset(-4));q('.media-tab[data-mcat=read]').click();
    q('#media-in').value='Dune';q('#media-add-btn').click();
    const first=saved(-4);
    goEditDay(offset(-3));q('[data-mcarry=Dune]').click();
    const second=saved(-3);
    rename('Dune 1');
    q('#media-list [data-a=pause]').click();
    assert(saved(-3).id===second.id&&saved(-3).name==='Dune 1'&&saved(-3).status==='pause','rename and pause');
    assert(equal(first,saved(-4))&&first.id!==second.id&&first.sessionId===second.sessionId,'independent snapshots');
    goEditDay(offset(-2));
    assert(!q('[data-mcarry=Dune]')&&q('.mcph'),'no old name');
    q('.mcph').click();q('[data-mcarry="Dune 1"]').click();
    const third=saved(-2);
    assert(third.id!==second.id&&third.sessionId===first.sessionId&&third.status==='active','resume');
    q('#media-list [data-a=done]').click();
    goEditDay(offset(-4));rename('First day only');
    goEditDay(offset(-1));
    assert(!q('[data-mcarry]')&&saved(-2).name==='Dune 1','older edits cannot reopen a finished session');
    q('#media-in').value='Dune 1';q('#media-add-btn').click();
    const restart=saved(-1);
    assert(restart.sessionId!==first.sessionId,'new reading');
    goEditDay(TODAY);
    assert(all('[data-mcarry]').length===1&&q('[data-mcarry]').dataset.sourceId===restart.id,'only restart');
    const before=JSON.stringify(S);
    const history=readMediaSessions(S.days,{from:offset(-4),through:offset(-3),cat:'read'});
    assert(history.length===1&&history[0].length===2&&history[0][0].status==='pause','latest within range');
    history[0][0].name='changed';assert(JSON.stringify(S)===before,'detached history');
    goEditDay(offset(-2));
    q('#media-list [data-a=del]').click();q('#err-dlg .ob-next').click();
    await new Promise(resolve=>setTimeout(resolve,0));
    assert(q('.mcph')&&q('[data-mcarry]').dataset.sourceId===second.id,'fallback to paused');
    goEditDay(TODAY);
    assert(all('[data-mcarry]').length===2&&q('.mcph'),'restart independent of deletion');
    """)
    p.reload();ready(p)
    js(p,"assert(readMediaSessions(S.days,{cat:'read'}).map(h=>h.length).join()==='1,2','reload')")


def same_title(p):
    js(p, """
    const add=()=>{q('#media-in').value='Solaris';q('#media-add-btn').click();};
    goEditDay(offset(-2));add();
    const a=day(offset(-2)).media[0];
    goEditDay(offset(-1));add();
    const b=day(offset(-1)).media[0];
    assert(a.sessionId!==b.sessionId,'same title different sessions');
    goEditDay(TODAY);
    const choices=all('[data-mcarry=Solaris]');
    assert(choices.length===2&&choices[0].parentNode.textContent!==choices[1].parentNode.textContent,'dated choices');
    const older=choices.find(btn=>btn.dataset.sourceId===a.id);
    older.click();older.click();
    assert(day().media.length===1&&day().media[0].sessionId===a.sessionId,'explicit selection and double tap');
    assert(q('[data-mcarry=Solaris]').dataset.sourceId===b.id,'other suggestion remains');
    q('[data-mcarry=Solaris]').click();
    q('#media-list [data-ri="1"][data-a=done]').click();
    assert(day().media[0].status==='active'&&day().media[1].status==='done'&&!q('[data-mcarry]'),'actions stay separate');
    q('.media-tab[data-mcat=play]').click();add();
    assert(new Set(disk().days[TODAY].media.map(row=>row.sessionId)).size===3,'category independent');
    assert(readMediaSessions(S.days).length===3,'three distinct histories');
    """)


def legacy_history(p):
    js(p, """
    const legacy={cat:'watch',title:'Classic',status:'progress',more:{original:true}};
    const input={days:{[offset(-4)]:{media:[legacy]},[offset(-3)]:{media:[legacy]},
      [offset(-2)]:{media:[{name:'Unknown',cat:'play'}]}},aiRulesVersion:4,aiSourceRevision:'revision'};
    assert(readMediaSessions(input.days).length===3&&!legacy.id,'raw reader isolation');
    localStorage.setItem(SK,JSON.stringify(input));
    """)
    p.reload();ready(p)
    ids=js(p, """
    const old=offset(-4),recent=offset(-3),a=disk().days[old].media[0],b=disk().days[recent].media[0];
    assert(a.id&&b.id&&a.id!==b.id&&a.sessionId!==b.sessionId,'no links by name');
    assert(a.title==='Classic'&&a.status==='progress'&&a.more.original,'keep original fields');
    assert(S.aiSourceRevision==='revision'&&!aiSources().includes(a.sessionId),'migration does not change AI input');
    const {id,sessionId,...fields}=b;
    await safeImportJournal({days:{[recent]:{media:[fields]}}});
    assert(equal(b,disk().days[recent].media[0])&&!fields.id,'same legacy import');
    return [a.id,b.id,b.sessionId];
    """)
    p.reload();ready(p)
    assert ids==js(p, """
    const a=day(offset(-4)).media[0],b=day(offset(-3)).media[0];
    goEditDay(offset(-1));
    assert(all('[data-mcarry=Classic]').length===1&&q('[data-mcarry]').dataset.sourceId===b.id,'one legacy hint');
    q('[data-mcarry]').click();q('[data-media-edit]').click();
    q('.entry-inline-edit input').value='New name';q('.entry-inline-action.save').click();
    goEditDay(TODAY);
    const choices=all('[data-mcarry]');
    assert(choices.length===1&&choices[0].dataset.mcarry==='New name','only explicit continuation');
    assert(day(offset(-1)).media[0].sessionId===b.sessionId&&readMediaSessions(S.days).length===3,'only latest linked');
    return [a.id,b.id,b.sessionId];
    """)


def period_history(p):
    data=js(p, """
    const dates=[offset(-2),offset(-1),TODAY];
    goEditDay(dates[0]);q('#media-in').value='PRIVATE_START';q('#media-add-btn').click();
    goEditDay(dates[1]);q('[data-mcarry]').click();
    q('[data-media-edit]').click();q('.entry-inline-edit input').value='Middle';q('.entry-inline-action.save').click();
    q('#media-list [data-a=pause]').click();
    goEditDay(TODAY);q('.mcph').click();q('[data-mcarry]').click();
    q('#media-list [data-a=done]').click();q('[data-s="5"]').click();
    q('.media-note-trigger').click();q('.media-note').value='PRIVATE_REVIEW';q('.media-note-save').click();
    const snapshots=dates.map(k=>disk().days[k].media[0]);
    const part=await buildPeriodExportObj(dates[1],dates[1]);
    const {zipBlob}=await buildCombinedZip(part,'journal.json');
    const z=await JSZip.loadAsync(await zipBlob.arrayBuffer());
    const raw=await z.file('journal.json').async('string');
    assert(!raw.includes('PRIVATE_')&&equal(JSON.parse(raw).days[dates[1]].media,[snapshots[1]]),'self-contained single date');
    await safeImportJournal({days:{[dates[1]]:{media:[]}}});
    await safeImportJournal(JSON.parse(raw),z);
    assert(equal(dates.map(k=>disk().days[k].media[0]),snapshots),'outside dates unchanged');
    assert(readMediaSessions(S.days).length===1,'reconnect both sides');
    return {zip:Array.from(new Uint8Array(await zipBlob.arrayBuffer())),snapshots};
    """)
    js(p,"localStorage.removeItem(SK)")
    p.reload();ready(p)
    p.set_input_files('#import-file',{'name':'one-day.zip','mimeType':'application/zip','buffer':bytes(data['zip'])})
    p.wait_for_function("!_importBusy && S.days[addDaysKey(TODAY,-1)]?.media?.length===1")
    assert js(p,"return disk().days[offset(-1)].media[0]")==data['snapshots'][1]
    js(p, """
    goEditDay(TODAY);
    assert(readMediaSessions(S.days).length===1&&q('.mcph'),'middle day works alone');
    q('.mcph').click();q('[data-mcarry=Middle]').click();
    assert(day().media[0].sessionId===day(offset(-1)).media[0].sessionId,'continue after partial restore');
    """)


def identity_conflicts(p):
    js(p, """
    const row={...record('Keep'),id:'snapshot',sessionId:'history'};
    await safeImportJournal({days:{[offset(-3)]:{media:[row]}}});
    const before=JSON.stringify(S),saved=localStorage.getItem(SK);
    for(const entries of [
      [[TODAY,[row]]],
      [[offset(-3),[{...row,sessionId:'other'}]]],
      [[TODAY,[{...row,id:'other',cat:'read'}]]],
      [[TODAY,[{...row,id:'first'},{...row,id:'second'}]]],
      [[offset(-2),[{...row,id:'again'}]],[TODAY,[{...row,id:'again'}]]],
      ...[{id:123},{sessionId:''},{id:' bad '},{sessionId:null}].map(m=>[[TODAY,[{...row,...m}]]])
    ]){
      const days=Object.fromEntries(entries.map(([date,media])=>[date,{media}]));
      let err;
      try{await safeImportJournal({days})}catch(e){err=e;}
      assert(err?.code==='daily_media_invalid'&&err.info.date===entries.at(-1)[0]&&err.info.position===entries.at(-1)[1].length,'conflict '+JSON.stringify(days));
      assert(before===JSON.stringify(S)&&saved===localStorage.getItem(SK)&&!_importBusy,'atomic rejection');
    }
    const broken={...row,id:'conflict',cat:'play'};
    localStorage.setItem(SK,JSON.stringify({days:{[offset(-3)]:{media:[row]},[TODAY]:{media:[broken,record('Good')]}}}));
    """)
    p.reload();ready(p)
    js(p, """
    assert(day().media.length===1&&day().media[0].name==='Good'&&day().mediaRecovery[0].value.id==='conflict','local isolation');
    assert(day(offset(-3)).media[0].id==='snapshot'&&!_storageBlocked,'other date intact');
    """)


def failed_carry(p):
    js(p, """
    goEditDay(offset(-1));q('#media-in').value='Retry';q('#media-add-btn').click();
    goEditDay(TODAY);
    const saved=localStorage.getItem(SK),setItem=Storage.prototype.setItem;
    Storage.prototype.setItem=function(key,value){
      if(key===SK)throw new DOMException('Storage full','QuotaExceededError');
      setItem.call(this,key,value);
    };
    q('[data-mcarry=Retry]').click();
    assert(localStorage.getItem(SK)===saved&&!readDayMedia(S.days[TODAY]).length&&q('[data-mcarry=Retry]'),'carry rollback');
    Storage.prototype.setItem=setItem;
    q('#err-dlg .ob-next').click();q('[data-mcarry=Retry]').click();
    assert(disk().days[TODAY].media.length===1&&day().media[0].sessionId===day(offset(-1)).media[0].sessionId,'retry');
    """)


def history_drafts(p):
    js(p, """
    const draft=text=>{
      q('.media-note-trigger').click();
      const input=q('.media-note');input.value=text;input.dispatchEvent(new Event('input'));
    };
    goEditDay(offset(-1));q('#media-in').value='One';q('#media-add-btn').click();
    goEditDay(TODAY);q('[data-mcarry=One]').click();
    q('#media-list [data-a=done]').click();draft('Today');
    goEditDay(offset(-1));q('#media-list [data-a=done]').click();
    assert(!q('.media-note'),'another day in the same session has its own draft');
    draft('Yesterday');
    const part=await buildPeriodExportObj(TODAY,TODAY);
    assert(!JSON.stringify(part).includes('Yesterday')&&!part.days[TODAY].media[0].note,'no drafts in backup');
    await safeImportJournal(part);
    goEditDay(TODAY);assert(!q('.media-note'),'replace clears only the imported date');
    goEditDay(offset(-1));assert(q('.media-note').value==='Yesterday','other draft survives import');
    q('.media-note-save').click();
    assert(disk().days[offset(-1)].media[0].note==='Yesterday'&&!disk().days[TODAY].media[0].note,'review isolation');
    """)


def dash_history(p):
    js(p, """
    const row=(name,status,id,sessionId,cat='read')=>({...record(name,status,cat),id,sessionId});
    const old=(name,status,cat='read')=>({title:name,status,cat});
    const days={
      '2023-12-27':{media:[old('Legacy','active')]},
      '2023-12-28':{media:[old(' legacy ','pause'),old('Legacy','active','watch')]},
      '2023-12-29':{media:[old('LEGACY','active'),row('Same','active','dec','s'),old('History','active')]},
      '2023-12-30':{media:[{...old('History','active'),id:'dm_legacy_root',sessionId:'legacy-root'}]},
      '2024-01-02':{media:[row('New name','pause','jan','legacy-root'),row('Same','done','jandone','s')]},
      '2024-03-30':{media:[row('Same','active','restart','repeat')]},
      '2024-04-01':{media:[row('New name','done','aprdone','legacy-root'),row('Same','active','aprst','repeat'),row('Same','done','again','separate')]},
      '2024-04-02':{media:[row('Same','done','future','repeat')]}
    };
    await safeImportJournal({days});
    const before=JSON.stringify(S.days);
    const projection=(from,through)=>mediaDashboardRows(S.days,{from,through});
    const december=projection('2023-12-01','2023-12-31');
    assert(december.filter(m=>m.name.toLowerCase().trim()==='legacy').length===2,'fold old copies only per category');
    assert(december.find(m=>m.id==='dec').status==='active'&&!december.some(m=>m.status==='done'),'completion reserved for January');
    const january=projection('2024-01-01','2024-01-31');
    assert(january.length===2&&january.some(m=>m.id==='jandone'),'activity in range only');
    const allTime=projection(null,TODAY);
    assert(allTime.filter(m=>m.name==='Same').length===3&&allTime.find(m=>m.sessionId==='repeat').status==='active','same name histories, future excluded');
    assert(!allTime.some(m=>m.name==='History')&&allTime.find(m=>m.id==='aprdone').status==='done','older legacy copies hidden after explicit rename and finish');
    assert(before===JSON.stringify(S.days),'projection does not modify days');
    await renderDash();
    assert(q('#mdash-next').disabled,'future month disabled');
    q('.mdash-cat-hdr').click();
    assert(all('.mdash-item').length===3&&all('.mdash-group[data-status=done]').length===1,'April UI');
    q('#mdash-prev').click();assert(all('.mdash-item').length===1&&q('.mdash-group').dataset.status==='active','March UI');
    await renderDash();
    assert(all('.mdash-item').length===1&&q('.mdash-period span').textContent.includes('2024'),'period and category survive rerender');
    q('[data-mp=year]').click();
    assert(q('#mdash-next').disabled&&q('.mdash-period span').textContent==='2024','present year');
    q('#mdash-prev').click();
    assert(q('.mdash-period span').textContent==='2023'&&all('.mdash-item').length===3&&!q('.mdash-group[data-status=done]'),'December work remains in 2023');
    q('#mdash-next').click();
    assert(q('.mdash-period span').textContent==='2024'&&all('.mdash-item').length===4&&q('.mdash-group[data-status=done]'),'year boundary');
    """)


def dash_active_unique(p):
    js(p, """
    const older=offset(-7),yesterday=offset(-1);
    const media=(name,status,cat,id,sessionId=id)=>({...record(name,status,cat),id,sessionId});
    await safeImportJournal({days:{
      [older]:{media:[
        {title:'BD3',cat:'play',status:'progress'},
        media('Та сама  книжка','active','read','book1')
      ]},
      [yesterday]:{media:[
        media('bd3','active','play','game1'),
        media('BD3','done','play','game2'),
        media('BD3','active','watch','film1'),
        media('Та сама книжка','active','read','book2')
      ]},
      [TODAY]:{media:[
        media('BD3','active','play','game3','game1'),
        media('BD3','active','play','game4'),
        media('BD3','done','play','game5')
      ]}
    }});
    const before=JSON.stringify(S.days);
    const items=mediaDashboardRows(S.days,{through:TODAY});
    const games=items.filter(m=>m.cat==='play'&&m.status==='active');
    assert(games.length===1&&games[0].date===TODAY,'one game across legacy, new starts and continuation');
    assert(items.filter(m=>m.cat==='read'&&m.status==='active').length===1,'same book with repeated whitespace');
    assert(items.filter(m=>m.cat==='play'&&m.status==='done').length===2,'completed histories stay separate');
    assert(items.some(m=>m.cat==='watch'&&m.status==='active'&&m.name==='BD3'),'same title in another category');
    assert(mediaDashboardRows(S.days,{through:older}).some(m=>m.cat==='play'&&m.date===older),'older period unaffected');
    assert(JSON.stringify(S.days)===before,'daily snapshots untouched');
    await renderDash();
    q('[data-mp=all]').click();
    q('.mdash-cat-hdr[data-cat=play]').click();
    const category=q('#mdash-list-play');
    assert(category.querySelectorAll('.mdash-item').length===3,'two completions and one active in the dashboard');
    assert(q('.mdash-cat-hdr[data-cat=play] .mdash-count').textContent==='3','count matches visible unique rows');
    """)


def dash_volume(p):
    p.set_viewport_size({'width':320,'height':750})
    js(p, """
    const long='Дуже довга назва '.repeat(12);
    const days={};
    for(let i=0;i<365;i++)days[offset(-i)]={media:[
      {...record(long+i,'done','read'),rating:5,note:'Рядок один\\nРядок два'},
      record('Фільм '+i,'active','watch')
    ]};
    await safeImportJournal({days});q('[data-page=dash]').click();await renderDash();
    q('[data-mp=all]').click();
    assert(!q('.mdash-item')&&all('.mdash-count').map(el=>el.textContent).join()==='365,365','counts without rendering rows');
    q('.mdash-cat-hdr[data-cat=read]').click();
    assert(all('.mdash-item').length===5&&q('.mdash-pages [role=status]').textContent==='1 / 73','page size');
    q('[data-media-page-step="1"]').click();
    assert(q('.mdash-name').textContent===long+'5','next page');
    q('[data-media-page-step="-1"]').click();
    q('#mdash-ch').click();
    """)
    p.locator('.mdash-item-summary').first.tap()
    js(p, """
    assert(q('.mdash-item').open&&q('.mdash-full-title').textContent.endsWith('0'),'full title on tap');
    assert(q('.mdash-item time').textContent.endsWith('.2024')&&q('.mdash-note').textContent.includes('Рядок два'),'date and review');
    assert(q('.mdash-item [role=img]').getAttribute('aria-label').endsWith('5 / 5'),'rating');
    assert(document.documentElement.scrollWidth===innerWidth,'no overflow at 320px');
    q('.mdash-cat-hdr[data-cat=watch]').click();
    assert(all('.mdash-item').length===5&&q('.mdash-name').textContent==='Фільм 0','new category page');
    """)


def entries_media(p):
    js(p, """
    const a=offset(-2),b=offset(-1);
    await safeImportJournal({days:{
      [a]:{media:[{...record('Стара назва','active','read'),id:'a',sessionId:'book'}]},
      [b]:{media:[{...record('Нова назва <img>','done','read'),id:'b',sessionId:'book',rating:4,note:'Довгий текст '.repeat(30)+'Котобус <script>'}]}
    }});
    """)
    p.tap('[data-page=notes]')
    p.tap('#notes-search-btn')
    p.fill('#notes-search-input','котобус')
    js(p, """
    assert(all('.nday-compact').length===1&&q('.nday-compact').dataset.k===offset(-1),'review search');
    assert(q('.media-read-note').textContent.includes('Котобус <script>')&&q('.media-read-note').textContent.startsWith('…'),'matching excerpt');
    assert(q('.media-read-row').textContent.includes('Нова назва <img>')&&!q('.media-read-row img,.media-read-row script'),'escaped title');
    assert(q('.media-read-rating').textContent==='⭐⭐⭐⭐','rating visible');
    """)
    p.fill('#notes-search-input','стара назва')
    js(p, """
    assert(all('.nday-compact').length===1&&q('.nday-compact').dataset.k===offset(-2),'past title remains searchable');
    assert(q('.media-read-status').textContent.includes('В процесі'),'daily status');
    const before=JSON.stringify(S.days);
    openDrawer(offset(-1));
    assert(q('#drawer-content .media-read-rating').textContent==='⭐⭐⭐⭐','calendar rating');
    closeDrawer();
    const earlier=renderMemoryDay(readMemoryDay(S,offset(-2)));
    const later=renderMemoryDay(readMemoryDay(S,offset(-1)));
    assert(earlier.includes('Стара назва')&&!earlier.includes('Котобус')&&later.includes('Котобус'),'individual memory days');
    assert(before===JSON.stringify(S.days),'reading does not alter media');
    """)
    p.evaluate("document.querySelector('#lang-en-btn').click()")
    p.wait_for_function("_writeReady && getLang()==='en'")
    js(p, """
    await renderDash();
    assert(q('[data-mp=all]').textContent==='All time'&&q('#mdash-prev').getAttribute('aria-label')==='Previous period','English dashboard');
    """)


def ai_media_prompts(p):
    js(p, """
    const sent=[];
    callGemini=async prompt=>{sent.push(prompt);return 'Synthetic summary'};
    q('#ai-day-btn').click();
    assert(sent.length===0,'AI disabled');
    setAiEnabled(true);
    addSummaryEntry('PUBLIC');
    const hidden=addSummaryEntry('HIDDEN_X');
    toggleSummaryEntryDigest(hidden.id);
    day().media=[
      {...record('BOOK_X','done','read'),rating:5,note:'REVIEW_X',id:'ENTRY_X',sessionId:'SESSION_X'},
      record('Paused_X','pause'),record('Planned_X','planned','play')
    ];
    const month='2024-03';
    for(let i=1;i<=15;i++){
      const rows=[{...record('BOOK_X',i===1?'done':'active','read'),id:'entry'+i,sessionId:'book'}];
      if(i===2)rows.push(record('Other','active','read'));
      if(i===3)rows.push(record('Plan','planned','watch'),record('Pause','pause','play'));
      day(offset(-i)).media=rows;
    }
    day(offset(-4)).media.push({...record('Movie','done','watch'),id:'watch1',sessionId:'a'});
    day(offset(-5)).media.push({...record('Movie','done','watch'),id:'watch2',sessionId:'a'});
    day(offset(-5)).media.push({...record('Movie','done','watch'),id:'watch3',sessionId:'b'});
    day(offset(-4)).media.push(record('Game','active','play'));
    markNow();
    for(let i=1;i<=15;i++)day(offset(-i)).digest='SYNTHETIC';
    const privateText=/REVIEW_X|ENTRY_X|SESSION_X|HIDDEN_X/;
    for(const lang of ['uk','en']){
      S.settings.lang=lang;
      q('#ai-day-btn').click();await Promise.resolve();
      const digest=buildDigestPrompt(day(),TODAY).prompt;
      for(const prompt of [sent.at(-1),digest]){
        assert(prompt.includes('BOOK_X')&&prompt.includes('Paused_X')&&prompt.includes('Planned_X'),'media titles '+lang);
        assert(!privateText.test(prompt),'no review, identifiers or hidden message');
      }
      const result=await generateMonthPanorama(month);
      const prompt=sent.at(-1);
      assert(result.ok&&!privateText.test(prompt)&&!prompt.includes('read:15'),'safe panorama');
      assert(prompt.includes(lang==='en'?'Reading — days with activity: 15, completions: 1':'Читання — днів активності: 15, завершень: 1'),'reading days and completions');
      assert(prompt.includes(lang==='en'?'Watching — days with activity: 2, completions: 2':'Перегляд — днів активності: 2, завершень: 2'),'distinct completed histories');
      assert(prompt.includes(lang==='en'?'Gaming — days with activity: 1, completions: 0':'Ігри — днів активності: 1, завершень: 0'),'pause and plan excluded');
    }
    """)


def ai_media_changes(p):
    js(p, """
    setAiEnabled(true);
    addSummaryEntry('Visible');
    day().media=[{...record('Original','done'),note:'REVIEW_X',rating:2,id:'MEDIA_ID',sessionId:'SESSION_ID'}];
    markNow();
    day().digest='Saved digest';
    S.rollups={'2024-04':'April','2023-08':'Unrelated'};
    S.aiRollupDependencies={'2024-04':['2024-04'],'2023-08':['2023-08']};
    markNow();renderMediaList();
    const rev=S.aiSourceRevision;
    const source=aiSources();
    assert(!/MEDIA_ID|SESSION_ID|REVIEW_X/.test(source),'internal data excluded from media dependencies');
    const summary=aiRequestGuard(TODAY),digest=aiRequestGuard(TODAY,'digest'),period=aiRequestGuard();
    const output=q('#ai-day-result');
    output.style.display='block';
    q('#media-list [data-s="5"]').click();
    q('.media-note-trigger').click();q('.media-note').value='UPDATED';q('.media-note-save').click();
    summary();digest();period();
    assert(S.aiSourceRevision===rev&&day().digest==='Saved digest'&&S.rollups['2024-04']==='April','rating and review preserve AI');
    assert(disk().days[TODAY].media[0].note==='UPDATED'&&day().media[0].rating===5,'local updates saved');
    q('#media-list [data-a=active]').click();
    summary();digest();
    assert(day().digest==='Saved digest'&&output.style.display==='block'&&!S.rollups['2024-04'],'completion affects only panorama');
    assert(S.aiLegacyHistory.rollups['2024-04']==='April'&&S.rollups['2023-08']==='Unrelated','selective invalidation');
    const cancelled=guard=>{try{guard();return false}catch(e){return e.code==='aborted'}};
    assert(cancelled(period),'stale panorama request rejected');
    q('[data-media-edit]').click();q('.entry-inline-edit input').value='New';q('.entry-inline-action.save').click();
    assert(cancelled(summary)&&cancelled(digest)&&!day().digest&&output.style.display==='none','title invalidates both requests');
    assert(S.aiLegacyHistory.days[TODAY]==='Saved digest','retire old digest');
    """)


def media_access(p):
    p.tap('.media-ch')
    p.locator('#media-body').evaluate("el=>Promise.all(el.getAnimations().map(anim=>anim.finished)).then(()=>true)")
    p.focus('.media-ch')
    p.keyboard.press('Tab')
    assert p.evaluate("document.activeElement.dataset.mcat==='watch'")
    p.keyboard.press('Tab')
    p.keyboard.press('Enter')
    assert p.get_attribute('[data-mcat=read].media-tab','aria-pressed')=='true'
    p.fill('#media-in','Місто')
    p.press('#media-in','Enter')
    p.tap('#media-list [data-a=done]')
    p.focus('#media-list [data-s="3"]')
    p.keyboard.press('Space')
    assert p.get_attribute('#media-list [data-s="3"]','aria-pressed')=='true'
    assert p.get_attribute('#media-list [data-s="3"]','aria-label').startswith('Обрана оцінка — 3 із 5')
    js(p, """
    day(offset(-2)).media=[{...record('Pending','pause','read'),id:'pending',sessionId:'s'}];
    day(offset(-1)).media=[{...record('Another','active','read'),id:'other',sessionId:'r'}];
    renderCarryMedia();
    q('.mcph').click();
    assert(q('[data-mcarry=Another]').ariaLabel.includes('Another')&&q('[data-mcarry=Pending]').ariaLabel.includes('Pending'),'identified continuation buttons');
    """)
    for width in [320,375,390,430]:
        p.set_viewport_size({'width':width,'height':844})
        js(p, """
        for(const [lang,dark] of [['uk',false],['en',true],['en',false],['uk',true]]){
          S.settings.lang=lang;applyTheme(dark);applyI18n();renderMediaList();renderCarryMedia();
          assert(q('#media-in').ariaLabel===(lang==='en'?'Media title':'Назва медіа'),'input label');
          assert(q('#media-add-btn').ariaLabel===(lang==='en'?'Add media':'Додати медіа'),'add label');
          assert(q('#media-list [data-s="3"]').ariaLabel.includes(lang==='en'?'3 out of 5':'3 із 5'),'star label');
          for(const size of [16,22]){
            document.documentElement.style.fontSize=size+'px';
            const card=q('#media-card'),body=q('#media-body');
            const desc=lang+' '+innerWidth+' '+size;
            assert(body.scrollWidth<=body.clientWidth+1&&card.scrollWidth<=card.clientWidth+1,'content fits '+desc);
            assert(q('.media-reveal').scrollHeight<=body.clientHeight+1,'height '+desc);
            assert(all('.media-star').every(b=>b.offsetWidth===32&&b.offsetHeight>=44),'compact star area '+desc);
            assert(q('.media-stars').offsetTop-(q('.media-item-header').offsetTop+q('.media-item-header').offsetHeight)<=8,'compact heading '+desc);
            const add=q('.media-note-add'),bg=node=>getComputedStyle(node).backgroundColor;
            assert(add&&bg(add)!=='rgba(0, 0, 0, 0)','highlighted comment action '+desc);
          }
        }
        """)
    p.set_viewport_size({'width':320,'height':844})
    p.tap('#media-list .media-note-add')
    js(p,"""
      const buttons=all('#media-list .media-note-actions button');
      assert(buttons.every(button=>{
        const range=document.createRange();
        range.selectNodeContents(button);
        return range.getClientRects().length===1;
      }),'comment labels fit on one line');
    """)
    p.fill('#media-list .media-note','Test comment')
    p.tap('#media-list .media-note-cancel')
    assert p.locator('#media-list .media-note-add').is_visible()
    p.tap('#media-list .media-note-add')
    p.fill('#media-list .media-note','Saved comment')
    p.tap('#media-list .media-note-save')
    assert p.inner_text('#media-list .media-note-line')=='Saved comment'
    p.tap('[data-page=dash]')
    p.focus('#mdash-ch')
    p.keyboard.press('Enter')
    assert p.get_attribute('#mdash-ch','aria-expanded')=='true'
    p.tap('.mdash-cat-hdr')
    for width in [320,375,390,430]:
        p.set_viewport_size({'width':width,'height':844})
        js(p, """
        const card=q('#media-dash-card');
        assert(card.scrollWidth<=card.clientWidth+1&&q('.mdash-name').clientWidth>0,'dashboard width '+innerWidth);
        """)
    p.focus('#mdash-ch')
    p.keyboard.press('Space')
    assert p.get_attribute('#mdash-ch','aria-expanded')=='false'


def retry_other_modules(p):
    for action in ['status','summary']:
        if action=='summary':
            p.reload();ready(p)
        js(p,"""
        const action='"""+action+"""';
        if(action==='status'){
          q('.media-ch').click();q('#media-in').value='Sol';q('#media-add-btn').click();
          q('#media-list [data-a=done]').click();
        }
        q('#media-list .media-note-trigger').click();
        const field=q('#media-list textarea');
        field.value=action;field.dispatchEvent(new Event('input'));
        const original=Storage.prototype.setItem;
        try{
          Storage.prototype.setItem=function(k,v){
            if(k===SK)throw new DOMException('Storage full','QuotaExceededError');
            return original.apply(this,arguments)
          };
          if(action==='status')q('#status-chips [data-status]').click();
          else{summaryEl.value='Msg';submitSummaryEntry()}
        }finally{Storage.prototype.setItem=original}
        q('#err-dlg .ob-next').click();
        assert(flushAutosave(),'storage restored');
        const stars=action==='status'?4:3;
        q('#media-list [data-s="'+stars+'"]').click();
        q('#media-list .media-note-save').click();
        const saved=disk().days[TODAY].media[0];
        assert(saved.rating===stars&&saved.note===action,'retry without rerender');
        """)


def hints_and_rating(p):
    js(p,"""
    const days={};
    for(let i=1;i<=40;i++)days[offset(-i)]={media:[record('Title '+i)]};
    days[offset(-41)]={media:[record('Title   1')]};
    await safeImportJournal({days});renderToday();q('.media-ch').click();
    const hints=()=>all('#media-carry-wrap [data-mcarry]');
    assert(hints().length===3,'compact');
    q('[data-media-more]').click();
    assert(hints().length===40,'legacy dedup');
    q('[data-media-more]').click();
    hints()[0].click();q('#media-list [data-a=done]').click();
    assert(!mediaDashboardRows(S.days,{through:TODAY}).some(m=>m.name==='Title   1'),'no stale item');
    const stars=q('#media-list [data-s="5"]');
    stars.click();stars.click();
    assert(disk().days[TODAY].media[0].rating===0&&stars.ariaPressed==='false','clear');
    const add=v=>{q('#media-in').value=v;q('#media-add-btn').click()};
    add('Title   1');add('Café');add('Cafe\\u0301');
    assert(day().media.length===2,'normalized');
    """)


def protect_edits(p):
    p.tap('.media-ch')
    p.fill('#media-in','Film')
    p.tap('[data-page=settings]')
    raw=json.dumps({'days':{'2024-04-01':{'summary':'Another entry'}}}).encode()
    file={'name':'one.json','mimeType':'application/json','buffer':raw}
    p.set_input_files('#import-file',file)
    p.wait_for_selector('#err-dlg-text')
    assert 'незбережених' in p.inner_text('#err-dlg-text')
    p.tap('#err-dlg .ob-skip')
    p.wait_for_function("!document.querySelector('#import-file').disabled")
    p.tap('[data-page=today]')
    assert p.input_value('#media-in')=='Film'
    p.tap('#media-add-btn')
    p.tap('[data-media-edit]')
    p.fill('#media-list input','New film')
    p.tap('.media-tab[data-mcat=play]')
    p.tap('.media-tab[data-mcat=watch]')
    assert p.input_value('#media-list input')=='New film'
    p.tap('#media-list .entry-inline-action.save')
    p.tap('#media-list [data-a=done]')
    p.tap('.media-note-trigger')
    p.fill('#media-list textarea','My review')
    p.tap('[data-page=settings]')
    p.tap('#lang-en-btn')
    p.wait_for_selector('#err-dlg-text')
    assert 'Медіа' in p.inner_text('#err-dlg-text')
    p.tap('#err-dlg .ob-skip')
    p.set_input_files('#import-file',file)
    p.wait_for_selector('#err-dlg-text')
    assert 'Медіазаписів' in p.inner_text('#err-dlg-text')
    p.tap('#err-dlg .ob-skip')
    p.wait_for_function("!document.querySelector('#import-file').disabled")
    assert p.input_value('#media-list textarea')=='My review'
    js(p,"assert(disk().days[TODAY].media[0].name==='New film','rename persisted')")


cases=[retry_other_modules,hints_and_rating,protect_edits,reader,screens,chronology,invalid,recovery,archives,daily_use,drafts,pagination,failed_write,
       sessions,same_title,legacy_history,period_history,identity_conflicts,failed_carry,history_drafts,
       dash_history,dash_active_unique,dash_volume,entries_media,
       ai_media_prompts,ai_media_changes,media_access]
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
