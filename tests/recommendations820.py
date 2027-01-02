"""82.0–82.4 · Recommendation storage, dashboard, records and accessibility. Run with --webkit or Chromium."""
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
      click('#rec-archive-hdr');click('.rec-delete-btn');click('#err-dlg .ob-next');
      await Promise.resolve();await Promise.resolve();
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


def today_drafts(p):
    p.tap('#rec-ch')
    p.fill('#rec-input','Watch draft')
    p.tap('.rec-cat-btn[data-rcat=read]')
    assert p.input_value('#rec-input')==''
    p.fill('#rec-input','Read draft')
    js(p,"goEditDay(addDaysKey(TODAY,-1))")
    assert p.input_value('#rec-input')==''
    p.fill('#rec-input','Yesterday draft')
    js(p,"goEditDay(TODAY)")
    assert p.input_value('#rec-input')=='Read draft'
    p.tap('.rec-cat-btn[data-rcat=watch]')
    assert p.input_value('#rec-input')=='Watch draft'
    p.tap('#rec-add-btn')
    assert p.input_value('#rec-input')==''
    p.tap('[data-rec-edit]')
    p.fill('#rec-today-list input','Watch renamed')
    p.tap('.rec-cat-btn[data-rcat=read]')
    assert p.input_value('#rec-input')=='Read draft'
    js(p,"goEditDay(addDaysKey(TODAY,-1))")
    assert p.input_value('#rec-input')=='Yesterday draft'
    js(p,"goEditDay(TODAY)")
    p.tap('.rec-cat-btn[data-rcat=watch]')
    assert p.input_value('#rec-today-list input')=='Watch renamed'
    p.press('#rec-today-list input','Enter')
    js(p,"""check(list()[0].name==='Watch renamed'&&countRecommendationDrafts()===2,'correct record saved');
      const exported=await buildFullExportObj();
      check(!JSON.stringify(exported).includes('Read draft')&&!JSON.stringify(exported).includes('Yesterday draft'),'session only');
    """)


def today_pages(p):
    p.tap('#rec-ch')
    for n in range(1,8):
        p.fill('#rec-input',f'Film {n}')
        p.press('#rec-input','Enter')
    def names():
        return p.locator('.rec-today-name').all_text_contents()
    assert names()==['Film 7']
    assert p.inner_text('#rec-page-controls span')=='3 / 3'
    p.tap('[data-rec-edit]')
    p.fill('#rec-today-list input','Draft 7')
    p.tap('#rec-prev-page')
    assert names()==['Film 4','Film 5','Film 6']
    p.tap('.rec-cat-btn[data-rcat=read]')
    assert p.locator('#rec-page-controls').is_hidden()
    p.tap('.rec-cat-btn[data-rcat=watch]')
    assert names()==['Film 4','Film 5','Film 6']
    p.tap('#rec-next-page')
    assert p.input_value('#rec-today-list input')=='Draft 7'
    p.press('#rec-today-list input','Escape')
    p.tap('[data-rid]')
    p.wait_for_selector('#err-dlg')
    assert p.inner_text('#err-dlg-text')=='Film 7'
    p.tap('#err-dlg .ob-skip')
    assert names()==['Film 7']
    p.tap('[data-rid]')
    p.tap('#err-dlg .ob-next')
    assert names()==['Film 4','Film 5','Film 6']
    assert p.inner_text('#rec-page-controls span')=='2 / 2'
    js(p,"""
      check(list().length===6,'delete only after confirmation');
      const last=list().slice(3);
      last.forEach(row=>check(commitRecommendation(TODAY,'complete',row),'dashboard completion'));
      check(q('#rec-page-controls').hidden&&all('.rec-today-item').length===3,'clamped on completion');
    """)


def draft_import_and_language(p):
    p.tap('#rec-ch')
    p.fill('#rec-input','Composer')
    p.tap('#rec-add-btn')
    p.tap('[data-rec-edit]')
    p.fill('#rec-today-list input','Edited name')
    p.fill('#rec-input','Unsaved new')
    js(p,"""
      const other=addDaysKey(TODAY,-1);
      goEditDay(other);q('#rec-input').value='Other day';goEditDay(TODAY);
      check(countRecommendationDrafts()===3,'all scopes');
      check(countRecommendationDrafts({[TODAY]:{}})===2,'replacement scope');
    """)
    p.tap('[data-page=settings]')
    p.tap('#lang-en-btn')
    assert 'чернетки рекомендацій' in p.inner_text('#err-dlg-text')
    p.tap('#err-dlg .ob-skip')
    p.tap('[data-page=today]')
    assert p.input_value('#rec-input')=='Unsaved new'
    assert p.input_value('#rec-today-list input')=='Edited name'
    incoming={'days':{'2024-04-02':{'summary':'Replacement'}}}
    raw={'name':'replacement.json','mimeType':'application/json','buffer':json.dumps(incoming).encode()}
    p.set_input_files('#import-file',raw)
    assert '— 2.' in p.inner_text('#err-dlg-text')
    p.tap('#err-dlg .ob-skip')
    p.wait_for_function("!document.querySelector('#import-file').disabled")
    assert p.input_value('#rec-input')=='Unsaved new'
    assert p.input_value('#rec-today-list input')=='Edited name'
    p.set_input_files('#import-file',raw)
    p.tap('#err-dlg .ob-next')
    p.wait_for_function("!document.querySelector('#import-file').disabled")
    js(p,"document.querySelector('#err-dlg .ob-next')?.click()")
    assert p.input_value('#rec-input')==''
    assert p.locator('#rec-today-list input').count()==0
    js(p,"goEditDay(addDaysKey(TODAY,-1))")
    assert p.input_value('#rec-input')=='Other day'
    js(p,"""
      const backup=await wipeAllData({undoable:true});renderAfterWipe();
      check(!q('#rec-input').value&&!countRecommendationDrafts(),'wipe');
      await undoWipe(backup);renderAfterWipe();goEditDay(addDaysKey(TODAY,-1));
      check(!q('#rec-input').value&&!countRecommendationDrafts(),'wipe undo does not revive cleared text');
    """)


