"""Synthetic voice lifecycle and two-store failure acceptance."""
from pathlib import Path
src=Path(__file__).with_name('regression.py').read_text();exec(src[:src.index('with sync_playwright() as pw:')],globals())
def double_send(p,c):
 p.wait_for_function('_writeReady')
 return ev(p,"""async()=>{_voicePreviewBlob=new Blob(['VOICE']);_voicePreviewDuration=7;showVoicePreview();const put=_voicePut;_voicePut=async(...a)=>{await new Promise(r=>setTimeout(r,150));return put(...a)};await Promise.all([sendVoiceMessage(),sendVoiceMessage()]);const keys=await _mediaKeys();if(countDayVoiceEntries(day())!==1||keys.voices.length!==1||day().summaryEntries[0].duration!==7)throw Error('duplicate voice');return 'Double send yields one file, one post, original duration';}""")
def date_guard(p,c):
 p.wait_for_function('_writeReady')
 return ev(p,"""async()=>{_voicePreviewBlob=new Blob(['VOICE']);_voicePreviewDuration=3;showVoicePreview();const anchor=activeDay;document.querySelector('#day-prev-btn').click();if(activeDay!==anchor)throw Error('date moved');goEditDay(addDaysKey(anchor,-1));if(activeDay!==anchor)throw Error('calendar bypass');const put=_voicePut;_voicePut=async(...a)=>{activeDay=addDaysKey(anchor,-2);return put(...a)};await sendVoiceMessage();if(countDayVoiceEntries(S.days[anchor])!==1||countDayVoiceEntries(day()))throw Error('wrong anchor');return 'Navigation blocked, async save remains anchored even if activeDay changes';}""")
def retry(p,c):
 p.wait_for_function('_writeReady')
 return ev(p,"""async()=>{day().draftText='KEEP_DRAFT';markNow();_voicePreviewBlob=new Blob(['VOICE']);_voicePreviewDuration=8;showVoicePreview();const set=Storage.prototype.setItem;Storage.prototype.setItem=function(k,v){if(k===SK)throw new DOMException('quota','QuotaExceededError');return set.call(this,k,v)};await sendVoiceMessage();Storage.prototype.setItem=set;if(!_voicePreviewBlob||countDayVoiceEntries(day())||countDayVoiceEntries(JSON.parse(localStorage.getItem(SK)).days[TODAY]))throw Error('preview lost or ghost entry');await sendVoiceMessage();if(countDayVoiceEntries(day())!==1||day().draftText!=='KEEP_DRAFT'||(await _mediaKeys()).voices.length!==1)throw Error('retry duplicate or draft lost');return 'Failed journal write retains preview, retry saves once and preserves text draft';}""")
def recorder(p,c):
 p.wait_for_function('_writeReady')
 ev(p,"()=>{day().draftText='TEXT_DRAFT';markNow()}")
 p.locator('#voice-mic-btn').click();p.wait_for_function("_voiceMediaRecorder?.state==='recording'");p.wait_for_timeout(650)
 anchor=ev(p,'activeDay');p.locator('#day-prev-btn').click();check(ev(p,'activeDay')==anchor)
 ev(p,"()=>{renderToday();if(document.querySelector('#voice-mic-btn').style.display!=='none'||!document.querySelector('#summary-send-btn').disabled)throw Error('recording UI reset');_voiceStream.getAudioTracks()[0].onended();}")
 p.wait_for_function('!!_voicePreviewBlob');check(ev(p,'_voicePreviewBlob.size>0'))
 ev(p,"()=>{renderToday();if(document.querySelector('#summary-send-btn').disabled)throw Error('preview send disabled')}")
 ev(p,'async()=>{await Promise.all([sendVoiceMessage(),sendVoiceMessage()]);}')
 p.reload();p.wait_for_function('_writeReady')
 check(ev(p,"()=>countDayVoiceEntries(day())===1&&day().draftText==='TEXT_DRAFT'"));return 'Actual fake-device MediaRecorder, interruption, rerender, guarded navigation, double send and reload'
def late_permission(p,c):
 p.wait_for_function('_writeReady')
 return ev(p,"""async()=>{const real=navigator.mediaDevices.getUserMedia.bind(navigator.mediaDevices),oldStream=await real({audio:true});let release;navigator.mediaDevices.getUserMedia=()=>new Promise(r=>release=r);const old=startVoiceRecording();cancelVoiceRecording();activeDay=addDaysKey(TODAY,-1);navigator.mediaDevices.getUserMedia=real;await startVoiceRecording();const current=_voiceStream;release(oldStream);await old;if(_voiceStream!==current||current.getTracks()[0].readyState!=='live'||oldStream.getTracks()[0].readyState!=='ended')throw Error('late permission corrupted session');cancelVoiceRecording();return 'Cancelled late permission stops only its own stream, new session survives';}""")
