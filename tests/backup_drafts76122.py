"""Backup cancellation, session draft isolation and emotion rename acceptance."""
from pathlib import Path
src=Path(__file__).with_name('regression.py').read_text()
exec(src[:src.index('with sync_playwright() as pw:')],globals())

def cancel(p,c):
 p.wait_for_function('_writeReady')
 ev(p,"""async bytes=>{
 await _voicePut('a',new Blob([new Uint8Array(bytes)],{type:'audio/wav'}));addVoiceSummaryEntry('a',1);
 window.feedback=[];showToast=m=>feedback.push(m);navigator.canShare=()=>true;
 navigator.share=async()=>{throw new DOMException('Cancel','AbortError')};
 document.querySelector('#export-period-from').value=TODAY;document.querySelector('#export-period-to').value=TODAY;
 }""",WAV)
 for _ in range(2):
  for selector in ['#export-btn','#export-period-btn','#export-voice-btn']:
   ev(p,"s=>{feedback=[];document.querySelector(s).click()}",selector)
   p.wait_for_function("s=>!document.querySelector(s).disabled",arg=selector)
   check(ev(p,'feedback.length===0'),selector)
 ev(p,"()=>{navigator.share=async()=>{}}")
 for selector in ['#export-btn','#export-period-btn','#export-voice-btn']:
  ev(p,"s=>{feedback=[];document.querySelector(s).click()}",selector)
  p.wait_for_function("s=>!document.querySelector(s).disabled",arg=selector)
  check(ev(p,'feedback.length===1'),selector)

 return 'All three share cancellations silent; voice retry succeeds'

def voice_drafts(p,c):
 p.wait_for_function('_writeReady')
 ev(p,"""()=>{window.a=addSummaryEntry('Original');window.b=addSummaryEntry('Other');addEntryEmotion(b.id,'good','Saved');renderToday()}""")
 p.locator('[data-se-edit]').first.evaluate('e=>e.click()')
 p.locator('[data-se-ta]').fill('Pending post')
 p.locator('[data-se-ta]').evaluate('e=>e.setSelectionRange(2,6,"backward")')
 ev(p,"()=>{pendingEmoSelectEntryId=b.id;pendingEmoSelectEmotionId='good';pendingCommentByDay.set(activeDay,{entry:b.id,emotion:'good'});renderSummaryEntries()}")
 p.locator('[data-se-emo-comment]').fill('Pending comment')
 ev(p,"""async()=>{
 const zip=new JSZip();zip.file('manifest.json',JSON.stringify({entries:[{dayKey:activeDay,audioId:'v',entryId:'voice'}]}));zip.file('v.webm','AUDIO');
 await restoreVoiceEntriesFromZip(zip);renderToday();await restoreVoiceEntriesFromZip(zip);renderToday();
 }""")
 check(p.locator('[data-se-ta]').input_value()=='Pending post')
 check(p.locator('[data-se-ta]').evaluate('e=>[e.selectionStart,e.selectionEnd]')==[2,6])
 check(p.locator('[data-se-emo-comment]').input_value()=='Pending comment')
 check(ev(p,"async()=>day().summaryEntries.length===3&&(await _mediaKeys()).voices.length===1"))
 return 'Repeated voice-only import preserves post/comment drafts, selection and media counts'

def impact(p,c):
 p.wait_for_function('_writeReady')
 ev(p,"()=>{window.a=addSummaryEntry('Original');addEntryEmotion(a.id,'good','Saved note');renderToday()}")
 p.locator('[data-se-edit]').evaluate('e=>e.click()')
 p.locator('[data-se-ta]').fill('')
 data=ev(p,"""()=>{
 const date=activeDay,other=addDaysKey(date,-1);
 summaryDrafts.set(summaryDraftKey(other,'manual-comment','','good'),{text:'Outside'});
 summaryDrafts.set(summaryDraftKey(date,'post',a.id),{text:'Stale duplicate'});
 summaryDrafts.set(summaryDraftKey(date,'manual-comment','','good'),{text:''});
 summaryDrafts.set(summaryDraftKey(date,'emotion-edit',a.id,'good'),{text:'Saved note'});
 return summarizeImportReplacement(S.days,{[date]:JSON.parse(JSON.stringify(day()))});
 }""")
 check(data.get('sessionEdits')==1,data)
 return 'Live empty edit counted once, unchanged/empty and unrelated drafts excluded'

