"""Upgrade an installed 76.2 app on the same origin, then open it offline."""
import functools
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import subprocess
import os,re
from threading import Thread

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
BASE = os.environ.get('PWA_UPGRADE_BASE','82b82660d910e5903c63aba1e887fd7ceb992cfa')
old_files = {
    name: subprocess.check_output(['git', 'show', f'{BASE}:{name}'], cwd=ROOT)
    for name in ('index.html', 'sw.js')
}

BASE_VERSION=re.search(r"const APP_VERSION='([^']+)'",old_files['index.html'].decode()).group(1)
CURRENT_VERSION=re.search(r"const APP_VERSION='([^']+)'",(ROOT/'index.html').read_text()).group(1)


class Handler(SimpleHTTPRequestHandler):
    use_old_release = True

    def log_message(self, *_):
        pass

    def do_GET(self):
        path = self.path.partition('?')[0]
        if path == '/':
            path = '/index.html'
        data = old_files.get(path.lstrip('/')) if self.use_old_release else None
        if data is None:
            super().do_GET()
            return
        self.send_response(200)
        self.send_header('Content-Type', self.guess_type(path))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)


server = ThreadingHTTPServer(
    ('127.0.0.1', 0), functools.partial(Handler, directory=ROOT)
)
Thread(target=server.serve_forever, daemon=True).start()
url = f'http://127.0.0.1:{server.server_port}/'

