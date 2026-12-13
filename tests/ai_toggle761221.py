"""Global AI visibility, persistence, no-network mode and in-flight cancellation."""
from pathlib import Path
src=Path(__file__).with_name('regression.py').read_text()
exec(src[:src.index('with sync_playwright() as pw:')],globals())

def setup(p):
 p.wait_for_function('_writeReady')
 ev(p,'setAiEnabled(true)')
 ev(p,"""()=>{
 localStorage.setItem(GEMINI_KEY_SK,'SYNTHETIC_KEY');
 window.entry=addSummaryEntry('Test post');toggleSummaryEntryDigest(entry.id);
 renderToday();markNow();day().digest='SAVED_DIGEST';S.aiLegacyHistory={days:{'2025-01-01':'SAVED_HISTORY'},rollups:{}};markNow();
 renderToday();window.before=JSON.stringify(day().summaryEntries);window.historyBefore=JSON.stringify(S.aiLegacyHistory);
 }""")

def visibility(p,c):
 setup(p)
 for lang in ['uk','en']:
  for dark in [True,False]:
   ev(p,"([lang,dark])=>{S.settings.lang=lang;applyTheme(dark);applyI18n();setAiEnabled(true);}",[lang,dark])
   p.locator('[data-page="settings"]').click()
   p.locator('#ai-features-tog').click()
   check(p.locator('#ai-features-tog').get_attribute('aria-checked')=='false')
   for width in [320,390,430]:
    p.set_viewport_size({'width':width,'height':844})
    for page in ['today','notes','dash','settings']:
     p.locator('[data-page="'+page+'"]').click()
     p.wait_for_timeout(80)
     check(p.evaluate("document.querySelector('.page.active').scrollWidth<=innerWidth+1"),page)
    check(p.locator('#gemini-grp').is_hidden())
    check(p.locator('[data-i18n="ai_history"]').is_hidden())
    check(p.locator('[data-i18n="export_period_rollups"]').is_hidden())
    check(p.locator('#ai-day-wrap').is_hidden() and p.locator('#digest-badge').is_hidden())
    check(p.locator('[data-se-digest]').is_hidden())
    check(p.locator('.summary-entry-excluded').count()==0)
   ev(p,"()=>{insTab='ai';renderInsights(document.querySelector('#insights-inner'))}")
   check(ev(p,"insTab==='analysis'"),'Hidden selected tab did not switch')
   check(p.locator('#ai-ins-btn').count()==0)
   for page in ['notes','dash','settings','summary']:
    ev(p,"page=>obOpenPage(page)",page)
    check(ev(p,"()=>getOBSteps().every(s=>!s.aiOnly)"),page)
    ev(p,"obClose()")
   ev(p,"obOpen()")
   check(ev(p,"getOBSteps().length===4&&document.querySelectorAll('.ob-dot').length===4"))
   ev(p,"obClose()")
   check(ev(p,"!/(AI|Gemini|дайджест)/i.test(pinTexts().resetBody)"))
   check(not any(x in p.locator('[data-i18n="settings_footer"]').inner_text() for x in ['AI','зовнішній']))
   ev(p,"setAiEnabled(true)")
   check(p.locator('#gemini-grp').is_visible())
   check(ev(p,"day().digest==='SAVED_DIGEST'&&JSON.stringify(day().summaryEntries)===before&&JSON.stringify(S.aiLegacyHistory)===historyBefore"))
 return 'Both languages/themes, three widths, four pages and help; AI data preserved on re-enable'

