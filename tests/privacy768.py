"""Synthetic acceptance for 76.8 AI source invalidation."""
from pathlib import Path
import json
src=Path(__file__).with_name('regression.py').read_text();exec(src[:src.index('with sync_playwright() as pw:')],globals())

def privacy(p,c):
 p.wait_for_function('_writeReady')
 r=ev(p,"""async()=>{
 callGemini=async()=> 'FAKE';
 const e=addSummaryEntry('SECRET_MARKER');renderSummary();document.querySelector('#digest-btn').click();
 if(!day().digest?.includes('SECRET_MARKER'))throw Error('seed digest');
 const revision=S.aiSourceRevision;
 toggleSummaryEntryDigest(e.id);
 if(day().digest||Object.keys(S.rollups).length)throw Error('hidden source reused');
 const exported=await buildFullExportObj();if(JSON.stringify(exported).includes('Msg:'))throw Error('derived export');
 toggleSummaryEntryDigest(e.id);renderSummary();document.querySelector('#digest-btn').click();
 let finish;callGemini=()=>new Promise(r=>finish=r);
 updateSummaryEntry(e.id,'LONG '.repeat(50));renderSummary();document.querySelector('#digest-btn').click();
 deleteSummaryEntry(e.id);finish('DELAYED_SECRET');await new Promise(r=>setTimeout(r,40));
 if(day().digest)throw Error('late write');
 const archive=await buildFullExportObj();if(JSON.stringify(archive).includes('SECRET'))throw Error('deleted in backup');
 return {revisionChanged:revision!==S.aiSourceRevision,lateIgnored:!day().digest};
 }""")
 check(r['revisionChanged'] and r['lateIgnored'],r);return r
def emotions(p,c):
 p.wait_for_function('_writeReady')
 return ev(p,"""()=>{const e=addSummaryEntry('PRIVATE');S.customEmotions=[{label:'PRIVATE_LABEL'}];addEntryEmotion(e.id,'c_PRIVATE_LABEL','NOTE');toggleSummaryEntryDigest(e.id);
 if(readAiEmotions(day()).length)throw Error('private emotion');addManualEmotionComment('c_PRIVATE_LABEL','MANUAL');if(readAiEmotions(day())[0].comments.join()!=='MANUAL')throw Error('manual lost');return 'Private-only emotion removed, manual retained'}""")
def old(p,c):
 p.wait_for_function('_writeReady')
 ev(p,"()=>{day().digest='UNVERIFIED';S.rollups={'2026-01':'OLD'};delete S.aiRulesVersion;markNow()}")
 p.reload();p.wait_for_function('_writeReady')
 check(ev(p,"()=>!day().digest&&!Object.keys(S.rollups).length&&S.aiLegacyHistory.days[TODAY]==='UNVERIFIED'"))
 check(ev(p,"async()=>(await buildFullExportObj()).aiLegacyHistory.days[TODAY]==='UNVERIFIED'"));return 'Legacy text retained as historical backup data, absent from active derivatives'
def consent_change(p,c):
 p.wait_for_function('_writeReady');ev(p,"localStorage.setItem(GEMINI_KEY_SK,'mock');window.calls=0;fetch=async()=>{calls++;return {ok:true,json:async()=>({candidates:[{content:{parts:[{text:'OK'}]}}]})}};window.outcome='';void callGemini('SOURCE').catch(e=>outcome=e.code)")
 p.wait_for_selector('#err-dlg');ev(p,"addSummaryEntry('Changed while consent pending')");p.locator('#err-dlg .ob-next').click();p.wait_for_function("outcome==='aborted'");check(ev(p,'calls===0'));return 'No request after source changed during consent'
def chain(p,c):
 p.wait_for_function('_writeReady')
 return ev(p,"""async()=>{
 callGemini=async prompt=> 'SYNTHETIC '+(prompt.includes('PRIVATE_CHAIN')?'PRIVATE_CHAIN':'SAFE');
 const date='2025-01-15';
 for(let i=1;i<=15;i++){const k='2025-01-'+String(i).padStart(2,'0');addSummaryEntry(i===15?'PRIVATE_CHAIN':'PUBLIC',k);}
 activeDay=date;renderToday();
 for(let i=1;i<=15;i++){activeDay='2025-01-'+String(i).padStart(2,'0');renderToday();document.querySelector('#digest-btn').click();}
 activeDay=date;
 const made=await generateMonthPanorama('2025-01');if(!made.ok)throw Error('month not generated');
 for(let i=2;i<=8;i++)S.rollups['2025-'+String(i).padStart(2,'0')]='SAFE';
 if(!(await generateYearPanorama(2025)).ok)throw Error('year not generated');
 const archive=await buildFullExportObj();if(!archive.rollups.Y2025)throw Error('fresh panorama missing');
 const entry=day(date).summaryEntries[0];toggleSummaryEntryDigest(entry.id,date);
 if(Object.keys(S.rollups).length||day(date).digest||!day('2025-01-01').digest)throw Error('dependent derivatives remain');
 const assembly=await buildPeriodBlocks('2025-01-01','2025-12-31');if(!assembly.blocked)throw Error('stale blocks used');
 return 'Real month and year generated, full export retains current panorama, hiding invalidates all dependent data';
 }""")
def switch_day(p,c):
 p.wait_for_function('_writeReady')
 return ev(p,"""async()=>{let finish;callGemini=()=>new Promise(r=>finish=r);addSummaryEntry('PUBLIC');document.querySelector('#ai-day-btn').click();activeDay=addDaysKey(TODAY,-1);renderToday();finish('WRONG_DATE');await new Promise(r=>setTimeout(r,40));if(document.querySelector('#ai-day-result').style.display!=='none')throw Error('wrong date visible');return 'Late day response ignored'}""")

with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox'])
 for name,fn in [('privacy',privacy),('emotions',emotions),('legacy',old),('consent_change',consent_change),('chain',chain),('switch_day',switch_day)]:run(name,['76.8'],fn)
 browser.close()
raise SystemExit(any(r['status']=='FAIL' or r.get('pageErrors') for r in results))
