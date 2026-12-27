"""Synthetic Stage G acceptance. No user diary or live AI."""
from pathlib import Path
src=Path(__file__).with_name('regression.py').read_text();exec(src[:src.index('with sync_playwright() as pw:')],globals())
def legacy(p,c):
 p.wait_for_function('_writeReady')
 return ev(p,"""async()=>{const key='2025-01-01';await safeImportJournal({days:{[key]:{summary:'OLD_TEXT'}}});const zip=new JSZip();zip.file('manifest.json',JSON.stringify({entries:[{dayKey:key,audioId:'a',entryId:'voice1'}]}));zip.file('a.webm','TEST');await restoreVoiceEntriesFromZip(zip);activeDay=key;renderToday();day().draftText='NEW_DRAFT';markNow();if(day().summary!=='OLD_TEXT'||day().summaryEntries.length!==2)throw Error('legacy text lost');await restoreVoiceEntriesFromZip(zip);if(day().summaryEntries.length!==2||(await _mediaKeys()).voices.length!==1)throw Error('duplicate voice');return 'Old text + voice survive two imports and normalization';}""")
def records(p,c):
 p.wait_for_function('_writeReady')
 return ev(p,"""async()=>{await safeImportJournal({days:{'2025-01-01':{summaryEntries:[{id:'one',text:'FINDME #work'}]}}});searchQuery='findme';renderNotesList();if(!hasRealContent('2025-01-01')||!document.querySelector('.nday-compact'))throw Error('missing imported record');const before=localStorage.getItem(SK);let rejected=false;try{await safeImportJournal({days:{'2025-01-02':{summaryEntries:[{id:'same',text:'A'},{id:'same',text:'B'}]}}})}catch(e){rejected=true}if(!rejected||localStorage.getItem(SK)!==before)throw Error('duplicate IDs accepted');return 'Entries-only day searchable, duplicate IDs rejected atomically';}""")
def emotion(p,c):
 p.wait_for_function('_writeReady')
 return ev(p,"""async()=>{await safeImportJournal({days:{'2025-01-01':{emotion:'good',emotionNote:'MANUAL_OLD',summaryEntries:[{id:'old',text:'TEXT',emotionId:'c_Old',emotionNote:'NOTE'}]}},customEmotions:[{label:'Old'}]});const id=S.customEmotions[0].id;if(!renameCustomEmotion(id,'New'))throw Error('rename');const d=day('2025-01-01');if(d.summaryEntries[0].emotions[0].id!==id||getEntryEmotionNote(d,'old',id)!=='NOTE')throw Error('legacy note not migrated');if(!d.emotions.some(e=>e.id==='good'&&e.isManual&&e.comments.some(c=>c.text==='MANUAL_OLD')))throw Error('manual emotion lost');return 'Old emotion link and note follow rename';}""")
def repeated(p,c):
 p.wait_for_function('_writeReady')
 return ev(p,"""async()=>{await _voicePut('v',new Blob(['AUDIO'],{type:'audio/mp4'}));addVoiceSummaryEntry('v',2);const out=await buildFullExportObj(),combined=await buildCombinedZip(out,'journal.json');const zip=await JSZip.loadAsync(combined.zipBlob);const json=JSON.parse(await zip.file('journal.json').async('string'));await safeImportJournal(json,zip);await safeImportJournal(json,zip);if((await _mediaKeys()).voices.length!==1||day().summaryEntries.length!==1)throw Error('duplicate media');const e=day().summaryEntries[0],blob=await _voiceGet(e.audioId);if(blob.type!=='audio/mp4'||await blob.text()!=='AUDIO'||!zip.file('voice/v.mp4'))throw Error('format lost');return 'Two full ZIP imports reuse audio, preserve MP4 type, bytes and extension';}""")
def replacement(p,c):
 p.wait_for_function('_writeReady')
 return ev(p,"""()=>{const e=addSummaryEntry('TEXT'),copy=JSON.parse(JSON.stringify(day()));toggleSummaryEntryDigest(e.id);addEntryEmotion(e.id,'good','NEW_COMMENT');const impact=summarizeImportReplacement(S.days,{[TODAY]:copy});if(impact.privacy!==1||impact.comments!==1)throw Error('privacy/comment changes missed');return impact;}""")