def today_long_name(p):
    name='📖 https://example.test/'+('abcdefghijklmnop'*35)
    p.set_viewport_size({'width':320,'height':768})
    p.tap('#rec-ch')
    p.fill('#rec-input',name)
    p.tap('#rec-add-btn')
    p.locator('#rec-body').evaluate("(body)=>body.style.fontSize='22px'")
    js(p,"""
      const box=q('.rec-today-item').getBoundingClientRect();
      const bounds=all('.rec-today-item button').map(b=>b.getBoundingClientRect());
      check(bounds.every(r=>r.right<=box.right&&r.left>=box.left)&&box.right<=innerWidth,'buttons fit');
      check(q('.rec-today-name').scrollWidth<=q('.rec-today-name').clientWidth+1,'url wraps');
    """)
    p.tap('[data-rec-edit]')
    assert p.input_value('#rec-today-list input')==name
    p.fill('#rec-today-list input',name+' ✨')
    p.press('#rec-today-list input','Enter')
    assert p.inner_text('.rec-today-name')==name+' ✨'
    p.tap('[data-rid]')
    js(p,"check(q('#err-dlg-text').scrollWidth<=q('#err-dlg-text').clientWidth+1,'long name in confirmation')")
    p.tap('#err-dlg .ob-skip')
    p.reload()
    ready(p)
    assert p.inner_text('.rec-today-name')==name+' ✨'


def dash_pagination(p):
    js(p,"""
      await renderDash();click('#recdash-ch');
      const body=q('#recdash-body'),bucket=key=>q('.rec-dash-cat-hdr[data-rcat="'+key+'"]'),
        rows=key=>all('#rec-dash-'+key+'-list .rec-item'),
        pager=(key,delta)=>q('.rec-page-btn[data-cat="'+key+'"][data-dir="'+delta+'"]'),
        range=key=>q('#rec-dash-'+key+'-list .event-page-label')?.textContent,
        name=row=>row.querySelector('.rec-item-title').textContent;
      check(body.textContent.includes(t('rec_empty'))&&!bucket('archive'),'0');
      for(const size of [1,5,6,10,11,20,365]){
        const rowsForToday=Array.from({length:size},(_,i)=>rec('rec'+i,'Film '+(i+1)));
        const archive=Array.from({length:size},(_,i)=>({...rec('archive'+i,'Archive '+(i+1)),done:true,doneDate:TODAY}));
        day().recs=[...rowsForToday,...archive];markNow();
        recDashView.category=null;recDashView.archive=false;recDashView.pages.clear();
        q('#rec-dash-card').refreshRecommendations();
        check(!rows('archive').length&&!rows('watch').length,'lazy '+size);
        bucket('watch').click();bucket('archive').click();
        check(rows('watch').length===Math.min(size,5)&&rows('archive').length===Math.min(size,5),'first page');
        check(name(rows('watch')[0])==='Film '+size&&name(rows('archive')[0])==='Archive '+size,'newest first');
        check(q('#recdash-body-wrap').clientHeight>=body.clientHeight,'no height cap');
        if(size<=5){check(!pager('archive',1)&&!pager('watch',1),'no pager');continue;}
        check(range('watch')==='1–5 з '+size&&pager('watch',-1).disabled,'first range');
        pager('watch',1).click();
        check(range('archive')==='1–5 з '+size,'archive page independent');
        const end=Math.min(10,size),expected=end===6?'6':'6–'+end;
        check(range('watch')===expected+' з '+size,'correct start');
        while(!pager('archive',1).disabled)pager('archive',1).click();
        check(name(rows('archive').at(-1))==='Archive 1','last archive row');
        check(rows('archive').length<=5,'only visible archive rows');
        pager('archive',-1).click();
        check(name(rows('archive').at(-1))!=='Archive 1','Back works immediately');
      }
    """)


