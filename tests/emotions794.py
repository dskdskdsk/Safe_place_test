"""Accessible emotion controls, legacy layouts, contrast and draft safety."""
from pathlib import Path
import sys

source = Path(__file__).with_name('regression.py').read_text()
exec(source[:source.index('with sync_playwright() as pw:')], globals())


def open_emotions(p):
    p.wait_for_function('_writeReady')
    if ev(p, "!!document.querySelector('#emo-card.emo-collapsed')"):
        p.locator('#emo-card .emo-ch').click()
        p.wait_for_function("document.querySelector('#emo-card .emo-body').style.maxHeight==='none'")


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
    check(not archive.is_visible())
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
    check(ev(p, """()=>{
      const field=document.querySelector('.emotion-new-comment-ta');
      const comment=document.querySelector('.emotion-from-entry-text');
      return getComputedStyle(field,'::placeholder').fontSize===getComputedStyle(comment).fontSize;
    }"""), 'The comment placeholder must match the saved text size')
    edit = p.locator('.emotion-from-entry-edit').first
    delete = p.locator('.emotion-from-entry-del').first
    for control in (edit, delete):
        attrs = control.evaluate("e=>({tag:e.tagName,name:e.getAttribute('aria-label'),rect:e.getBoundingClientRect().toJSON()})")
        check(attrs['tag'] == 'BUTTON' and attrs['name']
              and 24 <= attrs['rect']['width'] <= 28 and 24 <= attrs['rect']['height'] <= 28, attrs)
        check(control.locator('svg').bounding_box()['width'] == 12)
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
      await safeImportJournal({days:{[date]:{}},customEmotions:[{label,level:'pos',color:'#facc15'}]});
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
              const chip=grid.querySelector('.custom-emotion-select');
              const edge=x=>x.getBoundingClientRect().right;
              const luminance=rgb=>{
                const [r,g,b]=rgb.match(/\\d+/g).slice(0,3).map(n=>Number(n)/255).map(v=>v<=.04045?v/12.92:((v+.055)/1.055)**2.4);
                return .2126*r+.7152*g+.0722*b;
              };
              const contrasts=[];
              const layouts=[];
              for(const dark of [false,true]){
                applyTheme(dark);
                for(const group of grid.querySelectorAll('.emotion-group-chips')){
                  const chips=[...group.children];
                  const bounds=group.getBoundingClientRect();
                  layouts.push(getComputedStyle(group).flexWrap==='wrap'&&chips.every(button=>{
                    const rect=button.getBoundingClientRect();
                    return rect.left>=bounds.left-1&&rect.right<=bounds.right+1
                      &&button.scrollWidth<=button.clientWidth+1;
                  }));
                }
                for(const badge of document.querySelectorAll('#page-today .se-emo-tag-wrap')){
                  const {color,backgroundColor}=getComputedStyle(badge);
                  const values=[luminance(color),luminance(backgroundColor)].sort((a,b)=>a-b);
                  contrasts.push((values[1]+.05)/(values[0]+.05));
                }
              }
              return {edge:edge(chip),grid:edge(grid),page:document.documentElement.scrollWidth,
                chipHeight:chip.getBoundingClientRect().height,contrast:Math.min(...contrasts),
                aligned:layouts.every(Boolean)};
            }""", lang)
            check(metrics['edge'] <= metrics['grid'] + 1 and metrics['page'] <= width
                  and metrics['chipHeight'] > 36 and metrics['contrast'] >= 4.5
                  and metrics['aligned'], (width,lang,metrics))
    ev(p, "S.settings.lang='uk';applyTheme(false);renderToday()")
    p.locator('#egrid .add-emotion-btn').click()
    check(p.locator('#custom-emotion-input').get_attribute('maxlength') == '80')
    ev(p, "document.getElementById('custom-emotion-input').value='x'.repeat(81)")
    p.locator('#custom-emotion-save').click()
    check(ev(p, "([id,label])=>S.customEmotions.length===1&&findCustomEmotion(id).label===label", [emotion_id,label]))
    return 'Wrapping chips and long labels fit at four widths. Solid badges meet 4.5:1 in both themes and languages.'


def archived_mark(p, ctx):
    open_emotions(p)
    emotion_id = add_custom(p, 'Вдячність')
    p.locator(f'#egrid [data-id="{emotion_id}"]').click()
    p.wait_for_function("day().emotions.length===1")
    p.locator('#emotion-manage > summary').click()
    p.locator(f'[data-archive-emotion="{emotion_id}"]').click()
    remove = p.locator(f'[data-remove-emotion="{emotion_id}"]')
    check(remove.is_visible())
    remove.click()
    check(ev(p, "id=>!day().emotions.length&&isArchivedEmotion(id)", emotion_id))
    return 'Archived emotion remains archived when its independent day mark is removed'


def delete_archived_emotion(p, ctx):
    open_emotions(p)
    emotion_id = add_custom(p, 'Вдячність')
    ev(p, """id=>{
      const post=addSummaryEntry('Збережений допис');
      addEntryEmotion(post.id,id,'Збережений коментар');
      window.olderEmotionBackup=JSON.parse(JSON.stringify(S));
      renderToday();
    }""", emotion_id)
    p.locator('#emotion-manage > summary').click()
    hint = p.locator('.emotion-rename-hint')
    check(hint.inner_text() == 'Натисни, щоб перейменувати')
    ev(p, "{S.settings.lang='en';renderEmotions()}")
    check(hint.inner_text() == 'Tap to rename')
    ev(p, "{S.settings.lang='uk';renderEmotions()}")
    p.locator(f'[data-archive-emotion="{emotion_id}"]').click()
    p.locator('#emotion-archive > summary').click()
    remove = p.locator(f'[data-delete-archived-emotion="{emotion_id}"]')
    remove.click()
    dialog = p.locator('#err-dlg')
    dialog.get_by_role('button', name='Скасувати', exact=True).click()
    check(remove.is_visible())
    remove.click()
    check('Старі записи та коментарі' in dialog.inner_text())
    dialog.get_by_role('button', name='Видалити з архіву', exact=True).click()
    p.wait_for_function('id=>findCustomEmotion(id).deleted===true',arg=emotion_id)
    check(p.locator('#emotion-archive').count() == 0)
    check(p.locator(f'[data-emo-id="{emotion_id}"]').count() == 0)
    check(p.locator(f'[data-tag-emo-id="{emotion_id}"]').inner_text() == 'Вдячність')
    check(p.locator('.emotion-from-entry-text').inner_text() == 'Збережений коментар')

    check(ev(p, """async id=>{
      // Even a later archive edit in another copy must not restore a deleted definition.
      olderEmotionBackup.customEmotions[0].archiveRevision=100;
      const current=await buildFullExportObj();
      await safeImportJournal(olderEmotionBackup);
      const old=validateJournal(structuredClone(olderEmotionBackup));
      mergeImportedEmotions(old,validateJournal(current));
      return findCustomEmotion(id).deleted && isArchivedEmotion(id) && !setCustomEmotionArchived(id,false)
        && old.customEmotions.find(e=>e.id===id).deleted && old.customEmotions.find(e=>e.id===id).archived;
    }""", emotion_id))
    p.reload(wait_until='domcontentloaded', timeout=15000)
    p.wait_for_function('_writeReady')
    check(ev(p, """id=>findCustomEmotion(id).deleted&&getEntryEmotionNote(day(),day().summaryEntries[0].id,id)==='Збережений коментар'""", emotion_id))
    return 'Rename hint in both languages, deletion with confirmation, preserved linked history, and old backups cannot restore the emotion'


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


def whole_row_pages(p, ctx):
    open_emotions(p)
    ev(p, """async()=>{
      const customEmotions=Array.from({length:36},(_,i)=>({
        label:i===8||i===9?'✨ '+i:i%6===0?'Дуже довга назва емоції '+i:'Стан '+i,level:null
      }));
      await safeImportJournal({days:{},customEmotions});
      renderToday();
    }""")
    # Compare every page with one unpaginated flex layout, including partial last rows.
    def verify():
        result = ev(p, """()=>{
          const group=document.querySelector('[data-emotion-group=other]');
          const chips=group.querySelector('.emotion-group-chips');
          const full=chips.cloneNode(false);
          const items=allEmotions().filter(e=>e.level===null);
          for(const item of items){
            const button=chips.firstElementChild.cloneNode(false);
            button.textContent=item.label;
            full.append(button);
          }
          group.append(full);
          const tops=[...full.children].map(el=>el.offsetTop);
          full.remove();
          const seen=[],counts=[];
          do{
            const ids=[...chips.children].map(el=>el.dataset.id);
            counts.push(ids.length);
            seen.push(...ids);
            const next=group.querySelector('[data-step="1"]');
            if(!next||next.disabled)break;
            if(ids.length<10||tops[seen.length-1]===tops[seen.length]
                ||tops[seen.length-1]!==tops[seen.length-ids.length+9])return {error:'split',counts,tops};
            next.click();
          }while(seen.length<=items.length);
          for(let i=1;i<counts.length;i++)group.querySelector('[data-step="-1"]').click();
          const ordered=JSON.stringify(seen)===JSON.stringify(items.map(e=>e.id));
          return {ordered,counts,width:chips.clientWidth};
        }""")
        check(result.get('ordered') and len(result['counts']) >= 2 and result['counts'][-1] > 1, result)
        return result

    initial = verify()
    group = p.locator('[data-emotion-group=other]')
    group.locator('[data-step="1"]').click()
    anchor = group.locator('[data-id]').first.get_attribute('data-id')
    ev(p, "document.getElementById('egrid').style.width='210px'")
    p.wait_for_timeout(100)
    check(group.locator(f'[data-id="{anchor}"]').count() == 1)
    ev(p, """()=>{
      const group=document.querySelector('[data-emotion-group=other]');
      while(group.querySelector('[data-step="-1"]:enabled'))group.querySelector('[data-step="-1"]').click();
    }""")
    narrow = verify()
    check(narrow['width'] < initial['width'], (initial,narrow))
    ev(p, "document.getElementById('egrid').style.width=''")
    p.wait_for_timeout(100)
    check(verify() == initial)
    ev(p, '''()=>{
      S.customEmotions=S.customEmotions.slice(0,11);
      S.customEmotions[10].label='Одна дуже довга емоція в окремому рядку';
      renderEmotions();
    }''')
    check(group.locator('[data-id]').count() == 11 and not group.locator('nav').count())
    return f'Whole flex rows in order and stable resize anchor. {initial}, {narrow}'


def category_pages_and_management(p, ctx):
    open_emotions(p)
    ev(p, """async()=>{
      const levels=[['pos',18],['neu',9],['neg',8],[null,17]];
      const customEmotions=levels.flatMap(([level,length])=>
        Array.from({length},(_,i)=>({label:(level||'other')+' '+(i+1),level})));
      await safeImportJournal({days:{},customEmotions});
      renderToday();
    }""")
    groups = p.locator('[data-emotion-group]')
    check(groups.count() == 4 and all(g.locator('[data-id]').count() >= 10 for g in groups.all()))
    check(p.locator('[data-emotion-group=neg] [data-emotion-pages]').count() == 0)
    check(p.locator('[data-emotion-group=other] [role=status]').inner_text() == '1 / 2')
    manager = p.locator('#emotion-manage > summary')
    check(manager.inner_text() == '⋯' and not p.locator('[data-archive-emotion]').first.is_visible())
    positive = p.locator('[data-emotion-group=pos]')
    neutral = p.locator('[data-emotion-group=neu]')
    original_neutral = neutral.locator('[data-id]').all_text_contents()
    positive.get_by_role('button', name='Наступна сторінка').focus()
    positive.get_by_role('button', name='Наступна сторінка').press('Enter')
    check(positive.locator('[role=status]').inner_text() == '2 / 2')
    check(neutral.locator('[data-id]').all_text_contents() == original_neutral)
    p.wait_for_function("document.activeElement?.dataset.step==='-1'")
    chosen = positive.locator('[data-id]').first
    emotion_id = chosen.get_attribute('data-id')
    chosen.click()
    p.wait_for_function("id=>day().emotions.some(e=>e.id===id)", arg=emotion_id)
    check(chosen.get_attribute('aria-pressed') == 'true')

    manager.click()
    manage_pages = p.locator('[data-emotion-pages=manage]')
    while not p.locator(f'[data-archive-emotion="{emotion_id}"]').count():
        manage_pages.get_by_role('button', name='Наступна сторінка').click()
    p.locator(f'[data-archive-emotion="{emotion_id}"]').click()
    check(not p.locator(f'#egrid [data-id="{emotion_id}"]').count())
    archive = p.locator('#emotion-archive')
    check(not archive.get_by_role('button', name='Відновити').is_visible())
    archive.locator('summary').click()
    archive.locator('button.echip').click()
    check(ev(p, "id=>!isArchivedEmotion(id)&&day().emotions.some(e=>e.id===id)", emotion_id))
    manager.click()
    p.locator('#egrid .add-emotion-btn').click()
    p.locator('#elvl-pos').click()
    p.locator('#custom-emotion-input').fill('Нова радість')
    p.locator('#custom-emotion-save').click()
    check(positive.get_by_role('button', name='Нова радість').is_visible())
    check(positive.locator('[data-step="1"]').is_disabled())
    return 'Paging is independent, archive restores the original ID and new emotions open on the last page.'


def comment_pages_keep_drafts(p, ctx):
    open_emotions(p)
    ev(p, """()=>{
      for(let i=1;i<=5;i++)addManualEmotionComment('good','Коментар '+i);
      const entry=addSummaryEntry('Допис');
      addEntryEmotion(entry.id,'ok','Коментар з допису');
      renderToday();
    }""")
    notes = p.locator('#emotion-notes-area')
    nav = notes.locator('[data-emotion-pages=notes]')
    texts = notes.locator('.emotion-from-entry-text')
    check(texts.all_text_contents() == ['Коментар 1','Коментар 2','Коментар 3'])
    notes.locator('.emotion-from-entry-edit').first.click()
    editor = notes.locator('.emotion-from-entry-edit-ta')
    editor.fill('Чернетка редакції')
    notes.locator('.emotion-new-comment-ta').fill('Чернетка нового коментаря')
    nav.get_by_role('button', name='Наступна сторінка').click()
    check(texts.all_text_contents() == ['Коментар 4','Коментар 5','Коментар з допису'])
    nav.get_by_role('button', name='Попередня сторінка').click()
    check(editor.input_value() == 'Чернетка редакції')
    check(notes.locator('.emotion-new-comment-ta').input_value() == 'Чернетка нового коментаря')
    notes.locator('.emotion-from-entry-cancel-btn').click()
    notes.locator('.emotion-new-comment-row button').click()
    check(texts.all_text_contents() == ['Коментар 4','Коментар 5','Чернетка нового коментаря'])
    nav.get_by_role('button', name='Наступна сторінка').click()
    check(texts.all_text_contents() == ['Коментар з допису'])
    delete = notes.locator('.emotion-from-entry-del')
    delete.click()
    check(texts.count() == 1)
    delete.click()
    check(nav.locator('[role=status]').inner_text() == '3 / 3')
    check(texts.count() == 0 and notes.locator('.emotion-new-comment-ta').count() == 1)
    check(ev(p, """()=>day().summaryEntries[0].emotions.some(link=>link.id==='ok')
      && !day().emotions.find(emotion=>emotion.id==='ok').comments.length"""))
    p.locator('[data-id=bad]').click()
    check(notes.locator('.emotion-new-comment-ta').count() == 2 and texts.count() == 0)
    return 'Three comment rows per page, both drafts survive paging, adding reveals the new comment, and a linked comment can be removed without detaching its emotion'


def aligned_level_buttons(p, ctx):
    open_emotions(p)
    for locale in ['uk','en']:
        ev(p,"locale=>{S.settings.lang=locale;renderToday()}",locale)
        for width in [320,375,390,430]:
            p.set_viewport_size({'width':width,'height':844})
            p.locator('#egrid .add-emotion-btn').click()
            p.locator('#emotion-sheet.open .elvl').first.wait_for()
            layout = ev(p, """()=>[...document.querySelectorAll('#emotion-sheet .elvl')].map(button=>{
              const [emoji,text]=button.children;
              const btn=button.getBoundingClientRect(), symbol=emoji.getBoundingClientRect(), label=text.getBoundingClientRect();
              return {top:btn.top,height:btn.height,below:symbol.bottom<=label.top,
                fits:label.left>=btn.left-1&&label.right<=btn.right+1,wordWrap:getComputedStyle(text).whiteSpace};
            })""")
            check(all(item['below'] and item['fits'] and item['wordWrap'] == 'nowrap' for item in layout),layout)
            check(max(item['top'] for item in layout)-min(item['top'] for item in layout)<1,layout)
            check(max(item['height'] for item in layout)-min(item['height'] for item in layout)<1,layout)
            p.locator('#elvl-neg').click()
            check(p.locator('#elvl-neg').get_attribute('aria-pressed') == 'true')
            check(p.locator('#custom-emotion-color').input_value() == '#f87171')
            ev(p, 'closeEmotionSheet()')
    return 'Three uniform sticker-over-label buttons at 320, 375, 390 and 430 px in Ukrainian and English'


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
    for case in [accessible_rename, comments_and_guard, layout_contrast, archived_mark, delete_archived_emotion, language_cancel,
                 whole_row_pages, category_pages_and_management, comment_pages_keep_drafts, aligned_level_buttons]:
        run(case.__name__, ['79.4.5'], case)
    browser.close()
server.shutdown()
raise SystemExit(any(r['status']!='PASS' or r['pageErrors'] for r in results))
