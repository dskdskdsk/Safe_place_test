"""Accessible emotion controls, legacy layouts, contrast and draft safety."""
from pathlib import Path
import sys

source = Path(__file__).with_name('regression.py').read_text()
exec(source[:source.index('with sync_playwright() as pw:')], globals())


def open_emotions(p):
    p.wait_for_function('_writeReady')
    if ev(p, "!!document.querySelector('#emo-card.emo-collapsed')"):
        p.locator('#emo-card .emo-ch').click()


def add_custom(p, label):
    p.locator('#egrid .add-emotion-btn').click()
    p.locator('#custom-emotion-input').fill(label)
    p.locator('#custom-emotion-save').click()
    p.wait_for_function("!document.querySelector('#emotion-sheet.open')")
    return ev(p, 'S.customEmotions.at(-1).id')


def accessible_rename(p, ctx):
    open_emotions(p)
    emotion_id = add_custom(p, 'Тихий день')
    selector = f'#egrid [data-id="{emotion_id}"]'
    chip = p.locator(selector)
    archive = p.locator(f'[data-archive-emotion="{emotion_id}"]')
    check(archive.evaluate('e=>e.tagName') == 'BUTTON' and not chip.locator('button').count())
    manager = p.locator('#emotion-manage summary')
    manager.focus()
    manager.press('Enter')
    choice = p.locator(f'[data-emotion-rename="{emotion_id}"]')
    choice.focus()
    choice.press('Enter')
    dialog = p.locator('dialog.edit-text-dialog[open]')
    dialog.locator('input').fill('Спокій')
    dialog.locator('input').press('Enter')
    check(ev(p, "id=>findCustomEmotion(id).label==='Спокій'&&!day().emotions.length", emotion_id))
    p.wait_for_function("document.activeElement?.dataset.emotionRename===S.customEmotions[0].id")
    chip.dblclick()
    dialog.locator('input').fill('Тихий спокій')
    dialog.locator('button.save').click()
    check(ev(p, "id=>findCustomEmotion(id).label==='Тихий спокій'&&!day().emotions.length", emotion_id))
    return 'Keyboard list and double tap rename the same ID while keeping the selection'


def comments_and_guard(p, ctx):
    open_emotions(p)
    p.locator('#egrid [data-id="good"]').click()
    p.locator('.emotion-new-comment-ta').fill('Перший')
    p.locator('.emotion-new-comment-row button').click()
    p.locator('.emotion-new-comment-ta').fill('Другий')
    p.locator('.emotion-new-comment-row button').click()
    p.set_viewport_size({'width':320,'height':844})
    edit = p.locator('.emotion-from-entry-edit').first
    delete = p.locator('.emotion-from-entry-del').first
    for control in (edit, delete):
        attrs = control.evaluate("e=>({tag:e.tagName,name:e.getAttribute('aria-label'),rect:e.getBoundingClientRect().toJSON()})")
        check(attrs['tag'] == 'BUTTON' and attrs['name'] and attrs['rect']['width'] >= 34 and attrs['rect']['height'] >= 36, attrs)
    edit.focus()
    edit.press('Enter')
    p.wait_for_function("document.activeElement.classList.contains('emotion-from-entry-edit-ta')")
    p.locator('.emotion-from-entry-cancel-btn').focus()
    p.locator('.emotion-from-entry-cancel-btn').press('Enter')
    check(p.locator('.emotion-new-comment-ta').get_attribute('placeholder') == 'Додати коментар…')
    delete.click()
    check(p.locator('.emotion-from-entry-item').count() == 2 and delete.get_attribute('data-confirm-arm') == '1')
    p.locator('.emotion-from-entry-del').nth(1).click()
    check(p.locator('.emotion-from-entry-item').count() == 2 and delete.get_attribute('data-confirm-arm') is None)
    delete.click()
    delete.click()
    p.wait_for_function("day().emotions[0].comments.map(c=>c.text).join()==='Другий'")
    p.reload()
    p.wait_for_function('_writeReady')
    check(ev(p, "day().emotions[0].comments.map(c=>c.text).join()==='Другий'"))
    return 'Semantic touch targets, editor focus and per-comment confirmation preserve the other comment after reload'