def persistence(p,c):
 setup(p)
 p.locator('[data-page="settings"]').click();p.locator('#ai-features-tog').click()
 p.reload();p.wait_for_function('_writeReady')
 check(p.locator('#ai-features-tog').get_attribute('aria-checked')=='false')
 check(p.locator('#gemini-grp').is_hidden())
 check(ev(p,"localStorage.getItem(GEMINI_KEY_SK)==='SYNTHETIC_KEY'"))
 ev(p,"()=>{S.settings.lang='en';applyI18n();renderToday();renderDash()}")
 check(p.locator('#ai-day-wrap').is_hidden())
 ev(p,"async()=>{await safeImportJournal({days:{'2025-02-01':{summary:'Imported'}}});renderToday()}")
 check(ev(p,"!isAiEnabled()"),'Import changed local preference')
 ev(p,"setAiEnabled(true)");p.reload();p.wait_for_function('_writeReady')
 check(ev(p,"isAiEnabled()&&getGeminiKey()==='SYNTHETIC_KEY'"))
 return 'Off/on survive reload and import, key retained'

def disabled_requests(p,c):
 setup(p)
 result=ev(p,"""async()=>{
 setAiEnabled(false);window.requests=0;fetch=async()=>{requests++;throw Error('Network forbidden')};
 for(const fn of [()=>callGemini('X'),()=>generateMonthPanorama('2025-01'),()=>generateYearPanorama(2025),()=>runPeriodAnalysis('2025-01-01','2025-01-31','month')]){
  try{await fn();throw Error('Disabled operation completed')}catch(e){if(e.code!=='aborted')throw e}
 }
 document.querySelector('#ai-day-btn').click();document.querySelector('#digest-btn').click();openAiHistory();
 if(requests||document.querySelector('#err-dlg'))throw Error('Disabled request/dialog');
 return true;
 }""")
 check(result)
 return 'No network, consent, error or history opening while disabled'

def consent(p,c):
 setup(p)
 ev(p,"()=>{window.requests=0;fetch=async()=>{requests++;throw Error('unexpected')};window.outcome='pending';callGemini('SECRET').then(()=>outcome='saved',e=>outcome=e.code)}")
 p.wait_for_selector('#err-dlg')
 ev(p,"setAiEnabled(false)")
 p.wait_for_function("outcome==='aborted'")
 check(ev(p,"requests===0&&!document.querySelector('#err-dlg')"))
 return 'Disabling closes consent without sending'

def response(p,c):
 setup(p)
 ev(p,"""()=>{
 window.signalSeen=null;window.finish=null;
 fetch=(_url,opts)=>{signalSeen=opts.signal;return new Promise(r=>finish=()=>r({ok:true,json:async()=>({candidates:[{content:{parts:[{text:'LATE_AI'}]}}]})}))};
 window.outcome='pending';callGemini('SECRET').then(()=>outcome='saved',e=>outcome=e.code);
 }""")
 p.locator('#err-dlg .ob-next').click()
 p.wait_for_function('!!finish')
 ev(p,"()=>{setAiEnabled(false);if(!signalSeen.aborted)throw Error('Request not aborted');setAiEnabled(true);finish()}")
 p.wait_for_function("outcome==='aborted'")
 check(ev(p,"!document.querySelector('#err-dlg')"))
 return 'Fetch aborted; late response rejected even after re-enabling'

def rollback(p,c):
 setup(p)
 ev(p,"""()=>{
 const original=Storage.prototype.setItem;
 Storage.prototype.setItem=function(k,v){if(k===SK)throw new DOMException('quota','QuotaExceededError');return original.call(this,k,v)};
 const ok=setAiEnabled(false);Storage.prototype.setItem=original;
 if(ok||!isAiEnabled()||S.settings.showAi===false)throw Error('Failed toggle changed mode');
 }""")
 p.locator('#err-dlg .ob-next').click()
 ev(p,"setAiEnabled(false)")
 result=ev(p,"""async()=>{
 const state=await buildFullExportObj();if(state.days[activeDay].digest!=='SAVED_DIGEST'||!state.aiLegacyHistory)throw Error('Backup lost AI data');
 const incoming={days:{[activeDay]:JSON.parse(JSON.stringify(day()))}};
 toggleSummaryEntryDigest(entry.id);
 window.importDone=false;safeImportJournal(incoming,null,false,true).catch(()=>{}).finally(()=>importDone=true);
 return true;
 }""")
 p.wait_for_selector('#err-dlg')
 check(not any(x in p.locator('#err-dlg-text').inner_text() for x in ['AI','Digest','дайджест']))
 p.locator('#err-dlg .ob-skip').click();p.wait_for_function('importDone')
 ev(p,"async()=>{await wipeAllData({undoable:false});renderAfterWipe()}")
 check(ev(p,"!isAiEnabled()&&S.settings.showAi===false"))
 return 'Failed write rolls back toggle; backups retain data; neutral import copy and wipe preserve preference'

