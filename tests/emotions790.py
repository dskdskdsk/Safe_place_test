"""79.0 import, recovery and AI boundaries, using synthetic journals and local stubs."""
from pathlib import Path
import sys

source = Path(__file__).with_name('regression.py').read_text()
exec(source[:source.index('with sync_playwright() as pw:')], globals())


def migration(p, ctx):
    p.wait_for_function('_writeReady')
    return ev(p, """async () => {
      const k = activeDay;
      const data = {days:{[k]:{
        emotions:[
          {id:'good',comments:[{text:'same',cid:'post'}, {text:'same',cid:'duplicate'}]},
          {id:'good',comments:[{text:'third',cid:'duplicate'}, {text:'fourth'}]},
          {id:'ok',note:'old manual note'}
        ],
        summaryEntries:[{id:'post',text:'msg',emotions:['good',{id:'good',note:'linked'}]}]
      }}};
      const raw = JSON.stringify(data);
      await safeImportJournal(data);
      const first = JSON.stringify(day().emotions);
      await safeImportJournal(data);
      if (first !== JSON.stringify(day().emotions) || raw !== JSON.stringify(data)) throw Error('unstable IDs or mutated input');
      const [good,ok] = day().emotions;
      const ids = good.comments.filter(c=>!c.entryId).map(c=>c.cid);
      if (ids.length!==4 || ids.includes('post') || new Set(ids).size!==4 || ids.some(id=>!id)) throw Error('manual IDs');
      if (getEntryEmotionNote(day(),'post','good')!=='linked'||day().summaryEntries[0].emotions.length!==1) throw Error('link');
      if (ok.comments[0].text!=='old manual note'||!ok.isManual) throw Error('manual note');
      updateManualEmotionComment('good',ids[0],'edited');
      removeManualEmotionComment('good',ids[1]);
      if(day().emotions[0].comments.map(c=>c.text).join()!=='edited,third,fourth,linked')throw Error('wrong target');
      return 'Repeated legacy import, separate equal comments, duplicate IDs and links';
    }""")


def privacy(p, ctx):
    p.wait_for_function('_writeReady')
    result = ev(p, """async () => {
      setAiEnabled(true);
      const k = activeDay;
      await safeImportJournal({days:{[k]:{
        summaryEntries:[
          {id:'public',text:'Visible',emotions:[{id:'good',comment:'PERMITTED'}]},
          {id:'private',text:'HIDDEN',emotions:[{id:'good',note:'HIDDEN_LINK'}],includeInDigest:false},
          {id:'other',text:'Another',emotions:['bad']}
        ],
        emotions:[{id:'good',note:'UNCERTAIN',comments:[
          {entryId:'gone',text:'MISSING'}, {entryId:'other',text:'MISMATCH'},
          {text:'MANUAL',cid:'a'}
        ]}]
      }}});
      renderToday();
      const calls=[];
      callGemini=async prompt=>{calls.push(prompt);return '[1] QA';};
      document.querySelector('#ai-day-btn').click();
      await new Promise(resolve=>setTimeout(resolve,30));
      document.querySelector('#digest-btn').click();
      await new Promise(resolve=>setTimeout(resolve,30));
      if(calls.length!==2||calls.some(s=>!s.includes('PERMITTED')||!s.includes('MANUAL')||
          /MISSING|HIDDEN|UNCERTAIN|MISMATCH/.test(s)))throw Error('unexpected prompts');
      const cm=day().emotions[0].comments.find(c=>c.text==='MISSING');
      if(!cm.localOnly||!cm.cid||cm.sourceEntryId!=='gone')throw Error('lost original source');
      updateManualEmotionComment('good',cm.cid,'LOCAL_EDIT');
      const json=await buildPeriodExportObj(k,k);
      const {zipBlob}=await buildCombinedZip(json,'journal.json',[k]);
      const zip=await JSZip.loadAsync(zipBlob);
      const archive=JSON.parse(await zip.file('journal.json').async('string'));
      for(let i=0;i<2;i++)await safeImportJournal(archive,zip);
      return calls.length;
    }""")
    p.reload()
    p.wait_for_function('_writeReady')
    check(ev(p, """()=>{
      const notes=document.querySelector('#emotion-notes-area');
      let visible=notes.textContent;
      const next=notes.querySelector('[data-emotion-pages=notes] [data-step="1"]');
      if(next&&!next.disabled){next.click();visible+=notes.textContent;}
      const ai=JSON.stringify(buildDigestPrompt(day(),activeDay));
      return ['MISMATCH','LOCAL_EDIT','UNCERTAIN','HIDDEN_LINK'].every(t=>visible.includes(t)&&!ai.includes(t)) &&
        ai.includes('MANUAL') && ai.includes('PERMITTED');
    }"""))
    return f'{result} prompts checked, local-only notes editable across ZIP, repeat and reload'


