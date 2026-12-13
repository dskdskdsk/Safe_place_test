"""Final ZIP roundtrip and real disconnected PWA reopen, Chromium or persistent WebKit."""
from pathlib import Path
src=Path(__file__).with_name('regression.py').read_text()
exec(src[:src.index('with sync_playwright() as pw:')],globals())
import os,re
expected=re.search(r"const APP_VERSION='([^']+)'",Path('index.html').read_text()).group(1)
with sync_playwright() as pw:
 webkit=bool(os.environ.get('SUMMARY_UI_WEBKIT'))
 browser=None
 def context():
  if webkit:return pw.webkit.launch_persistent_context('',executable_path=pw.webkit.executable_path,headless=not bool(os.environ.get('SUMMARY_UI_HEADED')),viewport={'width':390,'height':844})
  return browser.new_context(viewport={'width':390,'height':844})
 if not webkit:browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 c=context();p=c.new_page();errors=[];p.on('pageerror',lambda e:errors.append(str(e)))
 p.goto(URL);p.wait_for_function('_writeReady&&!!navigator.serviceWorker.controller')
 ev(p,"""async ({wav,png})=>{
 setAiEnabled(true);const e=addSummaryEntry('OFFLINE_POST #сімʼя');addEntryEmotion(e.id,'good','LINKED_NOTE');toggleSummaryEntryDigest(e.id);
 addManualEmotionComment('good','MANUAL_NOTE');setAiEnabled(false);
 await _voicePut('offline_voice',new Blob([new Uint8Array(wav)],{type:'audio/wav'}));addVoiceSummaryEntry('offline_voice',.5);
 await _photoPut('offline_photo','data:image/png;base64,'+png);day().photoIds=['offline_photo'];day().draftText='OFFLINE_DRAFT';markNow();renderToday();
 }""",{'wav':WAV,'png':base64.b64encode(PNG).decode()})
 archive=ev(p,"""async()=>{const {zipBlob}=await buildCombinedZip(await buildFullExportObj(),'journal.json');return Array.from(new Uint8Array(await zipBlob.arrayBuffer()))}""")
 target=context();q=target.new_page();q.on('pageerror',lambda e:errors.append(str(e)));q.goto(URL);q.wait_for_function('_writeReady')
 for _ in range(2):
  ev(q,"""async bytes=>{const z=await JSZip.loadAsync(new Uint8Array(bytes));const data=JSON.parse(await z.file('journal.json').async('string'));await safeImportJournal(data,z)}""",archive)
 check(ev(q,"""async wav=>{const d=day(),e=d.summaryEntries[0],v=d.summaryEntries[1];return d.summaryEntries.length===2&&e.text==='OFFLINE_POST #сімʼя'&&e.includeInDigest===false&&getEntryEmotionNote(d,e.id,'good')==='LINKED_NOTE'&&d.emotions[0].comments.some(x=>x.text==='MANUAL_NOTE')&&d.draftText==='OFFLINE_DRAFT'&&JSON.stringify(Array.from(new Uint8Array(await (await _voiceGet(v.audioId)).arrayBuffer())))===JSON.stringify(wav)&&(await _photoGet(d.photoIds))[0]&&(await _mediaKeys()).voices.length===1&&(await _mediaKeys()).photos.length===1&& !isVoiceEnabled()&&!isAiEnabled()}""",WAV),'ZIP double restore changed entries/relations/media/flags/mode')
 target.close()
 ev(p,"""async expected=>{const reg=await navigator.serviceWorker.ready;await reg.update();const keys=await caches.keys();if(keys.filter(k=>k.startsWith('journal-pwa-')).join()!=='journal-pwa-v'+expected)throw Error('wrong cache')}""",expected)
 server.shutdown();server.server_close()
 if not webkit:c.set_offline(True)
 p.reload();p.wait_for_function('_writeReady');check(ev(p,'APP_VERSION')==expected)
 ev(p,"addSummaryEntry('DISCONNECTED_EDIT')")
 p.close();p=c.new_page();p.on('pageerror',lambda e:errors.append(str(e)));p.goto(URL);p.wait_for_function('_writeReady')
 check(ev(p,"""async wav=>{const d=day(),e=d.summaryEntries[0],v=d.summaryEntries[1];return d.summary.includes('DISCONNECTED_EDIT')&&e.includeInDigest===false&&getEntryEmotionNote(d,e.id,'good')==='LINKED_NOTE'&&d.draftText==='OFFLINE_DRAFT'&&JSON.stringify(Array.from(new Uint8Array(await (await _voiceGet(v.audioId)).arrayBuffer())))===JSON.stringify(wav)&&!isVoiceEnabled()&&!isAiEnabled()}""",WAV),'Offline reopen lost metadata, files or preferences')
 ev(p,"()=>{setVoiceEnabled(true);renderToday()}")
 p.locator('[data-voice-play]').click()
 p.wait_for_function('savedVoicePlayback?.audio?.currentTime>0')
 ev(p,'stopVoicePlayback();setVoiceEnabled(false)')
 check(not errors,errors)
 c.close()
 if browser:browser.close()
 print('PASS:',expected,'WebKit' if webkit else 'Chromium','double ZIP restore; linked/manual comments, original tags, photo, byte-identical WAV, drafts and private flags; real server shutdown, offline new-tab reopen and actual WAV playback; no pageErrors')
