"""Stable custom emotion identities, historical data and archive compatibility."""
from pathlib import Path
import sys

source = Path(__file__).with_name('regression.py').read_text()
exec(source[:source.index('with sync_playwright() as pw:')], globals())


def upgrade_and_rename(p, ctx):
    p.wait_for_function('_writeReady')
    ev(p, """()=>{
      const label='Азарт 🌿', id='c_'+label, past=addDaysKey(TODAY,-1);
      localStorage.setItem(SK,JSON.stringify({customEmotions:[{label,level:'pos',color:'#336677'}],
        days:{
          [TODAY]:{emotions:[{id,isManual:true,comments:[{cid:'manual',text:'Manual',time:'09:11'}]}],
            summaryEntries:[{id:'a',text:'A',includeInDigest:false,emotions:[{id,note:'Private'}]}]},
          [past]:{emotion:id,emotionNote:'Earlier',summaryEntries:[{id:'b',text:'B',emotionId:id,emotionNote:'Linked earlier'}]}
        }
      }));
    }""")
    p.reload()
    p.wait_for_function('_writeReady')
    emotion_id = ev(p, """()=>{
      const id=S.customEmotions[0].id;
      const disk=JSON.parse(localStorage.getItem(SK));
      const past=addDaysKey(TODAY,-1);
      if(!stableEmotionId(id)||disk.customEmotions[0].id!==id||disk.days[past].emotions[0].id!==id)throw Error('Migration persistence');
      if(document.querySelector('.emo-collapsed'))document.querySelector('#emo-card .emo-ch').click();
      for(const date of [TODAY,past]){
        const [entry]=S.days[date].summaryEntries;
        for(const [kind,source] of [['manual-comment',''],['post-comment',entry.id],['emotion-edit',entry.id]]){
          summaryDrafts.set(summaryDraftKey(date,kind,source,id),{text:date+kind,start:1,end:4,direction:'backward',scroll:3});
        }
      }
      document.querySelector('.emotion-new-comment-ta').value=TODAY+'manual-comment';
      renderToday();
      window.beforeRename=JSON.stringify(S.days);
      window.pastDraft=JSON.stringify([...summaryDrafts.entries()].filter(([key])=>JSON.parse(key)[0]===past));
      return id;
    }""")
    chip = p.locator(f'#egrid [data-id="{emotion_id}"]')
    chip.dblclick()
    p.locator('dialog.edit-text-dialog input').fill('Драйв')
    p.locator('dialog.edit-text-dialog .save').click()
    details = ev(p, """id=>{
      const past=addDaysKey(TODAY,-1);
      const disk=JSON.parse(localStorage.getItem(SK));
      return {
        definition:disk.customEmotions[0].id===id && emotionLabel(id)==='Драйв' && emotionColor(id)==='#336677',
        unchangedDays:JSON.stringify(S.days)===beforeRename,
        pastDraft:JSON.stringify([...summaryDrafts.entries()].filter(([key])=>JSON.parse(key)[0]===past))===pastDraft,
        visibleDraft:document.querySelector('.emotion-new-comment-ta').value===TODAY+'manual-comment',
        privacy:getEntryEmotionNote(day(),'a',id)==='Private' && !JSON.stringify(readAiEmotions(day())).includes('Private'),
        analytics:readInsightDay(S,past,TODAY).emotions.knownLevels.some(level=>level.id===id&&level.level==='pos')
      };
    }""", emotion_id)
    check(all(details.values()), details)
    p.reload()
    p.wait_for_function('_writeReady')
    check(ev(p, "id=>S.customEmotions[0].id===id&&emotionLabel(id)==='Драйв'", emotion_id))
    return 'Migrates on startup, renames in the UI, preserves two dates and three draft kinds, survives reload'