def dash_actions(p):
    js(p,"""
      const older='2023-12-01',yesterday='2024-04-01';
      day().recs=[rec('early','Earlier today'),rec('later','Later today')];
      S.days[older]={recs:[{...rec('early','Old active'),addedDate:older},
        {...rec('saved','Old done'),addedDate:older,done:true,doneDate:'2024-04-02'}]};
      S.days[yesterday]={recs:[{...rec('finished','Yesterday done'),addedDate:yesterday,done:true,doneDate:yesterday},
        {...rec('unknown','Unknown completion'),addedDate:yesterday,done:true}]};
      markNow();renderToday();
    """)
    p.tap('[data-page=dash]')
    p.tap('#recdash-ch')
    p.tap('.rec-dash-cat-hdr[data-rcat=watch]')
    assert p.locator('#rec-dash-watch-list .rec-item-title').all_text_contents()==['Later today','Earlier today','Old active']
    assert p.locator('#rec-dash-watch-list time').last.inner_text()=='01.12.2023'
    p.tap('#rec-archive-hdr')
    archive=p.locator('#rec-dash-archive-list')
    assert archive.locator('.rec-item-title').all_text_contents()==['Old done','Yesterday done','Unknown completion']
    p.locator('#rec-dash-watch-list .rec-item-title').first.tap()
    edit=p.locator('#rec-dash-watch-list .entry-inline-edit input')
    edit.fill('Edited dashboard title')
    js(p,"""
      const reset=fail();click('#rec-dash-watch-list .entry-inline-action.save');reset();
      check(q('#rec-dash-watch-list input').value==='Edited dashboard title'&&q('#err-dlg'),'rename retry');
    """)
    p.tap('#err-dlg .ob-next')
    edit.press('Enter')
    assert archive.locator('.rec-item').count()==3
    assert p.locator('#rec-dash-watch-list .rec-item-title').first.inner_text()=='Edited dashboard title'
    archive.locator('.rec-restore-btn').first.tap()
    assert archive.is_visible()
    assert archive.locator('.rec-item').count()==2
    js(p,"""
      const returned=disk().days['2023-12-01'].recs.find(r=>r.id==='saved');
      check(!returned.done&&returned.doneDate===null&&returned.addedDate==='2023-12-01','same record restored');
      check(!day().media?.length,'no media link');
    """)
    archive.locator('.rec-delete-btn').first.tap()
    p.tap('#err-dlg .ob-skip')
    assert archive.locator('.rec-item').count()==2
    archive.locator('.rec-delete-btn').first.tap()
    p.tap('#err-dlg .ob-next')
    assert archive.locator('.rec-item-title').all_text_contents()==['Unknown completion']
    assert p.inner_text('[data-rec-count]')=='4'
    p.tap('[data-page=today]')
    p.tap('[data-page=dash]')
    assert archive.is_visible()
    p.set_viewport_size({'width':320,'height':768})
    js(p,"""
      const row=q('#rec-dash-watch-list .rec-item-title');
      row.textContent='https://example.test/'+('a'.repeat(240));
      for(const item of all('#rec-dash-card .rec-item')){
        const bounds=item.getBoundingClientRect();
        check(bounds.right<=innerWidth&&item.scrollWidth<=item.clientWidth+1,'narrow row');
        check([...item.querySelectorAll('button')].every(b=>b.getBoundingClientRect().right<=bounds.right),'buttons fit');
      }
    """)


def dash_clamp_and_retry(p):
    js(p,"""
      day().recs=[...Array.from({length:11},(_,i)=>rec('v'+i,'Active '+(i+1))),
        ...Array.from({length:6},(_,i)=>({...rec('d'+i,'Done '+(i+1)),done:true,doneDate:TODAY}))];
      markNow();await renderDash();click('#recdash-ch');
      click('.rec-dash-cat-hdr[data-rcat=watch]');click('#rec-archive-hdr');
      click('.rec-page-btn[data-cat=watch][data-dir="1"]');
      click('.rec-page-btn[data-cat=watch][data-dir="1"]');
      check(q('#rec-dash-watch-list .event-page-label').textContent==='11 з 11','last active range');
      click('#rec-dash-watch-list .rec-check');
      check(q('#rec-dash-watch-list .event-page-label').textContent==='6–10 з 10','clamped active');
      click('.rec-page-btn[data-cat=watch][data-dir="-1"]');
      check(q('#rec-dash-watch-list .event-page-label').textContent==='1–5 з 10','Back once');
      click('.rec-page-btn[data-cat=archive][data-dir="1"]');
      const restore=q('.rec-restore-btn'),before=localStorage.getItem(SK),unfail=fail();
      restore.click();unfail();
      check(before===localStorage.getItem(SK)&&restore.isConnected,'failed restore leaves same page');
      click('#err-dlg .ob-next');
      restore.click();
      check(q('#rec-dash-archive-list').classList.contains('open'),'archive stays expanded');
      check(q('[data-rec-count]').textContent==='11','counter after restore');
      click('.rec-restore-btn');
      check(q('#rec-dash-archive-list .rec-item-title').textContent==='Done 6','clamped archive');
      check(q('#rec-dash-archive-list .rec-item').parentElement.children.length===5,'no unnecessary pager');
    """)


def duplicate_choice(p):
    p.tap('#rec-ch')
    p.fill('#rec-input','A film')
    p.tap('#rec-add-btn')
    p.fill('#rec-input','  A film  ')
    p.tap('#rec-add-btn')
    assert p.get_by_text('Така рекомендація вже є в активних').is_visible()
    p.get_by_role('button',name='Відкрити наявну').tap()
    assert p.locator('#page-dash').evaluate("e=>e.classList.contains('active')")
    assert p.inner_text('#rec-dash-watch-list .rec-item-title')=='A film'
    p.wait_for_function("document.activeElement.matches('#rec-dash-watch-list .rec-item-title')")
    p.tap('[data-page=today]')
    assert p.input_value('#rec-input')=='  A film  '
    p.tap('#rec-add-btn')
    p.get_by_role('button',name='Додати окремо').tap()
    js(p,"check(list().length===2&&list()[0].id!==list()[1].id,'separate deliberate duplicate')")
    p.tap('.rec-cat-btn[data-rcat=read]')
    p.fill('#rec-input','A film')
    p.tap('#rec-add-btn')
    assert not p.locator('#err-dlg').count()
    js(p,"check(list().length===3&&list()[2].cat==='read','other category')")