def drafts(p,c):
 setup(p)
 ev(p,"()=>{pendingEmoSelectEntryId=entry.id;pendingEmoSelectEmotionId='good';addEntryEmotion(entry.id,'good','Saved');pendingCommentByDay.set(activeDay,{entry:entry.id,emotion:'good'});renderToday()}")
 p.locator('[data-se-edit]').evaluate('e=>e.click()')
 p.locator('[data-se-ta]').fill('Unfinished post')
 p.locator('[data-se-ta]').evaluate('e=>e.setSelectionRange(2,7,"backward")')
 p.locator('[data-se-emo-comment]').fill('Unfinished comment')
 for enabled in [False,True]:
  ev(p,"enabled=>setAiEnabled(enabled)",enabled)
  check(p.locator('[data-se-ta]').input_value()=='Unfinished post')
  check(p.locator('[data-se-ta]').evaluate('e=>[e.selectionStart,e.selectionEnd]')==[2,7])
  check(p.locator('[data-se-emo-comment]').input_value()=='Unfinished comment')
 return 'Toggle keeps text/comment drafts and selection'

def late_error(p,c):
 setup(p)
 ev(p,"""()=>{
 fetch=()=>new Promise((r,reject)=>window.rejectRequest=reject);
 window.outcome='pending';callGemini('X').then(()=>outcome='saved',e=>outcome=e.code);
 }""")
 p.locator('#err-dlg .ob-next').click();p.wait_for_function('!!window.rejectRequest')
 ev(p,"()=>{setAiEnabled(false);setAiEnabled(true);rejectRequest(new TypeError('network'))}")
 p.wait_for_function("outcome==='aborted'")
 check(p.locator('#err-dlg').count()==0)
 return 'Late error stays cancelled after off/on'

def toasts(p,c):
 setup(p)
 ev(p,"showAiToast('Generated summary')")
 p.wait_for_selector('#app-toast.show')
 ev(p,"()=>{setAiEnabled(false);showToast('Saved locally',4000)}")
 p.wait_for_timeout(350)
 check(p.locator('#app-toast').inner_text()=='Saved locally')
 check('Generated summary' not in p.locator('body').inner_text())
 ev(p,"setAiEnabled(true)")
 return 'Active AI feedback removed while ordinary toast remains'

class WebKitProfiles:
 def __init__(self,pw):self.pw=pw;self.contexts=[]
 def new_context(self,**kwargs):
  ctx=self.pw.webkit.launch_persistent_context('',executable_path=self.pw.webkit.executable_path,headless=True,**kwargs)
  self.contexts.append(ctx);return ctx
 def close(self):
  for ctx in self.contexts:ctx.close()
with sync_playwright() as pw:
 import os,sys
 browser=WebKitProfiles(pw) if os.environ.get('AI_TEST_WEBKIT') else pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 for name,fn in [('visibility',visibility),('persistence',persistence),('disabled_requests',disabled_requests),('consent',consent),('response',response),('rollback',rollback),('drafts',drafts),('late_error',late_error),('toasts',toasts)]:
  if len(sys.argv)==1 or name in sys.argv[1:]:run(name,['76.12.2.1'],fn)
 browser.close()
server.shutdown()
raise SystemExit(any(r['status']=='FAIL' or r.get('pageErrors') for r in results))