def cancel_export(p,c):
 p.wait_for_function('_writeReady')
 ev(p,"()=>{addSummaryEntry('TEXT');window.feedback=[];shareOrDownloadZip=async()=>false;_exportToast=msg=>feedback.push(msg);document.querySelector('#export-period-from').value=TODAY;document.querySelector('#export-period-to').value=TODAY;document.querySelector('#export-period-btn').click();}")
 p.wait_for_function("!document.querySelector('#export-period-btn').disabled");check(ev(p,'feedback.length===0'));return 'Cancelled period sharing gives no success toast'
def destructive_cases(p,c):
 p.wait_for_function('_writeReady')
 return ev(p,"""async()=>{const key='2025-03-01';const zip=new JSZip();zip.file('manifest.json',JSON.stringify({entries:[{dayKey:key,audioId:'a'}]}));zip.file('a.webm','FIRST');await restoreVoiceEntriesFromZip(zip);await restoreVoiceEntriesFromZip(zip);if((await _mediaKeys()).voices.length!==1)throw Error('missing entryId duplicates');const before=localStorage.getItem(SK),keys=JSON.stringify(await _mediaKeys());zip.file('a.webm','OTHER');let failed=false;try{await restoreVoiceEntriesFromZip(zip)}catch(e){failed=true}if(!failed||localStorage.getItem(SK)!==before||JSON.stringify(await _mediaKeys())!==keys)throw Error('conflicting voice overwritten');
 activeDay=key;renderToday();const voice=day().summaryEntries[0];addSummaryEntry('DELETE_ME');const text=day().summaryEntries.find(e=>e.type!=='voice');deleteSummaryEntry(text.id);markNow();if(day().summary||day().summaryEntries.length!==1)throw Error('deleted text resurrected');
 const entry=addSummaryEntry('PRIVATE');const copy=JSON.parse(JSON.stringify(day()));toggleSummaryEntryDigest(entry.id);await safeImportJournal({days:{[key]:copy}});if(day().summaryEntries.find(e=>e.id===entry.id).includeInDigest!==false)throw Error('AI exclusion lost');
 return 'ID-less manifest idempotent, conflicting audio rejected, deletion beside voice stays deleted, local AI exclusion preserved';}""")
def clean_media(p,c):
 p.wait_for_function('_writeReady')
 data=ev(p,"""async()=>{await _voicePut('mp4',new Blob(['MP4_TEST'],{type:'audio/mp4'}));addVoiceSummaryEntry('mp4',3);await _photoPut('photo','data:image/png;base64,aGVsbG8=');day().photoIds=['photo'];markNow();const out=await buildFullExportObj();return Array.from(new Uint8Array(await (await buildCombinedZip(out,'journal.json')).zipBlob.arrayBuffer()));}""")
 target=browser.new_context();q=target.new_page();q.goto(URL);q.wait_for_function('_writeReady')
 try:
  q.locator('#import-file').set_input_files({'name':'test.zip','mimeType':'application/zip','buffer':bytes(data)})
  q.wait_for_function("!document.querySelector('#import-file').disabled&&countDayVoiceEntries(day())===1")
  result=ev(q,"""async()=>{const out=await buildFullExportObj(),combined=await buildCombinedZip(out,'journal.json'),zip=await JSZip.loadAsync(combined.zipBlob),json=JSON.parse(await zip.file('journal.json').async('string'));await safeImportJournal(json,zip);await safeImportJournal(json,zip);const keys=await _mediaKeys(),entry=day().summaryEntries[0],blob=await _voiceGet(entry.audioId);return {voices:keys.voices.length,photos:keys.photos.length,mime:blob.type,text:await blob.text()};}""")
  check(result=={'voices':1,'photos':1,'mime':'audio/mp4','text':'MP4_TEST'},result)
  return result
 finally:target.close()

with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox'])
 for name,fn in [('legacy',legacy),('records',records),('emotion',emotion),('repeated',repeated),('replacement',replacement),('cancel_export',cancel_export),('destructive_cases',destructive_cases),('clean_media',clean_media)]:run(name,['G'],fn)
 browser.close()
raise SystemExit(any(r['status']=='FAIL' or r.get('pageErrors') for r in results))