def layout_contrast(p, ctx):
    open_emotions(p)
    label = 'НезвичнаЕмоція' * 9
    emotion_id = ev(p, """async label=>{
      const date=activeDay;
      await safeImportJournal({days:{[date]:{}},customEmotions:[{label,level:'neu',color:'#facc15'}]});
      const custom=S.customEmotions[0].id;
      const post=addSummaryEntry('Layout',date);
      for(const id of ['great','good','ok','meh','bad','anxious','tired',custom])addEntryEmotion(post.id,id,'',date);
      renderToday();
      return custom;
    }""", label)
    for width in [320,375,390,430]:
        p.set_viewport_size({'width':width,'height':844})
        for lang in ['uk','en']:
            metrics = ev(p, """lang=>{
              S.settings.lang=lang;
              renderToday();
              const grid=document.querySelector('#egrid');
              const chip=grid.querySelector('.custom-emotion-chip');
              const cross=chip.querySelector('.emotion-archive-control');
              const edge=x=>x.getBoundingClientRect().right;
              const luminance=rgb=>{
                const [r,g,b]=rgb.match(/\\d+/g).slice(0,3).map(n=>Number(n)/255).map(v=>v<=.04045?v/12.92:((v+.055)/1.055)**2.4);
                return .2126*r+.7152*g+.0722*b;
              };
              const contrasts=[];
              for(const dark of [false,true]){
                applyTheme(dark);
                for(const badge of document.querySelectorAll('#page-today .se-emo-tag-wrap')){
                  const {color,backgroundColor}=getComputedStyle(badge);
                  const values=[luminance(color),luminance(backgroundColor)].sort((a,b)=>a-b);
                  contrasts.push((values[1]+.05)/(values[0]+.05));
                }
              }
              return {edge:edge(cross),grid:edge(grid),page:document.documentElement.scrollWidth,
                chipHeight:chip.getBoundingClientRect().height,contrast:Math.min(...contrasts)};
            }""", lang)
            check(metrics['edge'] <= metrics['grid'] + 1 and metrics['page'] <= width
                  and metrics['chipHeight'] > 36 and metrics['contrast'] >= 4.5, (width,lang,metrics))
    ev(p, "S.settings.lang='uk';applyTheme(false);renderToday()")
    p.locator('#egrid .add-emotion-btn').click()
    check(p.locator('#custom-emotion-input').get_attribute('maxlength') == '80')
    ev(p, "document.getElementById('custom-emotion-input').value='x'.repeat(81)")
    p.locator('#custom-emotion-save').click()
    check(ev(p, "([id,label])=>S.customEmotions.length===1&&findCustomEmotion(id).label===label", [emotion_id,label]))
    return 'Long legacy label and archive action fit all four phone widths. Solid badges meet 4.5:1 in both themes and languages.'


def archived_mark(p, ctx):
    open_emotions(p)
    emotion_id = add_custom(p, 'Вдячність')
    p.locator(f'#egrid [data-id="{emotion_id}"]').click()
    p.wait_for_function("day().emotions.length===1")
    p.locator(f'[data-archive-emotion="{emotion_id}"]').click()
    remove = p.locator(f'[data-remove-emotion="{emotion_id}"]')
    check(remove.is_visible())
    remove.click()
    check(ev(p, "id=>!day().emotions.length&&isArchivedEmotion(id)", emotion_id))
    return 'Archived emotion remains archived when its independent day mark is removed'


def language_cancel(p, ctx):
    open_emotions(p)
    p.locator('#egrid [data-id="good"]').click()
    field = p.locator('.emotion-new-comment-ta')
    field.fill('Збережений коментар')
    p.locator('.emotion-new-comment-row button').click()
    field.fill('Чернетка')
    p.locator('[data-page=settings]').click()
    p.locator('#lang-en-btn').click()
    dialog = p.locator('#err-dlg')
    check('Незбережені коментарі' in dialog.locator('#err-dlg-text').inner_text())
    dialog.get_by_role('button',name='Скасувати',exact=True).click()
    p.locator('[data-page=today]').click()
    check(field.input_value() == 'Чернетка' and ev(p,"getLang()==='uk'"))
    p.locator('.emotion-new-comment-row button').click()
    p.locator('[data-page=settings]').click()
    p.locator('#lang-en-btn').click()
    p.wait_for_function("getLang()==='en'&&_writeReady")
    check(field.get_attribute('placeholder') == 'Add a comment…')
    check(ev(p, "day().emotions[0].comments.map(c=>c.text).join()==='Збережений коментар,Чернетка'"))
    return 'Cancelling language change keeps the draft. Saved comments survive switching to English.'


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
    for case in [accessible_rename, comments_and_guard, layout_contrast, archived_mark, language_cancel]:
        run(case.__name__, ['79.4'], case)
    browser.close()
server.shutdown()
raise SystemExit(any(r['status']!='PASS' or r['pageErrors'] for r in results))