def archive_orders(p, ctx):
    p.wait_for_function('_writeReady')
    return ev(p, """async()=>{
      const oldDay=addDaysKey(TODAY,-2), otherDay=addDaysKey(TODAY,-1);
      const legacy={days:{[oldDay]:{emotions:[{id:'c_Азарт',note:'Legacy'}]},
        [otherDay]:{emotions:[{id:'c_Outside'}]}},
        customEmotions:[{label:'Азарт',level:'pos'}, {label:'Outside',level:'neg'}]};
      const original=JSON.stringify(legacy);
      await safeImportJournal(legacy);
      const id=S.days[oldDay].emotions[0].id;
      const legacyPeriod={days:{[oldDay]:legacy.days[oldDay]},customEmotions:[legacy.customEmotions[0]]};
      const period=await buildPeriodExportObj(oldDay,oldDay);
      if(period.customEmotions.length!==1||period.customEmotions[0].id!==id)throw Error('Period definition scope');
      const {zipBlob}=await buildCombinedZip(period,'journal.json',[oldDay]);
      const zip=await JSZip.loadAsync(zipBlob);
      const archived=JSON.parse(await zip.file('journal.json').async('string'));
      if(!renameCustomEmotion(id,'Драйв')||!setCustomEmotionArchived(id,true))throw Error('Rename or archive');
      const full=await buildFullExportObj();
      for(const item of [legacyPeriod,archived,legacyPeriod]){
        await safeImportJournal(item);
        if(emotionLabel(id)!=='Драйв'||!isArchivedEmotion(id)||S.customEmotions.length!==2)throw Error('Older export replaced current definition');
      }
      for(const newerFirst of [false,true]){
        S=validateJournal({days:{}});markNow();
        for(const item of newerFirst?[full,legacyPeriod,archived]:[legacyPeriod,archived,full]){
          await safeImportJournal(item);
        }
        if(S.customEmotions.length!==2||emotionLabel(id)!=='Драйв'||!isArchivedEmotion(id)||S.days[oldDay].emotions[0].id!==id||
           S.days[oldDay].emotions[0].comments.length!==1)throw Error('Reverse archive order');
      }
      if(JSON.stringify(legacy)!==original)throw Error('Input was modified');
      const oldDifferentName={days:{[oldDay]:{emotions:['c_Ще старіша']}},customEmotions:['Ще старіша']};
      await safeImportJournal(oldDifferentName);
      if(S.customEmotions.length!==3||S.days[oldDay].emotions[0].id===id)throw Error('Guessed legacy rename');
      return 'Legacy and period ZIP sources resolve to their identity, higher rename revision wins, missing provenance stays separate';
    }""")


def collision_and_unknown(p, ctx):
    p.wait_for_function('_writeReady')
    return ev(p, """async()=>{
      const date=activeDay, past=addDaysKey(date,-1), older=addDaysKey(date,-2);
      const fixture=(date,level,color,label='Спокій')=>({days:{[date]:{
        emotions:[{id:'c_'+label,comments:[{text:level}]}],
        summaryEntries:[{id:'post',text:'Post',emotions:['c_'+label]}]
      }},customEmotions:[{label,level,color}]});
      await safeImportJournal(fixture(date,'pos','#336655'));
      const first=S.days[date].emotions[0].id;
      const incoming=fixture(past,'neg','#990033');
      const result=await safeImportJournal(incoming);
      const second=S.days[past].emotions[0].id;
      await safeImportJournal(incoming);
      if(first===second||S.customEmotions.length!==2||result.separateEmotions!==1||emotionLabel(first)===emotionLabel(second)||
         emotionColor(first)!=='#336655'||emotionColor(second)!=='#990033'||S.days[past].summaryEntries[0].emotions[0].id!==second||
         readInsightDay(S,past,date).emotions.knownLevels[0].level!=='neg')throw Error('Same name collision');
      const orphan={days:{[older]:{emotions:[{id:'c_Тиша',note:'Historical'}]}}};
      await safeImportJournal(orphan);
      const missing=S.days[older].emotions[0].id;
      if(renameCustomEmotion(first,'  ТИША  ')||!findCustomEmotion(missing).unresolved||
         !readInsightDay(S,older,date).emotions.unknownIds.includes(missing)||
         !renderMemoryDay(readMemoryDay(S,older)).includes('Historical'))throw Error('Orphan collision');
      await safeImportJournal(fixture(date,'pos','#334466','Тиша'));
      if(S.days[older].emotions[0].id!==missing||readInsightDay(S,older,date).emotions.knownLevels.length)throw Error('Orphan assumed to be a real definition');
      renderToday();
      const search=document.querySelector('#notes-search-input');
      search.value='Тиша';search.dispatchEvent(new Event('input'));
      if(!document.querySelector('.nday-compact[data-k="'+older+'"]'))throw Error('Historical name unavailable in search');
      return 'Separates colors and levels, preserves orphan comments in search and memory, blocks an ambiguous rename';
    }""")


