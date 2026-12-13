"""Fresh-profile defaults, explicit preference retention and complete voice hiding."""
from pathlib import Path
src=Path(__file__).with_name('regression.py').read_text()
exec(src[:src.index('with sync_playwright() as pw:')],globals())

def defaults(p,c):
 p.wait_for_function('_writeReady')
 check(ev(p,"!isAiEnabled()&&!isVoiceEnabled()"))
 check(p.locator('#gemini-grp').is_hidden() and p.locator('#voice-mic-btn').is_hidden())
 p.locator('[data-page="settings"]').click()
 for id in ['ai-features-tog','voice-vis-tog']:check(p.locator('#'+id).get_attribute('aria-checked')=='false')
 p.locator('#voice-vis-tog').click();p.locator('#ai-features-tog').click()
 p.reload();p.wait_for_function('_writeReady');check(ev(p,'isAiEnabled()&&isVoiceEnabled()'))
 ev(p,'()=>{setVoiceEnabled(false);setAiEnabled(false)}')
 p.reload();p.wait_for_function('_writeReady');check(ev(p,'!isAiEnabled()&&!isVoiceEnabled()'))
 return 'Fresh profiles off, explicit on/off preserved across reload'

def hiding(p,c):
 p.wait_for_function('_writeReady')
 ev(p,"""async bytes=>{
 setVoiceEnabled(true);
 await _voicePut('one',new Blob([new Uint8Array(bytes)],{type:'audio/wav'}));
 for(let i=0;i<5;i++)addVoiceSummaryEntry('one',1);
 addSummaryEntry('TEXT');addVoiceSummaryEntry('one',1,addDaysKey(TODAY,-1));
 renderToday();window.stored=JSON.stringify(S.days);
 setVoiceEnabled(false);
 }""",WAV)
 for lang in ['uk','en']:
  ev(p,"lang=>{S.settings.lang=lang;applyI18n();renderToday()}",lang)
  for width in [320,390,430]:
   p.set_viewport_size({'width':width,'height':844})
   check(p.locator('#voice-mic-btn').is_hidden())
   check(p.locator('[data-voice-play]').count()==0)
   check(p.locator('#summary-entries [data-se-text]').inner_text()=='TEXT')
   check(p.locator('#summary-next-btn').count()==0)
   p.locator('[data-page="settings"]').click()
   check(p.locator('#export-voice-btn').is_hidden() and p.locator('#import-voice-btn').is_hidden())
  ev(p,"()=>{renderNotesList();openDrawer(addDaysKey(TODAY,-1))}")
  check('🎙' not in p.locator('#day-drawer').inner_text())
  ev(p,"closeDrawer()")
 check(ev(p,"JSON.stringify(S.days)===stored"))
 check(ev(p,"async()=>!!await _voiceGet('one')"))
 ev(p,"setVoiceEnabled(true)")
 check(p.locator('[data-voice-play]').count()>0)
 return 'Posts, pagination, archive actions and drawer counts hidden without data changes'

def backups(p,c):
 p.wait_for_function('_writeReady')
 result=ev(p,"""async bytes=>{
 await _voicePut('file',new Blob([new Uint8Array(bytes)],{type:'audio/wav'}));
 addVoiceSummaryEntry('file',1);markNow();
 const {zipBlob}=await buildCombinedZip(await buildFullExportObj(),'journal.json');
 const zip=await JSZip.loadAsync(zipBlob);
 if(!zip.file('voice/file.wav'))throw Error('Hidden audio missing from full backup');
 let failed=false;try{await restoreVoiceEntriesFromZip(zip)}catch(e){failed=e.code==='aborted'}
 if(!failed)throw Error('Separate import should remain disabled');
 const journal=JSON.parse(await zip.file('journal.json').async('string'));await safeImportJournal(journal,zip);
 if(isVoiceEnabled()||isAiEnabled()||!await _voiceGet(day().summaryEntries[0].audioId))throw Error('Restore changed mode or lost audio');
 window.feedback=[];showToast=m=>feedback.push(m);showImportSummary(false,{addedDays:1,updatedDays:0,skippedDays:0},{voices:1});
 return feedback;
 }""",WAV)
 check(all('голос' not in x.lower() for x in result))
 return 'Full ZIP keeps audio and restores while disabled; separate import gated and feedback neutral'