def duplicate_dialog_layout(p):
    p.tap('#rec-ch')
    p.fill('#rec-input','A film')
    p.tap('#rec-add-btn')
    p.fill('#rec-input','A film')
    for lang in ['uk','en']:
        js(p,f"S.settings.lang='{lang}';applyI18n()")
        for width in [320,375,390,430]:
            p.set_viewport_size({'width':width,'height':660})
            p.tap('#rec-add-btn')
            p.locator('#err-dlg .err-card').evaluate("e=>Promise.all(e.getAnimations().map(anim=>anim.finished)).then(()=>true)")
            js(p,"""
              const footer=q('#err-dlg .ob-foot'),bounds=footer.getBoundingClientRect();
              const rects=Array.from(footer.children,button=>button.getBoundingClientRect());
              check(rects.length===3&&rects.every((r,i)=>
                Math.abs(r.top-rects[0].top)<1&&Math.abs(r.width-rects[0].width)<1&&
                r.height>=44&&r.left>=bounds.left&&r.right<=bounds.right&&
                (!i||r.left>=rects[i-1].right)),'equal buttons on one row');
              check(Math.abs((rects[0].left+rects[2].right)-(bounds.left+bounds.right))<2,'centered');
              check(Array.from(footer.children).every(b=>b.scrollWidth<=b.clientWidth+1),'labels fit');
            """)
            p.keyboard.press('Escape')
            p.wait_for_selector('#err-dlg',state='detached')
            assert p.input_value('#rec-input')=='A film'


def records_find_recommendations(p):
    js(p,"""
      const old=addDaysKey(TODAY,-1);
      const oldDay=day(old);
      const before=aiSources();
      const streak=calcStreakStats().current;
      oldDay.recs=[{...rec('book','Літня читанка <3','read'),addedDate:old,done:true,doneDate:TODAY},
        {...rec('game','Кольоровий світ','play'),addedDate:old}];
      check(!hasRealContent(old)&&!readInsightDay(S,old,TODAY).flags.hasSubmittedData,'not counted as a journal day');
      check(calcStreakStats().current===streak,'streak unchanged');
      check(aiSources()===before,'AI input unchanged');
      day(addDaysKey(TODAY,-2)).summary='Інший день';
      markNow();renderToday();
    """)
    p.tap('[data-page=notes]')
    p.tap('.notes-sw-btn[data-nview=cal]')
    old_cell=p.locator('.cal-day[data-k="2024-04-01"]')
    assert old_cell.locator('.cal-dot').evaluate("e=>e.style.opacity!=='0'")
    assert 'Є рекомендації' in old_cell.get_attribute('aria-label')
    old_cell.focus()
    p.keyboard.press('Enter')
    drawer=p.locator('#drawer-content .rec-day-section')
    assert drawer.locator('.rec-read-title').all_text_contents()==['Літня читанка <3','Кольоровий світ']
    assert drawer.locator('.rec-read-meta').all_text_contents()==['Почитати · Виконано','Пограти · Активна']
    assert drawer.locator('button:visible,input,textarea').count()==0
    assert not p.locator('#drawer-content .drawer-empty').count()
    p.keyboard.press('Escape')
    p.tap('#notes-search-btn')
    p.fill('#notes-search-input','ЛІТНЯ ЧИТАНКА')
    hits=p.locator('.nday-compact')
    assert hits.count()==1
    assert hits.get_attribute('data-k')=='2024-04-01'
    assert hits.locator('.rec-read-title').first.inner_text()=='Літня читанка <3'
    header=hits.locator('.nday-compact-head')
    header.focus()
    p.keyboard.press('Space')
    assert header.get_attribute('aria-expanded')=='false'
    p.keyboard.press('Enter')
    assert header.get_attribute('aria-expanded')=='true'
    assert p.input_value('#notes-search-input')=='ЛІТНЯ ЧИТАНКА'


def memory_recommendations(p):
    js(p,"""
      const month='2024-03-02',year='2023-04-02';
      day(month).recs=[{...rec('month','Memory book','read'),addedDate:month}];
      day(year).recs=[{...rec('year','Memory film','watch'),addedDate:year,done:true,doneDate:'2023-04-10'}];
      markNow();
      const before=JSON.stringify(S),targets=getMemoryTargets(S,TODAY);
      check(targets.length===2&&targets[0].dateKey===month&&targets[1].dateKey===year,'exact dates');
      const view=readMemoryDay(S,month);
      view.recommendations[0].name='Changed copy';
      check(JSON.stringify(S)===before,'detached memory');
      window.memoryBefore=localStorage.getItem(SK);
    """)
    p.tap('#memory-launch')
    assert p.locator('#memory-body .rec-read-title').inner_text()=='Memory book'
    assert p.locator('#memory-body .rec-read-list button:visible').count()==0
    p.tap('#memory-next')
    assert p.locator('#memory-body .rec-read-title').inner_text()=='Memory film'
    assert 'Виконано' in p.inner_text('#memory-body .rec-read-meta')
    p.tap('#memory-close')
    assert p.evaluate("localStorage.getItem(SK)===window.memoryBefore")


def recommendation_keyboard(p):
    panel=p.locator('#rec-panel')
    head=p.locator('#rec-ch')
    assert panel.is_hidden() and head.get_attribute('aria-expanded')=='false'
    head.focus()
    p.keyboard.press('Tab')
    assert not p.evaluate("!!document.activeElement.closest('#rec-panel')")
    head.focus()
    p.keyboard.press('Space')
    assert panel.is_visible() and head.get_attribute('aria-expanded')=='true'
    p.keyboard.press('Tab')
    assert p.evaluate("document.activeElement.matches('.rec-cat-btn[aria-pressed=true]')")
    p.fill('#rec-input','Keyboard film')
    p.press('#rec-input','Enter')
    p.tap('[data-page=dash]')
    for selector in ['#recdash-ch','.rec-dash-cat-hdr[data-rcat=watch]']:
        p.locator(selector).focus()
        p.keyboard.press('Enter')
        assert p.locator(selector).get_attribute('aria-expanded')=='true'
    done=p.locator('.rec-check')
    box=done.bounding_box()
    assert box['width']>=44 and box['height']>=44
    assert 'Keyboard film' in done.get_attribute('aria-label')
    done.focus()
    p.keyboard.press('Space')
    assert p.locator('#rec-archive-hdr').is_visible()
    assert p.evaluate("document.activeElement.id==='recdash-ch'")
    p.locator('#rec-archive-hdr').focus()
    p.keyboard.press('Enter')
    p.locator('.rec-restore-btn').focus()
    p.keyboard.press('Enter')
    assert p.inner_text('[data-rec-count]')=='1'
    p.tap('[data-page=today]')
    head.focus()
    p.keyboard.press('Enter')
    assert panel.is_hidden()
    p.reload()
    ready(p)
    assert panel.is_hidden() and head.get_attribute('aria-expanded')=='false'