def stable_id_conflict(p, ctx):
    p.wait_for_function('_writeReady')
    return ev(p, """async()=>{
      const id='ce_'+crypto.randomUUID(), earlier=addDaysKey(TODAY,-1);
      const fixture=(date,level)=>({customEmotions:[{id,label:'Test',level,color:level==='pos'?'#22aa00':'#aa0022'}],
        days:{[date]:{emotions:[id],summaryEntries:[{id:'entry',text:date,emotions:[{id,note:level}]}]}}});
      const positive=fixture(TODAY,'pos'),negative=fixture(earlier,'neg');
      await safeImportJournal(positive);await safeImportJournal(negative);await safeImportJournal(negative);
      const branchId=S.days[earlier].emotions[0].id;
      if(branchId===id||S.customEmotions.length!==2||findCustomEmotion(branchId).originId!==id||
         getEntryEmotionNote(S.days[earlier],'entry',branchId)!=='neg')throw Error('Split identity');
      const combined=await buildFullExportObj();
      S=validateJournal({days:{}});markNow();
      await safeImportJournal(negative);await safeImportJournal(combined);await safeImportJournal(combined);
      if(S.customEmotions.length!==2||S.days[earlier].emotions[0].id!==id||
         emotionColor(S.days[TODAY].emotions[0].id)!=='#22aa00'||
         getEntryEmotionNote(S.days[earlier],'entry',id)!=='neg')throw Error('Cross-import cloned the split');
      return 'Conflicting profile with the same stable ID round-trips across both origins without duplicating definitions';
    }""")


def names_and_totals(p, ctx):
    p.wait_for_function('_writeReady')
    return ev(p, r"""()=>{
      const q=selector=>document.querySelector(selector);
      const input=q('#custom-emotion-input');
      const create=label=>{openEmotionSheet();input.value=label;q('#custom-emotion-save').click();};
      create('Café  noir');
      const id=S.customEmotions[0].id;
      create('  CAFE\u0301 noir ');
      if(S.customEmotions.length!==1||!q('#emotion-sheet.open')||input.value.trim()==='')throw Error('Duplicate creation');
      closeEmotionSheet();setCustomEmotionArchived(id,true);
      create('café noir');
      if(S.customEmotions.length!==1||!q('#emotion-sheet.open'))throw Error('Archived duplicate');
      closeEmotionSheet();setCustomEmotionArchived(id,false);
      create(emotionLabel('good'));
      const own=S.customEmotions[1].id;
      addManualEmotionComment(own,'Custom');
      addManualEmotionComment('good','Built-in');
      const top=buildPeriodStats(TODAY,TODAY,'short').topEmotions;
      if(top.split(', ').length!==2||top.match(/\(1\)/g)?.length!==2||!top.includes(emotionLabel(own))||
         readInsightDay(S,TODAY,TODAY).emotions.uniqueIds.length!==2)throw Error('Name-based counting');
      const original=Storage.prototype.setItem;
      try{
        Storage.prototype.setItem=function(k,v){if(k===SK)throw new DOMException('QA','QuotaExceededError');return original.call(this,k,v);};
        if(renameCustomEmotion(own,'Failed update')||emotionLabel(own).includes('Failed update'))throw Error('Rename rollback');
      }finally{Storage.prototype.setItem=original;}
      return 'Normalizes Unicode, case and spaces, protects archived names, counts each emotion ID and rolls back a failed rename';
    }""")


def malformed_backup(p, ctx):
    p.wait_for_function('_writeReady')
    return ev(p, """async()=>{
      const id='ce_'+crypto.randomUUID();
      const original=localStorage.getItem(SK);
      const before=JSON.stringify(S);
      const definitions=[
        [{id:'good',label:'Bad format'}],
        [{label:'Same',level:'pos'},{label:'Same',level:'neg'}],
        [{id,label:'Same',level:'pos'},{id,label:'Same',level:'neg'}],
        [{id,label:'Revision',labelRevision:-1}],
        [{id,label:'Origin',originId:'ce_'+crypto.randomUUID()}]
      ];
      for(const customEmotions of definitions){
        let rejected=false;
        try{await safeImportJournal({days:{},customEmotions});}catch{rejected=true;}
        if(!rejected||localStorage.getItem(SK)!==original||JSON.stringify(S)!==before)throw Error('Malformed archive changed journal');
      }
      return 'Rejects ambiguous definitions, built-in IDs, invalid revisions and invalid identity origins without writes';
    }""")


with sync_playwright() as pw:
    if '--webkit' in sys.argv:
        class WebKitProfiles:
            def new_context(self, **args):
                return pw.webkit.launch_persistent_context(
                    '', executable_path=pw.webkit.executable_path, headless=False, **args
                )

            def close(self):
                pass

        browser = WebKitProfiles()
    else:
        browser = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
    for case in [upgrade_and_rename, archive_orders, collision_and_unknown, stable_id_conflict, names_and_totals, malformed_backup]:
        run(case.__name__, ['79.2'], case)
    browser.close()
server.shutdown()
raise SystemExit(any(r['status']!='PASS' or r['pageErrors'] for r in results))
