"""Saved audio ownership, late reads, navigation and reference-safe deletion."""
from pathlib import Path
src=Path(__file__).with_name('regression.py').read_text()
exec(src[:src.index('with sync_playwright() as pw:')],globals())

# A valid eight-second container keeps the real playback check observable in WebKit.
buf=io.BytesIO()
with wave.open(buf,'wb') as w:
 w.setparams((1,2,8000,0,'NONE','not compressed'))
 w.writeframes(b''.join(struct.pack('<h',int(1000*math.sin(2*math.pi*220*i/8000))) for i in range(64000)))
WAV=list(buf.getvalue())

def seed(p):
 p.wait_for_function('_writeReady')
 ev(p,"""async bytes=>{
  const blob=new Blob([new Uint8Array(bytes)],{type:'audio/wav'});
  await _voicePut('one',blob);await _voicePut('two',blob);
  window.one=addVoiceSummaryEntry('one',1).id;window.two=addVoiceSummaryEntry('two',1).id;renderToday();
 }""",WAV)

def race(p,c):
 seed(p)
 return ev(p,"""async()=>{
 const get=_voiceGet;let release;
 _voiceGet=id=>id==='one'?new Promise(r=>release=()=>get(id).then(r)):get(id);
 const pending=playVoiceMsg(one);await playVoiceMsg(two);const winner=_voicePlayerAudio;
 release();await pending;
 if(_voicePlayerAudio!==winner)throw Error('Late first read replaced last choice');
 stopVoicePlayback();_voiceGet=get;
 const queue=[];_voiceGet=()=>new Promise(r=>queue.push(r));
 const a=playVoiceMsg(one),b=playVoiceMsg(two),last=playVoiceMsg(one);
 const blob=await get('one');queue[2](blob);await last;const final=_voicePlayerAudio;
 queue[1](blob);queue[0](blob);await Promise.all([a,b]);
 if(_voicePlayerAudio!==final)throw Error('A B A race');
 stopVoicePlayback();return 'Latest selection wins A B and A B A delayed reads';
 }""")

def transitions(p,c):
 seed(p)
 return ev(p,"""async()=>{
 let step=0;
 for(const action of [
 ()=>document.querySelector('#day-prev-btn').click(),
 ()=>document.querySelector('[data-page="notes"]').click(),
 ()=>openPinOverlay('unlock'),
 ()=>window.dispatchEvent(new Event('pagehide')),
 ()=>{Object.defineProperty(document,'hidden',{value:true,configurable:true});Object.defineProperty(document,'visibilityState',{value:'hidden',configurable:true});document.dispatchEvent(new Event('visibilitychange'));delete document.hidden;delete document.visibilityState;},
 ()=>{day(getExactMemoryDate(TODAY,'month')).summary='Memory';openMemorySession();closeMemorySession();},
 ()=>deleteSummaryEntry(one)]){
  activeDay=TODAY;document.querySelector('[data-page="today"]').click();closePinOverlay();
  if(!day().summaryEntries.some(e=>e.id===one))throw Error('Bad fixture');
  await playVoiceMsg(one);const a=_voicePlayerAudio;action();
  if(!a.paused||_voicePlayerAudio)throw Error('Playback outlived context step '+step);step++;
 }
 return 'Day, tab, PIN, pagehide and deletion stop playback';
 }""")

def late(p,c):
 seed(p)
 return ev(p,"""async()=>{
 const get=_voiceGet;let release;_voiceGet=()=>new Promise(r=>release=r);
 const pending=playVoiceMsg(one);document.querySelector('#day-prev-btn').click();
 release(await get('one'));await pending;
 if(_voicePlayerAudio)throw Error('Pending playback started on wrong day');
 return 'Pending read cancelled by navigation';
 }""")

def shared(p,c):
 seed(p)
 ev(p,"""async()=>{
 const today=JSON.parse(JSON.stringify(day()));
 today.summaryEntries.push({...today.summaryEntries[0],id:'shared-same-day'});
 await safeImportJournal({days:{[TODAY]:today,[addDaysKey(TODAY,-1)]:{summaryEntries:[{id:'shared-past',type:'voice',audioId:'one',duration:1}]}}});
 deleteSummaryEntry(one);
 if(!await _voiceGet('one'))throw Error('Same-day shared file removed');
 deleteSummaryEntry('shared-same-day');
 }""")
 p.reload();p.wait_for_function('_writeReady')
 check(ev(p,"async()=>!!await _voiceGet('one')"),'Shared file deleted')
 ev(p,"()=>{const date=addDaysKey(TODAY,-1);deleteSummaryEntry(day(date).summaryEntries[0].id,date)}")
 p.wait_for_function("async()=>!await _voiceGet('one')")
 return 'Shared file survives reload until last reference is removed'