def recommendation_english(p):
    p.tap('[data-page=settings]')
    p.tap('#lang-en-btn')
    p.wait_for_function("document.documentElement.lang==='en' && _writeReady")
    p.tap('[data-page=today]')
    p.tap('#rec-ch')
    assert p.locator('#rec-input').get_attribute('aria-label')=='Recommendation title'
    assert p.locator('#rec-add-btn').get_attribute('aria-label')=='Add recommendation'
    assert p.locator('#rec-cat-chips').get_attribute('aria-label')=='Recommendation categories'
    js(p,"""
      day().recs=Array.from({length:6},(_,i)=>rec('en'+i,'English film '+i));
      const old=addDaysKey(TODAY,-1);
      day(old).recs=[{...rec('archive','English archive'),addedDate:old,done:true,doneDate:TODAY}];
      markNow();renderToday();
    """)
    p.tap('[data-page=dash]')
    p.tap('#recdash-ch')
    p.tap('.rec-dash-cat-hdr[data-rcat=watch]')
    assert p.inner_text('#rec-dash-watch-list .event-page-label')=='1–5 of 6'
    assert 'Mark as done' in p.locator('.rec-check').first.get_attribute('aria-label')
    assert 'Archive' in p.inner_text('#rec-archive-hdr')
    p.tap('[data-page=notes]')
    p.tap('#notes-search-btn')
    p.fill('#notes-search-input','english archive')
    assert p.locator('#notes-content .rec-read-meta').inner_text()=='Watch · Done'


def recommendation_text_folds(p):
    p.set_viewport_size({'width':320,'height':768})
    p.tap('#rec-ch')
    p.fill('#rec-input','A short title')
    p.tap('#rec-add-btn')
    p.fill('#rec-input','https://example.test/'+'paragraph'*70)
    p.tap('#rec-add-btn')
    short=p.locator('#rec-today-list .reading-fold').first
    fold=p.locator('#rec-today-list .reading-fold').last
    assert short.locator('button').is_hidden()
    text=fold.locator('.reading-fold-text')
    toggle=fold.locator('button')
    assert text.evaluate("el=>el.classList.contains('is-collapsed')&&getComputedStyle(el).maskImage!=='none'")
    before=text.bounding_box()['height']
    text.tap()
    assert toggle.get_attribute('aria-expanded')=='true'
    assert text.bounding_box()['height']>before
    js(p,"""
      const text=all('#rec-today-list .reading-fold-text').at(-1),range=document.createRange();
      range.selectNodeContents(text);getSelection().removeAllRanges();getSelection().addRange(range);text.click();
      check(!text.classList.contains('is-collapsed'),'copy selection does not toggle');
      getSelection().removeAllRanges();
    """)
    toggle.focus()
    p.keyboard.press('Enter')
    assert toggle.get_attribute('aria-expanded')=='false'
    p.tap('[data-page=dash]')
    p.tap('#recdash-ch')
    p.tap('.rec-dash-cat-hdr[data-rcat=watch]')
    action=p.locator('#rec-dash-watch-list .reading-fold').first
    action.locator('.reading-fold-toggle').tap()
    assert action.locator('.reading-fold-toggle').get_attribute('aria-expanded')=='true'
    action.locator('.rec-item-title').tap()
    assert p.locator('#rec-dash-watch-list .entry-inline-edit input').input_value().startswith('https://example.test/')


