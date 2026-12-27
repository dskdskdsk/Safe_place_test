"""Regression tests for closed panels on mobile and navigation during launch."""
from pathlib import Path
import sys

source = Path(__file__).with_name('regression.py').read_text()
exec(source[:source.index('with sync_playwright() as pw:')], globals())


def keyboard_panels(p, ctx):
    p.wait_for_function('_writeReady')
    ev(p, """()=>{
      const viewport={width:390,height:844,offsetTop:0,offsetLeft:0,scale:1};
      Object.defineProperty(window,'visualViewport',{value:viewport});
      window.changeTestViewport=(height,offsetTop=0)=>{
        Object.assign(viewport,{height,offsetTop});
        window.dispatchEvent(new Event('resize'));
      };
    }""")
    p.locator('[data-page=notes]').click()
    p.locator('#notes-search-btn').click()
    search = p.locator('#notes-search-input')
    search.fill('Пошук')
    ev(p, 'changeTestViewport(400,45)')
    p.wait_for_function("document.documentElement.classList.contains('keyboard-open')")

    def check_closed():
        state = ev(p, """()=>Object.fromEntries(
          [...document.querySelectorAll('.sheet,.drawer')].map(panel=>[panel.id,{
            visibility:getComputedStyle(panel).visibility,
            pointerEvents:getComputedStyle(panel).pointerEvents,
            inert:panel.inert,
            hidden:panel.getAttribute('aria-hidden')
          }])
        )""")
        check(bool(state) and all(panel == {
            'visibility': 'hidden', 'pointerEvents': 'none', 'inert': True, 'hidden': 'true'
        } for panel in state.values()), state)

    check_closed()
    check(ev(p, "document.activeElement.id==='notes-search-input'"), 'Search lost focus')
    p.locator('#notes-search-btn').click()
    ev(p, 'changeTestViewport(844)')
    p.wait_for_function("!document.documentElement.classList.contains('keyboard-open')")
    p.locator('[data-page=today]').click()
    if ev(p, "!!document.querySelector('#emo-card.emo-collapsed')"):
        p.locator('#emo-card .emo-ch').click()
    p.locator('#egrid .add-emotion-btn').click()
    p.locator('#custom-emotion-input').fill('Тиха радість')
    ev(p, 'changeTestViewport(400,45)')
    p.wait_for_function("""()=>{
      const sheet=document.querySelector('#emotion-sheet');
      const rect=sheet.getBoundingClientRect();
      return getComputedStyle(sheet).visibility==='visible' &&
        document.activeElement.id==='custom-emotion-input' && rect.top>=44 && rect.bottom<=446;
    }""")
    p.keyboard.press('Escape')
    p.wait_for_function("!document.documentElement.classList.contains('modal-open')")
    check_closed()
    check(ev(p, "document.activeElement.matches('#egrid .add-emotion-btn')"), 'Focus did not return')
    return 'Notes search with reduced visual viewport hides closed sheets and drawer. Emotion sheet still opens and returns focus.'


def startup_routes(p, ctx):
    p.wait_for_function('_writeReady')
    from urllib.parse import urlsplit
    origin = urlsplit(URL).netloc
    requests, navigations, popups = [], [], []
    ctx.on('request', lambda request: requests.append(request.url))
    p.on('framenavigated', lambda frame: navigations.append(frame.url) if frame == p.main_frame else None)
    p.on('popup', lambda popup: popups.append(popup.url))
    p.goto(URL)
    p.wait_for_function('_writeReady')
    app = ev(p, f"""async()=>{{
      const manifest=await fetch('/manifest.json').then(response=>response.json());
      const worker=await navigator.serviceWorker.ready;
      return {{start:manifest.start_url,scope:manifest.scope,
        worker:worker.scope===location.origin+'/',home:location.href==={json.dumps(URL)}}};
    }}""")
    check(app == {'start': '/', 'scope': '/', 'worker': True, 'home': True}, app)
    p.reload()
    p.wait_for_function('_writeReady')
    check(not popups, popups)
    check(bool(navigations) and all(urlsplit(url).netloc == origin for url in navigations), navigations)
    check(bool(requests) and all(urlsplit(url).netloc == origin for url in requests), requests)
    return 'Launch and reload request only the local app origin; manifest and service worker open the journal root'


with sync_playwright() as pw:
    if '--webkit' in sys.argv:
        class WebKitProfiles:
            def new_context(self, **args):
                return pw.webkit.launch_persistent_context(
                    '', executable_path=pw.webkit.executable_path, headless=False, **args
                )

            def close(self):
                pass

        browser = WebKitProfiles()
    else:
        browser = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
    for case in [keyboard_panels, startup_routes]:
        run(case.__name__, ['79.3.1'], case)
    browser.close()
server.shutdown()
raise SystemExit(any(r['status']!='PASS' or r['pageErrors'] for r in results))