def full_import(p,c):
 p.wait_for_function('_writeReady')
 ev(p,"()=>{window.a=addSummaryEntry('Original');renderToday()}")
 p.locator('[data-se-edit]').evaluate('e=>e.click()');p.locator('[data-se-ta]').fill('Unsent secret')
 ev(p,"""()=>{window.incoming={days:{[activeDay]:JSON.parse(JSON.stringify(day()))}};window.outcome='pending';safeImportJournal(incoming,null,false,true).then(()=>outcome='ok',()=>outcome='cancel')}""")
 p.wait_for_selector('#err-dlg')
 check('Після заміни буде втрачено незбережених правок — 1.' in p.locator('#err-dlg-text').inner_text() and 'Unsent secret' not in p.locator('#err-dlg-text').inner_text())
 p.locator('#err-dlg .ob-skip').click(timeout=24000);p.wait_for_function("outcome==='cancel'")
 check(p.locator('[data-se-ta]').input_value()=='Unsent secret')
 ev(p,"""async()=>{const out=await buildFullExportObj();if(JSON.stringify(out).includes('Unsent secret')||buildDigestPrompt(day(),activeDay).prompt?.includes('Unsent secret'))throw Error('draft leaked');await safeImportJournal(incoming);renderToday()}""")
 check(p.locator('[data-se-ta]').count()==0)
 return 'Replacement warns without draft text, cancel retains, successful full import clears'

def rename(p,c):
 p.wait_for_function('_writeReady')
 ev(p,"""()=>{S.customEmotions=[{label:'Old',level:'pos'}];window.a=addSummaryEntry('Original');addEntryEmotion(a.id,'c_Old','Saved');pendingEmoSelectEntryId=a.id;pendingEmoSelectEmotionId='c_Old';pendingCommentByDay.set(activeDay,{entry:a.id,emotion:'c_Old'});renderToday()}""")
 p.locator('[data-se-emo-comment]').fill('Unsent comment')
 ev(p,"""()=>{const other=addDaysKey(activeDay,-1);addSummaryEntry('Past',other);addManualEmotionComment('c_Old','Manual',other);
 summaryDrafts.set(summaryDraftKey(other,'manual-comment','','c_Old'),{text:'Past draft'});
 if(!renameCustomEmotion('Old','New'))throw Error('rename failed')}""")
 check(p.locator('[data-se-emo-comment]').input_value()=='Unsent comment')
 check(ev(p,"()=>[...summaryDrafts.keys()].every(k=>JSON.parse(k)[3]!=='c_Old')&&[...summaryDrafts].some(([k,v])=>JSON.parse(k)[3]==='c_New'&&v.text==='Past draft')"))
 p.locator('[data-se-emo-save]').click()
 check(ev(p,"getEntryEmotionNote(day(),a.id,'c_New')==='Unsent comment'"))
 return 'Rename carries visible/past drafts and submits under new emotion'

def rename_failure(p,c):
 p.wait_for_function('_writeReady')
 ev(p,"""()=>{
 S.customEmotions=[{label:'Old'},{label:'Taken'}];addSummaryEntry('Keep');renderToday();
 summaryDrafts.set(summaryDraftKey(activeDay,'manual-comment','','c_Old'),{text:'Keep draft'});
 const before=JSON.stringify([...summaryDrafts]);if(renameCustomEmotion('Old','Taken'))throw Error('duplicate');
 const original=Storage.prototype.setItem;
 Storage.prototype.setItem=function(k,v){if(k===SK)throw new DOMException('full','QuotaExceededError');return original.call(this,k,v)};
 const ok=renameCustomEmotion('Old','New');Storage.prototype.setItem=original;
 if(ok||JSON.stringify([...summaryDrafts])!==before||!S.customEmotions.some(e=>e.label==='Old'))throw Error('rename rollback');
 }""")
 return 'Duplicate and failed storage retain name and draft keys'