try:
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
        context = browser.new_context()
        page = context.new_page()
        page.goto(url)
        page.wait_for_function('_writeReady && !!navigator.serviceWorker.controller')
        assert page.evaluate('APP_VERSION') == BASE_VERSION
        page.evaluate("""async () => {
          if(typeof setAiEnabled==='function')setAiEnabled(true);
          if(typeof setVoiceEnabled==='function')setVoiceEnabled(true);
          const message=addSummaryEntry('UPGRADE_MARKER #робота');
          addEntryEmotion(message.id,'good','KEEP_COMMENT');
          toggleSummaryEntryDigest(message.id);
          day().draftText='KEEP_DRAFT';
          await _voicePut('upgrade_voice',new Blob(['AUDIO_BYTES'],{type:'audio/webm'}));
          addVoiceSummaryEntry('upgrade_voice',3);
          day().recs=[{id:'old-rec',cat:'read',name:'KEEP_REC',addedDate:TODAY,done:false,doneDate:null}];
          day().media=[{title:'KEEP_MEDIA',cat:'read',status:'progress',note:'KEEP_NOTE'}];
          day().events=['UPGRADE_EVENT_LEGACY',{text:'UPGRADE_EVENT_TIME',time:'09:15',metadata:'keep'}];
          const idea=addRootIdea('UPGRADE_IDEA',TODAY);
          const child=addChildIdea(idea.id,'UPGRADE_CHILD');
          S.ideaStatus[child.id]='pending';
          S.ideaMeta[child.id]={tags:['upgrade'],subtasks:[{text:'UPGRADE_STEP',done:true}]};
          markNow();
        }""")
        archive = bytes(page.evaluate("""async () => {
          const {zipBlob}=await buildCombinedZip(await buildFullExportObj(),'journal.json');
          return Array.from(new Uint8Array(await zipBlob.arrayBuffer()));
        }"""))
        Handler.use_old_release = False
        page.evaluate("""async () => {
          const previous=navigator.serviceWorker.controller;
          const registration=await navigator.serviceWorker.ready;
          await registration.update();
          if(navigator.serviceWorker.controller===previous){
            await new Promise(resolve=>navigator.serviceWorker.addEventListener('controllerchange',resolve,{once:true}));
          }
        }""")
        expected_cache = (ROOT / 'sw.js').read_text().split("'")[1]
        page.wait_for_function("""async expected => {
          const names=(await caches.keys()).filter(key=>key.startsWith('journal-pwa-'));
          const shell=await (await caches.open(expected)).match('/index.html');
          return names.length===1 && names[0]===expected && !!shell;
        }""", arg=expected_cache)
        context.set_offline(True)
        page.reload()
        page.wait_for_function('_writeReady')
        assert page.evaluate('APP_VERSION') == CURRENT_VERSION
        assert page.evaluate("""async () => {
          const d=day(), text=d.summaryEntries[0],voice=d.summaryEntries[1];
          return text.text==='UPGRADE_MARKER #робота' &&
            text.includeInDigest===false && getEntryEmotionNote(d,text.id,'good')==='KEEP_COMMENT' &&
            d.draftText==='KEEP_DRAFT' && voice.duration===3 &&
            await (await _voiceGet(voice.audioId)).text()==='AUDIO_BYTES' &&
            d.recs.length===1 && d.recs[0].id==='old-rec' && d.recs[0].name==='KEEP_REC' &&
            d.recs[0].addedDate===TODAY && d.recs[0].done===false &&
            d.media[0].title==='KEEP_MEDIA' && d.media[0].note==='KEEP_NOTE' &&
            !!d.media[0].id && !!d.media[0].sessionId && readDayMedia(d)[0].status==='active' &&
            d.events.length===2 && d.events[0].text==='UPGRADE_EVENT_LEGACY' &&
            !d.events[0].time && d.events[1].time==='09:15' && d.events[1].metadata==='keep' &&
            typeof d.events[0].id==='string' && d.events[0].id!==d.events[1].id;
        }""")
        assert page.evaluate("""() => {
          const child=rootIdeas()[0].children[0];
          return child.text==='UPGRADE_CHILD' && getIdeaMeta(child.id).subtasks[0].done &&
            ideaStatus(child.id)==='pending' && setIdeaStatus(child.id,'done');
        }""")
        assert page.evaluate("""() => {
          const old=readDayRecommendations(day(),TODAY)[0];
          return !navigator.onLine && commitRecommendation(TODAY,'complete',old) &&
            commitRecommendation(TODAY,'add',null,'OFFLINE_REC','read');
        }""")
        # A recommendation should never create media until the explicit save.
        assert page.evaluate("day().media.length") == 1
        page.locator('#rec-ch').click()
        page.locator('.rec-cat-btn[data-rcat="read"]').click()
        page.locator('#rec-today-list .rec-media-btn').click()
        assert page.input_value('#rec-media-name') == 'OFFLINE_REC'
        page.locator('#err-dlg .ob-next').click()
        media=page.evaluate("day().media")
        assert len(media) == 2 and media[1]['name'] == 'OFFLINE_REC' and media[1]['cat'] == 'read'
        assert media[1]['sessionId'] != media[0]['sessionId']
        page.evaluate("addSummaryEntry('OFFLINE_AFTER_UPGRADE')")
        page.reload()
        page.wait_for_function('_writeReady')
        assert page.evaluate("day().summary.includes('OFFLINE_AFTER_UPGRADE')")
        assert page.evaluate("day().media")==media
        page.close()
        page=context.new_page();page.goto(url);page.wait_for_function('_writeReady')
        assert page.evaluate('APP_VERSION') == CURRENT_VERSION
        assert page.evaluate("day().media")==media
        assert page.evaluate("day().summary.includes('OFFLINE_AFTER_UPGRADE')")
        assert page.evaluate("""() => {
          const child=rootIdeas()[0].children[0];
          const [old,added]=readDayRecommendations(day(),TODAY);
          return ideaStatus(child.id)==='done' && child.updatedAt>0 &&
            old.id==='old-rec' && old.done && old.doneDate===TODAY &&
            added.name==='OFFLINE_REC' && !added.done && added.id!==old.id;
        }""")
        restored_context = browser.new_context()
        restored = restored_context.new_page()
        restored.goto(url)
        restored.wait_for_function('_writeReady')
        restored.locator('#import-file').set_input_files({
            'name': f'journal-{BASE_VERSION}.zip', 'mimeType': 'application/zip', 'buffer': archive
        })
        restored.wait_for_function('!document.querySelector("#import-file").disabled && day().summaryEntries.length===2')
        assert restored.evaluate("""() => {
          const child=rootIdeas()[0].children[0];
          return child.text==='UPGRADE_CHILD' && ideaStatus(child.id)==='pending' &&
            getIdeaMeta(child.id).tags[0]==='upgrade' && getIdeaMeta(child.id).subtasks[0].done;
        }""")
        assert restored.evaluate("""async () => {
          const d=day(),text=d.summaryEntries[0],voice=d.summaryEntries[1];
          return text.text.includes('UPGRADE_MARKER') && text.includeInDigest===false &&
            getEntryEmotionNote(d,text.id,'good')==='KEEP_COMMENT' && d.draftText==='KEEP_DRAFT' &&
            await (await _voiceGet(voice.audioId)).text()==='AUDIO_BYTES' &&
            d.recs.length===1 && d.recs[0].id==='old-rec' && d.recs[0].name==='KEEP_REC' &&
            d.recs[0].addedDate===TODAY && d.recs[0].done===false &&
            d.media[0].title==='KEEP_MEDIA' && d.media[0].note==='KEEP_NOTE' &&
            !!d.media[0].id && !!d.media[0].sessionId && readDayMedia(d)[0].status==='active' &&
            d.events.length===2 && d.events[0].text==='UPGRADE_EVENT_LEGACY' &&
            !d.events[0].time && d.events[1].time==='09:15' && d.events[1].metadata==='keep' &&
            typeof d.events[0].id==='string' && d.events[0].id!==d.events[1].id;
        }""")
        browser.close()
finally:
    server.shutdown()
    server.server_close()

print(f'PASS: {BASE_VERSION} → {CURRENT_VERSION} on one origin; one current cache, journal/IndexedDB preserved; offline edits survive new tab; old ZIP restores into clean profile')