def failures(p,c):
 seed(p)
 ev(p,"""()=>{window.original=Storage.prototype.setItem;Storage.prototype.setItem=function(k,v){if(k===SK)throw new DOMException('quota','QuotaExceededError');return original.call(this,k,v)};deleteSummaryEntry(one)}""")
 p.reload();p.wait_for_function('_writeReady')
 check(ev(p,"async()=>day().summaryEntries.some(e=>e.audioId==='one')&&!!await _voiceGet('one')"))
 return 'Failed journal deletion preserves stored reference and bytes'

def cleanup(p,c):
 seed(p)
 return ev(p,"""async()=>{
 const create=URL.createObjectURL.bind(URL),revoke=URL.revokeObjectURL.bind(URL),urls=new Set();
 URL.createObjectURL=b=>{const u=create(b);urls.add(u);return u};
 URL.revokeObjectURL=u=>{if(!urls.delete(u))throw Error('Double revoke');revoke(u)};
 await playVoiceMsg(one);const a=_voicePlayerAudio;
 a.pause();const position=a.currentTime;await playVoiceMsg(one);
 if(_voicePlayerAudio!==a||a.currentTime<position)throw Error('Resume replaced audio');
 for(let i=0;i<20;i++)await playVoiceMsg(i%2?one:two);
 const current=_voicePlayerAudio;a.dispatchEvent(new Event('ended'));
 if(_voicePlayerAudio!==current)throw Error('Old event cleared current');
 current.dispatchEvent(new Event('ended'));stopVoicePlayback();
 if(urls.size)throw Error('Leaked player URLs');
 return 'Resume, repeated switching, stale events, ended and repeated cleanup';
 }""")

def replacement(p,c):
 seed(p)
 return ev(p,"""async()=>{
 await playVoiceMsg(one);const old=_voicePlayerAudio;
 await safeImportJournal({days:{[TODAY]:{summary:'Replacement'}}});
 if(_voicePlayerAudio||!old.paused)throw Error('Import left playback');
 await playVoiceMsg(day().summaryEntries[0].id);stopVoicePlayback();
 return 'Successful date replacement stops playback';
 }""")
def live(p,c):
 seed(p)
 # Use real playback and wait for media clock movement.
 p.locator('[data-voice-play]').first.click()
 p.wait_for_function('!!_voicePlayerAudio',timeout=15000)
 ev(p,'window.audio=_voicePlayerAudio')
 p.wait_for_function('audio.currentTime>0.02',timeout=15000)
 ev(p,"()=>{renderSummaryEntries();audio.dispatchEvent(new Event('timeupdate'))}")
 check(ev(p,"parseFloat(document.querySelector('[data-voice-fill]').style.width)>0"),'Progress lost on rerender')
 ev(p,"()=>document.querySelector('#day-prev-btn').click()")
 check(ev(p,'audio.paused&&!_voicePlayerAudio'))
 return 'Real audio clock, live rerender progress and navigation'

def additional(p,c):
 seed(p)
 return ev(p,"""async()=>{
 const get=_voiceGet;let release;
 for(const action of [()=>openPinOverlay('unlock'),()=>deleteSummaryEntry(one)]){
  _voiceGet=()=>new Promise(r=>release=r);
  const pending=playVoiceMsg(one);action();release(await get('one'));await pending;
  if(_voicePlayerAudio)throw Error('Cancelled read revived');
  closePinOverlay();
 }
 _voiceGet=get;
 await playVoiceMsg(two);
 const current=_voicePlayerAudio;
 addSummaryEntry('Other');deleteSummaryEntry(day().summaryEntries.find(e=>e.type==='text').id);
 if(current!==_voicePlayerAudio)throw Error('Other deletion stopped player');
 stopVoicePlayback();
 return 'Late PIN/deletion and unrelated deletion';
 }""")

class WebKitProfiles:
 def __init__(self,pw):self.pw=pw;self.contexts=[]
 def new_context(self,**kwargs):
  ctx=self.pw.webkit.launch_persistent_context('',executable_path=self.pw.webkit.executable_path,headless=True,**kwargs)
  self.contexts.append(ctx);return ctx
 def close(self):
  for ctx in self.contexts:ctx.close()

with sync_playwright() as pw:
 import os
 browser=WebKitProfiles(pw) if os.environ.get('VOICE_TEST_WEBKIT') else pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--autoplay-policy=no-user-gesture-required'])
 for name,fn in [('race',race),('transitions',transitions),('late',late),('shared',shared),('failure',failures),('cleanup',cleanup),('replacement',replacement),('live',live),('additional',additional)]:run(name,['76.12.1'],fn)
 browser.close()
server.shutdown()
raise SystemExit(any(r['status']=='FAIL' or r.get('pageErrors') for r in results))