def invalid(p, ctx):
    p.wait_for_function('_writeReady')
    return ev(p, """async png=>{
      addManualEmotionComment('ok','before');
      const state=JSON.stringify(S),raw=localStorage.getItem(SK),media=JSON.stringify(await _mediaKeys());
      const cases=[
        {emotions:[null]}, {emotions:[{id:'bad',comments:'invalid'}]},
        {emotions:[{id:'bad',comments:[{text:3}]}]},
        {emotions:[{id:'bad',comments:[{text:'x',entryId:{}}]}]},
        {emotions:[{id:'bad',isManual:'false'}]},
        {summaryEntries:[{text:'A',emotions:[{}]}]},
        {summaryEntries:[{text:'A',includeInDigest:'false'}]},
        {summaryEntries:[{text:'A',emotions:'bad'}]}
      ].map(d=>({days:{[activeDay]:{...d,photoIds:['pic']}},photoData:{pic:'data:image/png;base64,'+png}}));
      for(const field of [{level:'unknown'},{color:'blue'},{archived:1}]){
        cases.push({customEmotions:[{label:'X',...field}],days:{}});
      }
      for(const data of cases){
        let failed=false;
        try{await safeImportJournal(data)}catch{failed=true}
        if(!failed||state!==JSON.stringify(S)||raw!==localStorage.getItem(SK)||
           media!==JSON.stringify(await _mediaKeys())||localStorage.getItem(PENDING_IMPORT_KEY))throw Error('partial import');
      }
      return cases.length+' invalid journals rejected before writes';
    }""", base64.b64encode(PNG).decode())


def legacy_group(p, ctx):
    p.wait_for_function('_writeReady')
    check(ev(p, """async()=>{
      await safeImportJournal({customEmotions:['Стара'],days:{[activeDay]:{
        emotions:['c_Стара'],summaryEntries:[{id:'p',text:'visible'}]
      }}});
      renderToday();
      const model=readInsightDay(S,activeDay,activeDay).emotions;
      const id=S.customEmotions[0].id;
      const picker=document.querySelector('[data-emo-id="'+id+'"]');
      return model.unknownIds.includes(id) && !model.knownLevels.length &&
        !!document.querySelector('#egrid [data-id="'+id+'"]') &&
        picker.closest('.se-emo-group').querySelector('.se-emo-group-lbl').textContent==='Без групи';
    }"""))
    return 'Unclassified emotion stays visible and has no invented level'


def cached(p, ctx):
    p.wait_for_function('_writeReady')
    ev(p, """()=>{
      const data={days:{
        '2025-01-01':{emotions:[{id:'good',comments:[{entryId:'gone',text:'secret'}]}],digest:'old secret'},
        '2025-02-01':{summary:'safe',digest:'safe digest'}
      },aiRulesVersion:2,aiSourceRevision:'revision',
      rollups:{'2025-01':'unsafe','2025-02':'safe'},
      aiRollupDependencies:{'2025-01':['2025-01'],'2025-02':['2025-02']}};
      localStorage.setItem(SK,JSON.stringify(data));
    }""")
    p.reload()
    p.wait_for_function('_writeReady')
    check(ev(p, """()=>!!S.aiLegacyHistory && !S.days['2025-01-01'].digest &&
      S.aiLegacyHistory.days['2025-01-01']==='old secret' && !S.rollups['2025-01'] &&
      S.days['2025-02-01'].digest==='safe digest' && S.rollups['2025-02']==='safe' && markNow()"""))
    p.reload()
    p.wait_for_function('_writeReady')
    check(ev(p,"S.aiRulesVersion===4 && !S.days['2025-01-01'].digest && S.rollups['2025-02']==='safe'"))
    return 'Only affected old digests and dependent rollups moved to history'


def recovery(p, ctx):
    p.wait_for_function('_writeReady')
    original = ev(p, """()=>{
      const raw=JSON.stringify({days:{[activeDay]:{emotions:[{id:'bad',comments:'invalid'}]}}});
      localStorage.setItem(SK,raw);
      return raw;
    }""")
    p.reload()
    p.wait_for_function('_storageBlocked')
    check(ev(p, "_storageOriginal===localStorage.getItem(SK)&&!markNow()"))
    check(ev(p, 'localStorage.getItem(SK)') == original)
    return 'Damaged local journal remains available to recovery without writes'


with sync_playwright() as pw:
    if '--webkit' in sys.argv:
        class Profiles:
            def new_context(self, **args):
                return pw.webkit.launch_persistent_context('', executable_path=pw.webkit.executable_path, headless=False, **args)
            def close(self):
                pass
        browser = Profiles()
    else:
        browser = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
    for case in [migration, privacy, invalid, legacy_group, cached, recovery, import_rollback]:
        run(case.__name__, ['79.0'], case)
    browser.close()
server.shutdown()
raise SystemExit(any(r['status']!='PASS' or r['pageErrors'] for r in results))