def memory_section_paging(p):
    js(p,"""
      const month='2024-03-02',year='2023-04-02',seq=fn=>Array.from({length:6},(_,i)=>fn(i+1));
      const d=day(month);
      d.recs=seq(n=>({...rec('rec'+n,'Memory recommendation '+n,'read'),addedDate:month}));
      d.media=seq(n=>({name:'Memory film '+n,cat:'watch',status:'active'}));
      d.events=seq(n=>({id:'ev'+n,text:'Memory event '+n}));
      d.summaryEntries=seq(n=>({id:'note'+n,type:'text',text:n===1?'Long post '.repeat(130):'Memory post '+n}));
      const chips=Array.from({length:11},(_,i)=>({id:'c_'+String(i+1).padStart(2,'0')}));
      d.emotions=chips.map((chip,i)=>({...chip,comments:i===0?seq(n=>({cid:'c'+n,text:'Memory comment '+n})):[]}));
      d.dayRatings=seq(n=>({v:n,t:'12:00'}));
      S.habits=seq(n=>({id:'h'+n,name:'Memory habit '+n}));
      S.habitLog=Object.fromEntries(seq(n=>['h'+n+'_'+month,true]));
      day(year).summary='Other memory';
      day(year).emotions=chips.slice(0,10);
      markNow();window.before=localStorage.getItem(SK);
    """)
    p.tap('#memory-launch')
    section=lambda key:p.locator(f'#memory-body [data-memory-section="{key}"]')
    recs=section('lbl_recs')
    notes=section('memory_notes')
    assert recs.locator('.rec-read-row').count()==3
    assert notes.locator('.summary-entry').count()==4
    assert notes.locator('.reading-fold-text').first.evaluate("e=>e.classList.contains('is-collapsed')")
    date=p.inner_text('#memory-date')
    checks=[
        ('memory_events','.eitem',3,3,'Memory event 6'),
        ('memory_media','.memory-media-item',3,3,'Memory film 6'),
        ('memory_habits','.memory-habit-row',5,1,'Memory habit 6'),
        ('memory_emotions','.emotion-group-chips .echip',10,1,'11'),
        ('memory_ratings','.memory-rating-chip',5,1,'6'),
        ('lbl_recs','.rec-read-row',3,3,'Memory recommendation 6'),
    ]
    emotions=section('memory_emotions')
    assert emotions.locator('.emotion-from-entry-item').count()==6
    for width in [320,430]:
        p.set_viewport_size({'width':width,'height':812})
        assert emotions.locator('.emotion-group-chips').evaluate("""grid=>{
          const [a,b]=Array.from(grid.children,e=>e.getBoundingClientRect());
          return a.top===b.top&&a.right<b.left&&grid.scrollWidth<=grid.clientWidth;
        }""")
    for key,selector,first_size,last_size,last in checks:
        card=section(key)
        assert card.locator(selector).count()==first_size,key
        card.locator('[data-memory-delta="1"]').tap()
        assert card.locator(selector).count()==last_size,key
        assert last in card.locator(selector).last.inner_text(),key
        assert p.inner_text('#memory-date')==date
    assert notes.locator('.summary-entry').count()==4
    notes.locator('[data-memory-delta="1"]').tap()
    assert notes.locator('.summary-entry-text').all_text_contents()==['Memory post 5','Memory post 6']
    assert recs.locator('.rec-read-row').count()==3
    p.tap('#memory-next')
    assert p.inner_text('#memory-date')!=date
    assert not p.locator('.memory-page-controls').count()
    assert emotions.locator('.echip').count()==10
    p.tap('#memory-back')
    assert recs.locator('.rec-read-title').first.inner_text()=='Memory recommendation 4'
    recs.locator('[data-memory-delta="-1"]').tap()
    assert recs.locator('.rec-read-title').first.inner_text()=='Memory recommendation 1'
    assert notes.locator('.summary-entry').count()==2
    p.tap('#memory-close')
    assert p.evaluate("localStorage.getItem(SK)===window.before")


def memory_paged_assets(p):
    js(p,"""
      const date='2024-03-02',d=day(date),seq=fn=>Array.from({length:6},(_,i)=>fn(i+1));
      setVoiceEnabled(true);
      d.summaryEntries=seq(n=>({id:'voice'+n,type:'voice',audioId:'voice'+n,time:'12:00'}));
      d.photoIds=seq(n=>'photo'+n);
      d.recs=seq(n=>({...rec('rec'+n,'Memory rec '+n),addedDate:date}));
      window.volumeReads=[];window.photoReads=[];window.pendingVoices=[];window.pendingPhotos=[];
      _voiceGet=id=>{volumeReads.push(id);return new Promise(resolve=>pendingVoices.push(resolve));};
      _photoGet=ids=>{photoReads.push(ids);return new Promise(resolve=>pendingPhotos.push(resolve));};
      markNow();check(openMemorySession(),'open memory');
      check(volumeReads.length===4&&photoReads[0].length===5,'first page reads only');
      const oldPhoto=q('#memory-photos'),oldAudio=q('#memory-body [data-memory-audio]');
      click('[data-memory-section="lbl_recs"] [data-memory-delta="1"]');
      check(q('#memory-photos')===oldPhoto&&q('#memory-body [data-memory-audio]')===oldAudio,'unrelated sections untouched');
      click('[data-memory-section="memory_notes"] [data-memory-delta="1"]');
      click('[data-memory-section="memory_photos"] [data-memory-delta="1"]');
      check(!oldPhoto.isConnected&&!oldAudio.isConnected,'old slots detached');
      check(volumeReads.join(',')==='voice1,voice2,voice3,voice4,voice5,voice6','only visible voices');
      check(photoReads.length===2&&photoReads[1].join(',')==='photo6','only visible photos');
      pendingVoices.slice(0,4).forEach(resolve=>resolve(null));
      pendingPhotos[0](Array(5).fill(null));
      await new Promise(resolve=>setTimeout(resolve,30));
      check(!q('#memory-body .memory-media-missing')&&q('#memory-photos .memory-loader'),'ignore stale results');
      pendingPhotos[1]([null]);pendingVoices[4](null);pendingVoices[5](null);
      await new Promise(resolve=>setTimeout(resolve,30));
      check(q('#memory-photos').textContent===t('memory_missing_photo'),'new photo result');
      check(q('#memory-body .memory-media-missing').textContent===t('memory_missing_audio'),'new voice result');
      closeMemorySession();
    """)