def import_failure(p,c):
 p.wait_for_function('_writeReady')
 ev(p,"()=>{window.a=addSummaryEntry('Saved');toggleSummaryEntryDigest(a.id);renderToday()}")
 p.locator('[data-se-edit]').evaluate('e=>e.click()');p.locator('[data-se-ta]').fill('Retry draft')
 ev(p,"""async()=>{
 const original=Storage.prototype.setItem,before=localStorage.getItem(SK);
 Storage.prototype.setItem=function(k,v){if(k===SK)throw new DOMException('full','QuotaExceededError');return original.call(this,k,v)};
 let failed=false;try{await safeImportJournal({days:{[activeDay]:{summary:'Replacement'}}})}catch(e){failed=true}
 Storage.prototype.setItem=original;
 if(!failed||localStorage.getItem(SK)!==before||day().summaryEntries[0].includeInDigest!==false)throw Error('import rollback');
 }""")
 check(p.locator('[data-se-ta]').input_value()=='Retry draft')
 return 'Failed full replacement retains journal, privacy and live draft'

def all_rename_states(p,c):
 p.wait_for_function('_writeReady')
 return ev(p,"""()=>{
 S.customEmotions=[{label:'Old'}];
 const date=activeDay,other=addDaysKey(date,-1),a=addSummaryEntry('Today'),b=addSummaryEntry('Past',other);
 addEntryEmotion(a.id,'c_Old','Saved');addEntryEmotion(b.id,'c_Old','Past saved',other);
 for(const d of [date,other])for(const kind of ['post-comment','emotion-edit','manual-comment']){
  const id=kind==='manual-comment'?'':d===date?a.id:b.id;
  summaryDrafts.set(summaryDraftKey(d,kind,id,'c_Old'),{text:d+kind,start:1,end:3,direction:'backward',scroll:7});
 }
 editingEntryCommentKey=summaryDraftKey(date,'emotion-edit',a.id,'c_Old');
 viewingCommentEntryId=a.id;viewingCommentEmotionId='c_Old';
 const before=JSON.stringify([...summaryDrafts]);
 if(!renameCustomEmotion('Old','New'))throw Error('rename');
 if(viewingCommentEmotionId!=='c_New'||JSON.parse(editingEntryCommentKey)[3]!=='c_New')throw Error('state not remapped');
 if([...summaryDrafts.keys()].some(k=>JSON.parse(k)[3]==='c_Old'))throw Error('old keys');
 if(getEntryEmotionNote(S.days[other],b.id,'c_New')!=='Past saved')throw Error('past link');
 if(!renameCustomEmotion('New','Old'))throw Error('rename back');
 const post=summaryDrafts.get(summaryDraftKey(other,'post-comment',b.id,'c_Old'));
 if(!post||post.text!==other+'post-comment'||post.direction!=='backward')throw Error('draft changed');
 const source=summaryDraftKey(other,'manual-comment','','c_Old'),target=summaryDraftKey(other,'manual-comment','','c_Target');
 summaryDrafts.set(target,{text:'Conflict'});
 const disk=localStorage.getItem(SK),oldText=summaryDrafts.get(source).text;
 if(renameCustomEmotion('Old','Target')||localStorage.getItem(SK)!==disk||summaryDrafts.get(source).text!==oldText)throw Error('collision overwrite');
 return 'Three comment kinds on two dates, viewer/editor state, selection, rename back and collision';
 }""")