def interrupted_save(p,c):
 p.wait_for_function('_writeReady')
 ev(p,"""()=>{addSummaryEntry('EXISTING');_voicePreviewBlob=new Blob(['STAGED']);_voicePreviewDuration=5;const put=_voicePut;_voicePut=async(...a)=>{await put(...a);window.staged=true;await new Promise(()=>{})};void sendVoiceMessage();}""")
 p.wait_for_function('window.staged===true');p.reload();p.wait_for_function('_writeReady')
 check(ev(p,"async()=>day().summary==='EXISTING'&&countDayVoiceEntries(day())===0&&(await _mediaKeys()).voices.length===0&&localStorage.getItem(PENDING_VOICE_KEY)===null"));return 'Reload after staged audio removes only uncommitted file and keeps existing journal'
def committed_marker(p,c):
 p.wait_for_function('_writeReady')
 ev(p,"""async()=>{const remove=Storage.prototype.removeItem;Storage.prototype.removeItem=function(k){if(k===PENDING_VOICE_KEY)throw Error('injected cleanup failure');return remove.call(this,k)};_voicePreviewBlob=new Blob(['SAVED']);_voicePreviewDuration=4;await sendVoiceMessage();Storage.prototype.removeItem=remove;if(_voicePreviewBlob)throw Error('saved preview retained');}""")
 p.reload();p.wait_for_function('_writeReady');check(ev(p,"async()=>countDayVoiceEntries(day())===1&&(await _mediaKeys()).voices.length===1&&localStorage.getItem(PENDING_VOICE_KEY)===null"));return 'Reload after commit preserves referenced audio and clears deferred marker'
def idb_retry(p,c):
 p.wait_for_function('_writeReady')
 return ev(p,"""async()=>{_voicePreviewBlob=new Blob(['RETRY']);_voicePreviewDuration=6;const put=_voicePut;_voicePut=async()=>{throw Error('injected IDB failure')};await sendVoiceMessage();_voicePut=put;if(!_voicePreviewBlob||countDayVoiceEntries(day()))throw Error('IDB failure lost recording');await sendVoiceMessage();if(countDayVoiceEntries(day())!==1||(await _mediaKeys()).voices.length!==1)throw Error('IDB retry duplicate');return 'IDB failure retains recording and retries once';}""")

def denied_permission(p,c):
 p.wait_for_function('_writeReady')
 return ev(p,"""async()=>{const real=navigator.mediaDevices.getUserMedia.bind(navigator.mediaDevices);navigator.mediaDevices.getUserMedia=async()=>{throw new DOMException('Denied','NotAllowedError')};await startVoiceRecording();navigator.mediaDevices.getUserMedia=real;if(voiceBusy()||_voiceSession||_voiceStream)throw Error('denied permission left busy state');const original=activeDay;document.querySelector('#day-prev-btn').click();if(activeDay===original)throw Error('denied permission blocks navigation');return 'Permission denial releases session and allows date changes';}""")
def invalid_marker(p,c):
 p.wait_for_function('_writeReady');ev(p,"async()=>{await _voicePut('unrelated',new Blob(['KEEP']));localStorage.setItem(PENDING_VOICE_KEY,JSON.stringify({version:1,audioId:'unrelated'}))}")
 p.reload();p.wait_for_selector('#err-dlg')
 check(ev(p,"async()=>!_writeReady&&!!(await _voiceGet('unrelated'))&&localStorage.getItem(PENDING_VOICE_KEY)!==null"))
 check('голосове' in p.locator('#err-dlg-title').inner_text());return 'Invalid recovery marker never deletes unrelated media or enables writes'

def midnight(p,c):
 p.wait_for_function('_writeReady')
 return ev(p,"""async()=>{const current=todayKey();TODAY=addDaysKey(current,-1);activeDay=TODAY;_voiceSession=newVoiceSession();_voicePreviewBlob=new Blob(['MIDNIGHT']);_voicePreviewDuration=5;if(checkDayRollover()||activeDay!==TODAY)throw Error('midnight moved active recording');await sendVoiceMessage();if(countDayVoiceEntries(S.days[addDaysKey(current,-1)])!==1)throw Error('midnight saved to wrong day');if(!checkDayRollover()||activeDay!==current)throw Error('rollover did not resume');return 'Midnight waits for voice, saves original day, then follows today';}""")

with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox','--use-fake-device-for-media-stream','--use-fake-ui-for-media-stream'])
 for name,fn in [('double_send',double_send),('date_guard',date_guard),('retry',retry),('recorder',recorder),('late_permission',late_permission),('interrupted_save',interrupted_save),('committed_marker',committed_marker),('idb_retry',idb_retry),('denied_permission',denied_permission),('invalid_marker',invalid_marker),('midnight',midnight)]:run(name,['H'],fn)
 browser.close()
raise SystemExit(any(r['status']=='FAIL' or r.get('pageErrors') for r in results))