def rollback(p,c):
 p.wait_for_function('_writeReady')
 ev(p,"""()=>{
 const original=Storage.prototype.setItem;
 Storage.prototype.setItem=function(k,v){if(k===SK)throw new DOMException('full','QuotaExceededError');return original.call(this,k,v)};
 const ok=setVoiceEnabled(true);Storage.prototype.setItem=original;
 if(ok||isVoiceEnabled()||S.settings.showVoice===true)throw Error('Failed toggle changed mode');
 }""")
 p.locator('#err-dlg .ob-next').click()
 ev(p,"""()=>{setVoiceEnabled(true);_voicePreviewBlob=new Blob(['UNSENT']);showVoicePreview();if(setVoiceEnabled(false)||!_voicePreviewBlob||!isVoiceEnabled())throw Error('Unsent recording lost');cancelVoiceRecording();if(!setVoiceEnabled(false))throw Error('Cannot disable after cancel')}""")
 return 'Failed write rolls back; unfinished recording preserved until sent or cancelled'

def legacy(p,c):
 p.wait_for_function('_writeReady')
 ev(p,"()=>{S.settings.showVoice=true;S.settings.showAi=true;markNow()}")
 p.reload();p.wait_for_function('_writeReady');check(ev(p,"isAiEnabled()&&isVoiceEnabled()"))
 return 'Existing explicit true preferences retained'

def memories(p,c):
 p.wait_for_function('_writeReady')
 ev(p,"""async bytes=>{
 const k=getExactMemoryDate(TODAY,'month');await _voicePut('past',new Blob([new Uint8Array(bytes)],{type:'audio/wav'}));
 addVoiceSummaryEntry('past',1,k);addSummaryEntry('Past text',k);markNow();
 window.original=JSON.stringify(S.days);openMemorySession();
 }""",WAV)
 check(p.locator('#memory-body .voice-msg').count()==0)
 check('Past text' in p.locator('#memory-body').inner_text())
 ev(p,'closeMemorySession()')
 check(ev(p,'JSON.stringify(S.days)===original'))
 ev(p,'()=>{setVoiceEnabled(true);openMemorySession()}')
 p.wait_for_selector('#memory-body audio',state='attached')
 ev(p,'setVoiceEnabled(false)')
 check(p.locator('#memory-body .voice-msg').count()==0)
 ev(p,'setVoiceEnabled(true)')
 p.wait_for_selector('#memory-body audio',state='attached')
 ev(p,'closeMemorySession()')
 return 'Memories hide voice players, including live mode changes, and retain read-only data'

def comments(p,c):
 p.wait_for_function('_writeReady')
 ev(p,"""()=>{setVoiceEnabled(true);const v=addVoiceSummaryEntry('id',1);addEntryEmotion(v.id,'good','Saved');pendingEmoSelectEntryId=v.id;pendingEmoSelectEmotionId='good';pendingCommentByDay.set(activeDay,{entry:v.id,emotion:'good'});renderToday()}""")
 p.locator('[data-se-emo-comment]').fill('Unfinished note')
 ev(p,'setVoiceEnabled(false)')
 check(p.locator('[data-se-emo-comment]').count()==0)
 ev(p,'setVoiceEnabled(true)')
 check(p.locator('[data-se-emo-comment]').input_value()=='Unfinished note')
 return 'Voice-linked comment editor hides and returns with its draft'

class WebKitProfiles:
 def __init__(self,pw):self.pw=pw;self.contexts=[]
 def new_context(self,**kwargs):
  ctx=self.pw.webkit.launch_persistent_context('',executable_path=self.pw.webkit.executable_path,headless=True,**kwargs)
  self.contexts.append(ctx);return ctx
 def close(self):
  for ctx in self.contexts:ctx.close()

with sync_playwright() as pw:
 import os,sys
 browser=WebKitProfiles(pw) if os.environ.get('DEFAULTS_TEST_WEBKIT') else pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 for name,fn in [('defaults',defaults),('hiding',hiding),('backups',backups),('rollback',rollback),('legacy',legacy),('memories',memories),('comments',comments)]:
  if len(sys.argv)==1 or name in sys.argv[1:]:run(name,['76.12.2.2'],fn)
 browser.close()
server.shutdown()
raise SystemExit(any(r['status']=='FAIL' or r.get('pageErrors') for r in results))