def rec_media_start(p):
    p.tap('#media-card .media-ch')
    p.fill('#media-in','Моя чернетка')
    p.tap('#rec-ch')
    p.fill('#rec-input','Дюна')
    p.press('#rec-input','Enter')
    p.fill('#rec-input','Ще одна чернетка')
    button='#rec-today-list .rec-media-btn'
    state=p.evaluate('[localStorage.getItem(SK),JSON.stringify(S)]')
    p.tap(button)
    assert p.input_value('#rec-media-name')=='Дюна'
    assert 'Дивлюсь · Сьогодні' in p.inner_text('#err-dlg-text')
    p.fill('#rec-media-name','Інша назва')
    p.touchscreen.tap(6,70)
    p.wait_for_selector('#err-dlg',state='detached')
    assert p.evaluate('[localStorage.getItem(SK),JSON.stringify(S)]')==state
    p.focus(button)
    p.keyboard.press('Enter')
    p.keyboard.press('Escape')
    p.wait_for_function("document.activeElement?.matches('.rec-media-btn')")
    p.tap(button)
    assert p.input_value('#rec-media-name')=='Дюна'
    p.fill('#rec-media-name','  ')
    assert p.is_disabled('#err-dlg .ob-next')
    p.fill('#rec-media-name','  Дюна 2 ')
    p.tap('#err-dlg .ob-next')
    assert p.input_value('#media-in')=='Моя чернетка'
    assert p.input_value('#rec-input')=='Ще одна чернетка'
    assert p.inner_text('#media-list .media-item-name')=='Дюна 2'
    js(p,"""
      const {media,recs}=disk().days[TODAY],row=media[0];
      check(media.length===1&&row.id&&row.sessionId&&row.status==='active'&&row.cat==='watch','new history');
      check(recs.length===1&&recs[0].name==='Дюна'&&!recs[0].done,'original unchanged');
      check(validateJournal(disk()).days[TODAY].media[0].sessionId===row.sessionId,'backup round trip');
    """)
    p.tap(button)
    p.fill('#rec-media-name','ДЮНА    2')
    assert p.is_disabled('#err-dlg .ob-next') and 'вже є' in p.inner_text('#rec-media-info')
    p.tap('#err-dlg .ob-skip')
    p.reload()
    ready(p)
    js(p,"""
      const row=list()[0];
      check(day().media.length===1&&day().media[0].name==='Дюна 2','reload');
      check(commitRecommendation(TODAY,'rename',row,'Дюна 3'),'rename recommendation');
      check(commitRecommendation(TODAY,'delete',list()[0]),'delete recommendation');
      check(disk().days[TODAY].media[0].name==='Дюна 2','media independent');
    """)


def rec_media_history(p):
    js(p,"""
      const put=(n,id,status='active',cat='read',sessionId=id)=>{
        (day(addDaysKey(TODAY,n)).media??=[]).push({name:'Дюна',id,sessionId,status,cat,note:'old',rating:4});
      };
      put(-5,'older');put(-4,'ended');put(-3,'paused','pause');put(-2,'newer');
      put(-1,'last','done','read','ended');put(-1,'film','active','watch');
      day().recs=[rec('novel','ДЮНА','read')];markNow();
      click('#rec-ch');click('.rec-cat-btn[data-rcat=read]');
    """)
    p.tap('#rec-today-list .rec-media-btn')
    assert p.locator('#rec-media-options label').count()==4
    assert 'Продовжити' in p.inner_text('#err-dlg .ob-next')
    p.locator('#rec-media-options label',has_text='На паузі').tap()
    js(p,"""
      const save=q('#err-dlg .ob-next');save.click();save.click();
      const saved=disk().days[TODAY].media;
      check(saved.length===1&&saved[0].sessionId==='paused'&&saved[0].id!=='paused','specific source and double tap');
      check(saved[0].status==='active'&&!saved[0].note&&!saved[0].rating,'fresh snapshot');
      const history=readMediaSessions(S.days).find(h=>h[0].sessionId==='paused');
      check(history.length===2&&history[1].status==='pause'&&history[1].note==='old','previous day unchanged');
      check(!list()[0].done,'no automatic completion');
    """)
    p.tap('#rec-today-list .rec-media-btn')
    assert p.is_disabled('#err-dlg .ob-next') and p.is_hidden('#rec-media-options')
    p.tap('#err-dlg .ob-x')
    js(p,"""
      click('.media-tab[data-mcat=read]');click('#media-list [data-a=del]');click('#err-dlg .ob-next');
      await new Promise(resolve=>setTimeout(resolve,30));
      check(!day().media.length&&list().length===1,'media deletion independent');
    """)
    p.tap('#rec-today-list .rec-media-btn')
    p.locator('#rec-media-options label').last.tap()
    assert p.inner_text('#err-dlg .ob-next')=='Почати'
    p.tap('#err-dlg .ob-next')
    js(p,"""
      const row=disk().days[TODAY].media[0];
      check(row.cat==='read'&&readMediaSessions(S.days).find(h=>h[0].sessionId===row.sessionId).length===1,'independent restart');
    """)


def rec_media_dashboard(p):
    js(p,"""
      const past=addDaysKey(TODAY,-12);
      day(past).recs=['watch','read','play','listen','todo'].map(cat=>({...rec(cat,'A title',cat),addedDate:past}));
      day(past).recs.push({...rec('archive','Closed'),addedDate:past,done:true,doneDate:TODAY});
      day(past).media=[{name:'A title',id:'book',cat:'read',sessionId:'book-session',status:'active'}];
      markNow();goEditDay(past);window.old=JSON.stringify(disk().days[past]);
    """)
    p.tap('#rec-ch')
    for cat in ['listen','todo']:
        p.tap('.rec-cat-btn[data-rcat='+cat+']')
        assert not p.locator('#rec-today-list .rec-media-btn').count()
    p.tap('.rec-cat-btn[data-rcat=read]')
    p.tap('#rec-today-list .rec-media-btn')
    assert 'Сьогодні' in p.inner_text('#err-dlg-text')
    p.tap('#err-dlg .ob-next')
    p.tap('[data-page=dash]')
    p.tap('#recdash-ch')
    p.tap('#rec-archive-hdr')
    assert not p.locator('#rec-archive-block .rec-media-btn').count()
    for cat in ['listen','todo','watch','play']:
        p.tap('.rec-dash-cat-hdr[data-rcat='+cat+']')
        button=p.locator('#rec-dash-'+cat+'-list .rec-media-btn')
        if cat in ['listen','todo']:
            assert button.count()==0
            continue
        button.tap()
        assert p.is_hidden('#rec-media-options')
        p.tap('#err-dlg .ob-next')
        assert p.locator('#mdash-body .mdash-cat-hdr[data-cat='+cat+']').count()==1
        assert p.inner_text('[data-rec-count]')=='5'
    p.tap('.rec-dash-cat-hdr[data-rcat=read]')
    p.tap('#rec-dash-read-list .rec-media-btn')
    assert p.is_disabled('#err-dlg .ob-next')
    p.tap('#err-dlg .ob-x')
    js(p,"""
      const past=addDaysKey(TODAY,-12),rows=disk().days[TODAY].media;
      check(activeDay===past&&JSON.stringify(disk().days[past])===old,'preserve source date');
      check(rows.map(r=>r.cat).join()==='read,watch,play'&&rows[0].sessionId==='book-session','local today and categories');
      check(new Set(rows.map(r=>r.sessionId)).size===3,'category sessions');
      check(q('#stat-days .statnum').textContent===String(journalDayStats(S).total),'days refreshed');
      goEditDay(TODAY);
      check(q('#media-list .media-item-name').textContent==='A title','today refreshed');
    """)


