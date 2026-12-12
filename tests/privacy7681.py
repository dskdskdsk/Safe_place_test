"""Selective panorama invalidation, history roundtrip and atomic failure acceptance."""
from pathlib import Path
import json
src=Path(__file__).with_name('regression.py').read_text();exec(src[:src.index('with sync_playwright() as pw:')],globals())
def selective(p,c):
 p.wait_for_function('_writeReady')
 return ev(p,"""async()=>{
 callGemini=async()=> 'SAFE_PANORAMA';
 for(const month of ['2025-01','2025-02','2025-10'])for(let i=1;i<=15;i++)addSummaryEntry('PUBLIC',month+'-'+String(i).padStart(2,'0'));
 for(const k of Object.keys(S.days)){activeDay=k;renderToday();if(day().summaryEntries.length)document.querySelector('#digest-btn').click();}
 for(const mo of ['2025-01','2025-02','2025-10']){const r=await generateMonthPanorama(mo);if(!r.ok)throw Error('missing '+mo);}
 if(!S.aiRollupDependencies['2025-02'].includes('2025-01'))throw Error('missing inherited dependency');
 const october=S.rollups['2025-10'];
 addSummaryEntry('UNRELATED','2026-03-01');if(Object.keys(S.rollups).length!==3)throw Error('unrelated day invalidates panoramas');
 const jan=day('2025-01-15').summaryEntries[0];updateSummaryEntry(jan.id,'EDIT','2025-01-15');
 if(S.rollups['2025-01']||S.rollups['2025-02']||S.rollups['2025-10']!==october)throw Error('wrong selective invalidation');
 if(!S.aiLegacyHistory.rollups['2025-01']||!S.aiLegacyHistory.rollups['2025-02'])throw Error('history not retained');
 return 'January invalidates January and February context, October and unrelated digests remain';
 }""")
def history(p,c):
 p.wait_for_function('_writeReady')
 data=ev(p,"""async()=>{S.aiLegacyHistory={days:{'2025-01-01':'HISTORY_DAY <b>safe</b>'},rollups:{'2025-01':'HISTORY_MONTH'}};markNow();
 const {zipBlob}=await buildCombinedZip(await buildFullExportObj(),'journal.json');return Array.from(new Uint8Array(await zipBlob.arrayBuffer()));}""")
 target=browser.new_context();q=target.new_page();q.goto(URL);q.wait_for_function('_writeReady')
 try:
  q.locator('#import-file').set_input_files({'name':'history.zip','mimeType':'application/zip','buffer':bytes(data)})
  q.wait_for_function("!document.querySelector('#import-file').disabled&&S.aiLegacyHistory?.rollups['2025-01']==='HISTORY_MONTH'")
  q.reload();q.wait_for_function('_writeReady')
  for lang in ['uk','en']:
   ev(q,"lang=>{S.settings.lang=lang;applyI18n();openAiHistory()}",lang)
   check('Historical' in q.locator('#err-dlg-title').inner_text() if lang=='en' else 'Історичні' in q.locator('#err-dlg-title').inner_text())
   q.locator('#err-dlg summary').click();check('HISTORY_DAY' in q.locator('#err-dlg pre').inner_text());check(q.locator('#err-dlg pre b').count()==0);q.locator('#err-dlg .ob-next').click()
  check(ev(q,"()=>!Object.keys(S.rollups).length&&!Object.values(S.days).some(d=>d.digest)"))
  return 'Full ZIP → clean profile → reload → UK/EN escaped history viewer, no active AI sources'
 finally:target.close()
def failures(p,c):
 p.wait_for_function('_writeReady')
 return ev(p,"""async()=>{const e=addSummaryEntry('ORIGINAL');renderSummary();document.querySelector('#digest-btn').click();const digest=day().digest;
 const disk=localStorage.getItem(SK),before=JSON.stringify(S),set=Storage.prototype.setItem;
 Storage.prototype.setItem=function(k,v){if(k===SK)throw new DOMException('quota','QuotaExceededError');return set.call(this,k,v)};
 if(updateSummaryEntry(e.id,'CHANGED'))throw Error('false save success');syncAiSources();
 if(day().digest!==digest||localStorage.getItem(SK)!==disk)throw Error('edit rollback lost derivative');
 const snapshot=JSON.stringify(S);let failed=false;try{await safeImportJournal({days:{'2025-01-01':{summary:'NEW'}}})}catch(e){failed=true}
 Storage.prototype.setItem=set;
 if(!failed||JSON.stringify(S)!==snapshot||localStorage.getItem(SK)!==disk)throw Error('import rollback');
 syncAiSources();if(day().digest!==digest)throw Error('snapshot rollback');
 return 'Failed edit and failed import preserve journal, digest, dependencies and source snapshot';}""")
def purge(p,c):
 p.wait_for_function('_writeReady')
 return ev(p,"""async()=>{const e=addSummaryEntry('SECRET');renderSummary();document.querySelector('#digest-btn').click();S.aiLegacyHistory={days:{},rollups:{'2020-01':'SECRET_HISTORY'}};markNow();
 toggleSummaryEntryDigest(e.id);const full=await buildFullExportObj();if(JSON.stringify(full).includes('SECRET_HISTORY')||day().digest)throw Error('historical private text exported');
 if(full.days[TODAY].summaryEntries[0].includeInDigest!==false)throw Error('original lost');deleteSummaryEntry(e.id);
 if(JSON.stringify(await buildFullExportObj()).includes('SECRET'))throw Error('deleted remains');return 'Hidden original retained, unknown historical context purged before export, deleted text absent';}""")
def late_failure(p,c):
 p.wait_for_function('_writeReady')
 return ev(p,"""async()=>{let reject;callGemini=()=>new Promise((_,r)=>reject=r);addSummaryEntry('PUBLIC');document.querySelector('#ai-result-body').textContent='OLD_RESULT';document.querySelector('#ai-day-result').style.display='block';document.querySelector('#ai-day-btn').click();activeDay=addDaysKey(TODAY,-1);renderToday();reject(new AppError('ai_network','offline'));await new Promise(r=>setTimeout(r,40));if(document.querySelector('#ai-day-result').style.display!=='none')throw Error('old result restored on wrong date');return 'Network failure on old request does not restore old day content'}""")
def invalid_metadata(p,c):
 p.wait_for_function('_writeReady')
 return ev(p,"""async()=>{addSummaryEntry('KEEP');const before=localStorage.getItem(SK);for(const data of [{days:{},aiLegacyHistory:{days:[]}}, {days:{},aiRollupDependencies:{x:['invalid']}}]){let failed=false;try{await safeImportJournal(data)}catch(e){failed=true}if(!failed||localStorage.getItem(SK)!==before)throw Error('invalid metadata changed storage');}return 'Malformed historical and dependency metadata rejected without writes'}""")

with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox'])
 for name,fn in [('selective',selective),('history',history),('failures',failures),('purge',purge),('late_failure',late_failure),('invalid_metadata',invalid_metadata)]:run(name,['76.8.1'],fn)
 browser.close()
raise SystemExit(any(r['status']=='FAIL' or r.get('pageErrors') for r in results))