def scoped_replacement(p,c):
 p.wait_for_function('_writeReady')
 return ev(p,"""async()=>{
 const date=activeDay,other=addDaysKey(date,-1),a=addSummaryEntry('Today'),b=addSummaryEntry('Past',other);
 day().draftText='NEW_COMPOSER';markNow();
 summaryDrafts.set(summaryDraftKey(date,'post',a.id),{text:'Today draft'});
 summaryDrafts.set(summaryDraftKey(other,'post',b.id),{text:'Past draft'});
 const incoming={days:{[date]:JSON.parse(JSON.stringify(day()))}};
 const impact=summarizeImportReplacement(S.days,incoming.days);
 if(impact.sessionEdits!==1||impact.drafts!==0)throw Error('wrong scope');
 const full=await buildFullExportObj();
 if(full.days[date].draftText!=='NEW_COMPOSER'||JSON.stringify(full).includes('Today draft'))throw Error('export source');
 await safeImportJournal(incoming);
 if(summaryDrafts.has(summaryDraftKey(date,'post',a.id))||!summaryDrafts.has(summaryDraftKey(other,'post',b.id)))throw Error('wrong date cleared');
 return 'Full replacement clears only affected date; composer included, session text excluded';
 }""")

def export_edges(p,c):
 p.wait_for_function('_writeReady')
 ev(p,"""async bytes=>{
 await _voicePut('one',new Blob([new Uint8Array(bytes)],{type:'audio/wav'}));
 addVoiceSummaryEntry('one',1);addVoiceSummaryEntry('missing',1);
 window.feedback=[];window.warnings=[];showToast=m=>feedback.push(m);_voiceExportWarn=(...args)=>warnings.push(args);
 navigator.canShare=()=>true;navigator.share=async()=>{};
 document.querySelector('#export-voice-btn').click();
 }""",WAV)
 p.wait_for_function("!document.querySelector('#export-voice-btn').disabled",timeout=24000)
 check(ev(p,"warnings.length===1&&warnings[0][1]===1&&warnings[0][2]===1&&feedback.length===0"))
 ev(p,"""async()=>{await _voiceDel('one');document.querySelector('#export-voice-btn').click()}""")
 p.wait_for_function("!document.querySelector('#export-voice-btn').disabled",timeout=24000)
 check(ev(p,"warnings.length===2&&warnings[1][1]===0&&warnings[1][2]===2&&feedback.length===0"))
 return 'Partial and missing audio exports show warnings without full-success toast'

def localized_warning(p,c):
 p.wait_for_function('_writeReady')
 ev(p,"()=>{S.settings.lang='en';addSummaryEntry('Original');renderToday()}")
 p.locator('[data-se-edit]').evaluate('e=>e.click()')
 p.locator('[data-se-ta]').fill('Private draft')
 ev(p,"""()=>{window.outcome='pending';safeImportJournal({days:{[activeDay]:JSON.parse(JSON.stringify(day()))}},null,false,true).then(()=>outcome='ok',()=>outcome='cancel')}""")
 p.wait_for_selector('#err-dlg')
 check('Unsaved edits that will be lost after replacement — 1.' in p.locator('#err-dlg-text').inner_text())
 p.locator('#err-dlg .ob-skip').click(timeout=24000);p.wait_for_function("outcome==='cancel'")
 check(p.locator('[data-se-ta]').input_value()=='Private draft')
 return 'English replacement warning and cancellation retain draft'

class WebKitProfiles:
 def __init__(self,pw):self.pw=pw;self.contexts=[]
 def new_context(self,**kwargs):
  ctx=self.pw.webkit.launch_persistent_context('',executable_path=self.pw.webkit.executable_path,headless=True,**kwargs)
  self.contexts.append(ctx);return ctx
 def close(self):
  for ctx in self.contexts:ctx.close()

with sync_playwright() as pw:
 import os,sys
 browser=WebKitProfiles(pw) if os.environ.get('BACKUP_TEST_WEBKIT') else pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 for name,fn in [('cancel',cancel),('voice_drafts',voice_drafts),('impact',impact),('full_import',full_import),('rename',rename),('rename_failure',rename_failure),('import_failure',import_failure),('all_rename_states',all_rename_states),('scoped_replacement',scoped_replacement),('export_edges',export_edges),('localized_warning',localized_warning)]:
  if len(sys.argv)==1 or name in sys.argv[1:]:run(name,['76.12.2'],fn)
 browser.close()
server.shutdown()
raise SystemExit(any(r['status']=='FAIL' or r.get('pageErrors') for r in results))