def rec_media_guards(p):
    js(p,"""
      day().recs=[rec('a','Same'),rec('b','Same')];
      const past=addDaysKey(TODAY,-1);
      day(past).media=[{name:'Same',cat:'watch',status:'active',id:'original',sessionId:'s'}];
      markNow();click('#rec-ch');renderRecList();
      const launch=()=>all('#rec-today-list .rec-media-btn')[1].click();
      launch();day().recs[1].done=true;click('#err-dlg .ob-next');
      check(q('#err-dlg .ob-next').disabled&&!day().media?.length,'stale source');
      click('#err-dlg .ob-x');day().recs[1].done=false;
      launch();day(past).media[0].status='done';click('#err-dlg .ob-next');
      check(q('#err-dlg .ob-next').disabled&&!day().media?.length,'session was finished');
      click('#err-dlg .ob-x');launch();
      const original=todayKey;
      todayKey=()=>addDaysKey(TODAY,1);click('#err-dlg .ob-next');todayKey=original;
      check(q('#err-dlg .ob-next').disabled&&!day().media?.length,'midnight');
      click('#err-dlg .ob-x');launch();
      const before=localStorage.getItem(SK),restore=fail();
      click('#err-dlg .ob-next');restore();
      check(!day().media?.length&&before===localStorage.getItem(SK)&&list().length===2,'failed save rolled back');
      q('#err-dlg .ob-x')?.click();launch();
      check(q('#rec-media-options').hidden,'completed session excluded');
      click('#err-dlg .ob-next');
      check(disk().days[TODAY].media.length===1&&day().media[0].sessionId!=='s','retry');
    """)


def rec_media_layout(p):
    p.tap('[data-page=settings]')
    p.tap('#lang-en-btn')
    p.wait_for_function("document.documentElement.lang==='en' && _writeReady")
    p.tap('[data-page=today]')
    js(p,r"""
      const name='A <test> & "title"\n'+'https://example.test/'+'x'.repeat(250);
      day().recs=[rec('a',name)];
      day(addDaysKey(TODAY,-1)).media=[{name,cat:'watch',status:'active',id:'id',sessionId:'sid'}];
      renderRecList();click('#rec-ch');
    """)
    for w in [320,375,390,430]:
        p.set_viewport_size({'width':w,'height':568 if w==320 else 812})
        js(p,"""
          document.documentElement.style.fontSize=innerWidth<390?'22px':'16px';
          document.documentElement.dataset.theme=innerWidth<390?'dark':'light';
          const row=q('.rec-today-item'),arrow=q('#rec-today-list .rec-media-btn');
          check(row.scrollWidth<=row.clientWidth+1&&arrow.getBoundingClientRect().right<=q('[data-rec-edit]').getBoundingClientRect().left,'row width');
          check(arrow.getAttribute('aria-label').startsWith('Add to media'),'translated action');
        """)
        p.tap('#rec-today-list .rec-media-btn')
        assert p.inner_text('#err-dlg-title')=='Add to media'
        assert p.inner_text('#err-dlg .ob-next')=='Continue'
        assert p.input_value('#rec-media-name').startswith('A <test> & "title"\n')
        js(p,"""
          const card=q('#err-dlg .err-card'),body=q('#err-dlg .ob-body');
          check(card.scrollWidth<=card.clientWidth+1&&body.scrollWidth<=body.clientWidth+1,'modal fits');
          check(q('#err-dlg .ob-next').getBoundingClientRect().bottom<=innerHeight+1,'action visible');
        """)
        p.tap('#err-dlg .ob-skip')
    p.tap('[data-page=dash]')
    p.tap('#recdash-ch')
    p.tap('.rec-dash-cat-hdr[data-rcat=watch]')
    p.set_viewport_size({'width':320,'height':568})
    js(p,"""
      document.documentElement.style.fontSize='22px';
      const row=q('.rec-item');
      check(row.scrollWidth<=row.clientWidth+1&&row.querySelector('.reading-fold').clientWidth>=48,'compact dashboard');
    """)


cases=[lifecycle,identity,validation,files,recovery,failed_write,
       today_drafts,today_pages,draft_import_and_language,today_long_name,
       dash_pagination,dash_actions,dash_clamp_and_retry,duplicate_choice,duplicate_dialog_layout,
       records_find_recommendations,memory_recommendations,recommendation_keyboard,recommendation_english,
       recommendation_text_folds,memory_section_paging,memory_paged_assets,
       rec_media_start,rec_media_history,rec_media_dashboard,rec_media_guards,rec_media_layout]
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
