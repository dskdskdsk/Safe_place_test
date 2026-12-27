"""Missing-photo dates in the real ZIP and JSON import dialogs."""
from pathlib import Path
import zipfile
import sys

source = Path(__file__).with_name('regression.py').read_text()
exec(source[:source.index('with sync_playwright() as pw:')], globals())


def upload_zip(p, data, attachments=()):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, 'w', zipfile.ZIP_DEFLATED) as archive:
        archive.writestr('journal.json', json.dumps(data))
        for name, content in attachments:
            archive.writestr(name, content)
    p.locator('#import-file').set_input_files({
        'name': 'journal.zip', 'mimeType': 'application/zip', 'buffer': buffer.getvalue()
    })


def zip_shared_photos(p, ctx):
    p.wait_for_function('_writeReady')
    ev(p, """async url=>{
      await _photoPut('local',url);
      window.beforeImport={disk:localStorage.getItem(SK),media:JSON.stringify(await _mediaKeys())};
    }""", 'data:image/png;base64,' + base64.b64encode(PNG).decode())
    days = {
        f'2025-12-{date}': {'photoIds': ['shared']} for date in range(10, 15)
    }
    days['2025-12-14']['photoIds'] += ['shared', 'also-missing', 'packed', 'local']
    days['2025-12-14']['ideas'] = ['Test idea']
    data = {'days': days}
    attachments = [('photos/packed.png', PNG)]
    upload_zip(p, data, attachments)
    dialog = p.locator('#err-dlg')
    warning = dialog.locator('#err-dlg-text').inner_text()
    check('Відсутні фото · 2' in warning and '14 грудня 2025' in warning and '· 2' in warning, warning)
    check('10 грудня 2025' not in warning and 'голосові' not in warning and '· 0' not in warning, warning)
    check('Записи й доступні файли відновляться' in warning and 'З архіву буде додано нові ідеї · 1' in warning, warning)
    more = dialog.locator('details')
    check('· 2' in more.locator('summary').inner_text())
    more.locator('summary').click()
    check('10 грудня 2025' in more.locator('.ob-text').inner_text())
    dialog.locator('.ob-skip').click()
    p.wait_for_function("!document.getElementById('import-file').disabled")
    check(ev(p, """async()=>beforeImport.disk===localStorage.getItem(SK)&&
      beforeImport.media===JSON.stringify(await _mediaKeys())"""), 'cancel changed journal or media')

    upload_zip(p, data, attachments)
    dialog.get_by_role('button', name='Відновити доступне').click()
    p.wait_for_function("!_importBusy && document.getElementById('err-dlg-text')?.textContent.includes('Відновлено фото')")
    warning = dialog.locator('#err-dlg-text').inner_text()
    check('Відсутні фото · 2' in warning and '14 грудня 2025' in warning and 'Відновлено фото: 1' in warning, warning)
    check('Посилання на відсутні файли залишилися в записах' in warning, warning)
    check(ev(p, """async()=>{
      const d=S.days['2025-12-14'];
      return d.photoIds.includes('shared') && d.photoIds.includes('also-missing') &&
        d.photoIds.includes('local') && d.photoIds.some(id=>id.startsWith('imp_')) &&
        S.days['2025-12-10'].photoIds.includes('shared') && rootIdeas().length===1;
    }"""))
    return 'Two files missing across five dates, expand remaining dates, restore context and new ideas, cancel leaves data intact and restore keeps references'


def json_replacement_en(p, ctx):
    p.wait_for_function('_writeReady')
    ev(p, """()=>{
      S.settings.lang='en';
      addSummaryEntry('Local post','2025-02-03');
      markNow();
    }""")
    data = {'days': {'2025-02-03': {'photoIds': ['missing']}}}
    p.locator('#import-file').set_input_files({
        'name': 'journal.json', 'mimeType': 'application/json', 'buffer': json.dumps(data).encode()
    })
    dialog = p.locator('#err-dlg')
    warning = dialog.locator('#err-dlg-text').inner_text()
    check('Missing photos · 1' in warning and '3 February 2025' in warning, warning)
    check('Existing days will be replaced with data from the archive · 1' in warning and 'Posts absent from the archive · 1' in warning, warning)
    check('Entries and available files will be restored' in warning and '· 0' not in warning and 'AI' not in warning, warning)
    check(dialog.get_by_role('button', name='Import and replace').is_visible())
    dialog.locator('.ob-skip').click()
    p.wait_for_function("!document.getElementById('import-file').disabled")
    check(ev(p, "S.days['2025-02-03'].summary==='Local post'"))
    return 'English date and overwrite counts in JSON import; cancellation keeps existing day'


def voice_toggle(p, ctx):
    p.wait_for_function('_writeReady')
    for enabled in (False, True):
        ev(p, "value=>setVoiceEnabled(value)", enabled)
        upload_zip(p, {'days': {'2025-12-10': {'summaryEntries': [
            {'id': 'voice', 'type': 'voice', 'audioId': 'missing-voice'}
        ]}}})
        dialog = p.locator('#err-dlg')
        warning = dialog.locator('#err-dlg-text').inner_text()
        expected = 'Відсутні голосові · 1' if enabled else 'Інші відсутні медіафайли · 1'
        check(expected in warning and 'фото' not in warning, warning)
        dialog.locator('.ob-skip').click()
        p.wait_for_function("!document.getElementById('import-file').disabled")
    return 'Missing audio remains a generic media warning with voice disabled'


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
    for case in [zip_shared_photos, json_replacement_en, voice_toggle]:
        run(case.__name__, ['79.2.2'], case)
    browser.close()
server.shutdown()
raise SystemExit(any(r['status']!='PASS' or r['pageErrors'] for r in results))
