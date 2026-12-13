"""Transactional removal and many-to-one audio references in both ZIP formats."""
from pathlib import Path
src=Path(__file__).with_name('regression.py').read_text()
exec(src[:src.index('with sync_playwright() as pw:')],globals())

def deletion(p,c):
 p.set_default_timeout(20000)
 p.wait_for_function('_writeReady')
 state=ev(p,"""()=>{
   const e=addSummaryEntry('KEEP');
   addEntryEmotion(e.id,'good','KEEP_NOTE');
   renderToday();
   const key=JSON.stringify([TODAY,'edit',e.id]);
   summaryDrafts.set(key,{text:'UNSAVED'});
   const previous=localStorage.getItem(SK),set=Storage.prototype.setItem;
   Storage.prototype.setItem=function(k,v){
     if(k===SK)throw new DOMException('full','QuotaExceededError');
     return set.call(this,k,v);
   };
   const del=document.querySelector('[data-se-del]');
   try{del.click();del.click()}finally{Storage.prototype.setItem=set}
   return [localStorage.getItem(SK)===previous,day().summary,getEntryEmotionNote(day(),e.id,'good'),
     summaryDrafts.get(key)?.text,del.dataset.confirmArm,aiPrivacyPurge,dirty];
 }""")
 check(state==[True,'KEEP','KEEP_NOTE','UNSAVED','0',False,False],state)
 p.locator('#err-dlg .ob-next').click()
 p.locator('#err-dlg').wait_for(state='hidden')
 p.wait_for_timeout(350)
 p.locator('#day-summary').fill('NEW DRAFT')
 state=ev(p,"[day().draftText,JSON.parse(localStorage.getItem(SK)).days[TODAY].draftText]")
 check(state==['NEW DRAFT','NEW DRAFT'],state)
 p.reload();p.wait_for_function('_writeReady')
 state=ev(p,"""()=>{const d=day(),id=d.summaryEntries[0].id;
   return [d.summary,d.draftText,getEntryEmotionNote(d,id,'good'),deleteSummaryEntry(id),day().summary]}""")
 check(state==['KEEP','NEW DRAFT','KEEP_NOTE',True,''],state)
 return 'Failed UI delete rolls back, later autosave and reload keep post and note, explicit retry succeeds'

def archive(p,c,full=False):
 p.set_default_timeout(20000)
 p.wait_for_function('_writeReady')
 data=ev(p,"""async ([bytes,full])=>{
   setVoiceEnabled(true);setAiEnabled(true);
   await _voicePut('v',new Blob([new Uint8Array(bytes)],{type:'audio/wav'}));
   const a=addVoiceSummaryEntry('v',1),b=addVoiceSummaryEntry('v',1);
   addEntryEmotion(b.id,'good','PRIVATE_NOTE');toggleSummaryEntryDigest(b.id);
   let file;
   if(full)file=(await buildCombinedZip(await buildFullExportObj(),'journal.json')).zipBlob;
   else{
     navigator.canShare=()=>true;navigator.share=async x=>file=x.files[0];
     await runVoiceZipExport();
   }
   await _voiceDel('v');S.days={};markNow();
   return [a.id,b.id,Array.from(new Uint8Array(await file.arrayBuffer()))];
 }""",[WAV,full])
 p.reload();p.wait_for_function('_writeReady')
 for i in range(2):
  r=ev(p,"""async ([bytes,full])=>{
    const zip=await JSZip.loadAsync(new Uint8Array(bytes));
    const result=full?await safeImportJournal(JSON.parse(await zip.file('journal.json').async('string')),zip)
                     :await restoreVoiceEntriesFromZip(zip);
    const entries=day().summaryEntries;
    return {result,actual:entries.map(x=>[x.id,x.includeInDigest]),
      ids:new Set(entries.map(x=>x.audioId)).size,files:(await _mediaKeys()).voices.length,
      note:getEntryEmotionNote(day(),entries[1].id,'good'),
      leak:JSON.stringify(readAiEmotions(day())).includes('PRIVATE_NOTE'),
      bytes:Array.from(new Uint8Array(await (await _voiceGet(entries[0].audioId)).arrayBuffer()))};
  }""",[data[2],full])
  check(r['actual']==[[data[0],True],[data[1],False]] and r['files']==r['ids']==1 and r['bytes']==WAV)
  check(not r['leak'])
  if full:check(r['note']=='PRIVATE_NOTE')
  else:
   res=r['result']
   check([res['restoredEntries'],res['restoredFiles'],res['failedFiles']]==([2,1,0] if not i else [0,0,0]),res)
 check(ev(p,"""async()=>{const [a,b]=day().summaryEntries;
   return deleteSummaryEntry(a.id)&&!!await _voiceGet(b.audioId)&&day().summaryEntries[0].id===b.id}"""))
 return 'Two distinct messages, one original WAV, private flag retained on repeat, shared audio survives first deletion'

with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 for name,fn in [('delete_quota',deletion),('voice_zip_shared',archive),('full_zip_shared',lambda p,c:archive(p,c,True))]:
  run(name,['76.12.3.1'],fn)
 browser.close()
server.shutdown()
raise SystemExit(any(r['status']=='FAIL' or r.get('pageErrors') for r in results))
